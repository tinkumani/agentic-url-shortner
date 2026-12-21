from pathlib import Path
import tempfile
import subprocess
import threading
import time
import os
import pytest

from sdlc.engine import Engine
from sdlc.graph import validate_dag, load_workflow
from sdlc.model import State, transition
from sdlc.governance import PolicyEngine, PolicyViolation
from sdlc.providers import ClaudeProvider, MockProvider, AnthropicProvider, OpenAIProvider
from http.server import BaseHTTPRequestHandler, HTTPServer
import json


ROOT = Path(__file__).resolve().parents[2]


def test_dag_validation():
    workflow = load_workflow(ROOT / "workflows/greenfield.yaml")
    assert validate_dag(workflow)


def test_missing_dependency_rejected(tmp_path):
    workflow = tmp_path / "missing.yaml"
    workflow.write_text("tasks:\n  - id: A\n    depends_on: [MISSING]\n")
    try:
        validate_dag(load_workflow(workflow))
        assert False, "missing dependency accepted"
    except ValueError as ex:
        assert "missing dependencies" in str(ex)


def test_cycle_rejected(tmp_path):
    workflow = tmp_path / "cycle.yaml"
    workflow.write_text("tasks:\n  - id: A\n    depends_on: [B]\n  - id: B\n    depends_on: [A]\n")
    try:
        validate_dag(load_workflow(workflow))
        assert False, "cycle accepted"
    except ValueError as ex:
        assert "cycle" in str(ex)


def test_state_transitions():
    assert transition(State.PENDING, State.READY) == State.READY
    try:
        transition(State.COMPLETED, State.RUNNING)
        assert False
    except ValueError:
        pass


def test_entry_gate_blocks_downstream_and_audits_passage(tmp_path):
    workflow = tmp_path / "gated.yaml"
    workflow.write_text(
        "entry_gates:\n"
        "  - id: entry\n    tasks: [A]\n"
        "exit_gates:\n"
        "  - id: exit\n    tasks: [B]\n"
        "tasks:\n"
        "  - id: A\n    depends_on: []\n"
        "  - id: B\n    depends_on: [A]\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert '"gate": "entry"' in audit
    assert '"gate": "exit"' in audit
    assert "GATE_PASSED" in audit


def test_downstream_input_binding_and_replan_invalidation(tmp_path):
    workflow = tmp_path / "lineage.yaml"
    workflow.write_text(
        "tasks:\n"
        "  - id: A\n    depends_on: []\n"
        "  - id: B\n    depends_on: [A]\n"
        "    inputs: [A]\n"
        "  - id: C\n    depends_on: [B]\n"
        "    input_artifacts:\n"
        "      upstream: B\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["B"]["input_bindings"][0]["source_task"] == "A"
    assert state["tasks"]["C"]["input_bindings"][0]["source_task"] == "B"
    affected = engine.replan(run_id, "A")
    assert affected == ["B", "C"]
    assert engine.status(run_id)["tasks"]["B"]["state"] == "PENDING"
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "LINEAGE_INVALIDATED" in audit


def test_parallel_workflow_persists_and_audits():
    with tempfile.TemporaryDirectory() as directory:
        engine = Engine(directory)
        run_id = engine.init(ROOT / "workflows/greenfield.yaml")
        engine.run(run_id)
        state = engine.status(run_id)
        assert state["tasks"]["REQUIREMENT_ANALYSIS"]["state"] == "COMPLETED"
        audit = Path(directory) / run_id / "audit.jsonl"
        assert "TASK_STARTED" in audit.read_text()
        assert "GATE_PASSED" in audit.read_text()
        assert "WORKFLOW_COMPLETION_BLOCKED" in audit.read_text()
        assert (Path(directory) / run_id / "engineering-summary.json").exists()
        assert (Path(directory) / run_id / "engineering-summary.md").exists()


def test_ready_tasks_respect_dependencies_and_concurrency(tmp_path):
    class TrackingProvider:
        def __init__(self):
            self.lock = threading.Lock()
            self.active = 0
            self.maximum = 0
            self.completed = set()
            self.started = []

        def execute(self, task, workspace):
            with self.lock:
                if task["id"] == "B" and "A" not in self.completed:
                    raise AssertionError("B started before A completed")
                self.active += 1
                self.maximum = max(self.maximum, self.active)
                self.started.append(task["id"])
            time.sleep(0.05)
            with self.lock:
                self.active -= 1
                self.completed.add(task["id"])
            return {"status": "completed", "summary": task["id"], "provider": "tracking", "artifacts": []}

    workflow = tmp_path / "concurrency.yaml"
    workflow.write_text(
        "tasks:\n"
        "  - id: A\n    depends_on: []\n"
        "  - id: B\n    depends_on: [A]\n"
        "  - id: C\n    depends_on: []\n"
        "  - id: D\n    depends_on: []\n"
    )
    provider = TrackingProvider()
    engine = Engine(tmp_path / "runs", provider=provider, concurrency=2)
    run_id = engine.init(workflow)
    engine.run(run_id)

    assert provider.maximum >= 2
    assert provider.maximum <= 2
    assert provider.started.index("B") > provider.started.index("A")
    assert provider.completed == {"A", "B", "C", "D"}


def test_replan_resets_failed_rolled_back_and_safe_stopped_dependents(tmp_path):
    workflow = tmp_path / "replan-terminal.yaml"
    workflow.write_text(
        "tasks:\n"
        "  - id: A\n"
        "    depends_on: []\n"
        "  - id: B\n"
        "    depends_on: [A]\n"
        "  - id: C\n"
        "    depends_on: [A]\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    state = engine.status(run_id)
    state["tasks"]["B"]["state"] = State.FAILED.value
    state["tasks"]["C"]["state"] = State.SAFE_STOP.value
    (tmp_path / "runs" / run_id / "state.json").write_text(
        json.dumps(state), encoding="utf-8"
    )

    assert engine.replan(run_id, "A") == ["B", "C"]
    reset = engine.status(run_id)["tasks"]
    assert reset["B"]["state"] == State.PENDING.value
    assert reset["C"]["state"] == State.PENDING.value


def test_approval_gate_and_ambiguous_safe_stop():
    with tempfile.TemporaryDirectory() as directory:
        engine = Engine(directory)
        ambiguous = engine.init(ROOT / "workflows/ambiguous.yaml")
        engine.run(ambiguous)
        state = engine.status(ambiguous)
        assert state["tasks"]["PRIVACY_CLARIFICATION"]["state"] == "SAFE_STOP"
        audit = (Path(directory) / ambiguous / "audit.jsonl").read_text()
        assert "SAFE_STOP_TRIGGERED" in audit


def test_stale_approval_version_is_rejected(tmp_path):
    engine = Engine(tmp_path)
    run_id = engine.init(ROOT / "workflows/greenfield.yaml")
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["HUMAN_APPROVAL"]["state"] == "APPROVAL_REQUIRED"
    try:
        engine.approve(run_id, "HUMAN_APPROVAL", "reviewer", artifact_version=999)
        assert False
    except ValueError as ex:
        assert "stale" in str(ex)


def test_approval_is_bound_to_immutable_artifact_hash(tmp_path):
    engine = Engine(tmp_path)
    run_id = engine.init(ROOT / "workflows/greenfield.yaml")
    engine.run(run_id)
    _, state = engine._read(run_id)
    request = next(a for a in state["approvals"]
                   if a["task_id"] == "HUMAN_APPROVAL" and a["status"] == "required")
    binding = request["artifact_bindings"][0]
    state["artifacts"][binding["artifact_id"]]["hash"] = "tampered"
    engine._write(tmp_path / run_id / "state.json", state)

    with pytest.raises(ValueError, match="stale"):
        engine.approve(run_id, "HUMAN_APPROVAL", "reviewer", artifact_version=1)


def test_rejected_approval_blocks_downstream_task(tmp_path):
    workflow = tmp_path / "approval.yaml"
    workflow.write_text(
        "scenario: test\n"
        "tasks:\n"
        "  - id: UPSTREAM\n"
        "    depends_on: []\n"
        "  - id: APPROVED_GATE\n"
        "    depends_on: [UPSTREAM]\n"
        "    requires_approval: true\n"
        "  - id: DOWNSTREAM\n"
        "    depends_on: [APPROVED_GATE]\n"
    )
    engine = Engine(tmp_path)
    run_id = engine.init(workflow)
    engine.run(run_id)
    engine.reject(run_id, "APPROVED_GATE", "reviewer", "not acceptable")
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["APPROVED_GATE"]["state"] == "BLOCKED"
    assert state["tasks"]["DOWNSTREAM"]["state"] == "PENDING"
    audit = (tmp_path / run_id / "audit.jsonl").read_text()
    assert "APPROVAL_REJECTED" in audit


def test_restart_running_task_is_failed(tmp_path):
    engine = Engine(tmp_path)
    run_id = engine.init(ROOT / "workflows/greenfield.yaml")
    _, state = engine._read(run_id)
    state["tasks"]["REQUIREMENT_ANALYSIS"]["state"] = "RUNNING"
    engine._write(tmp_path / run_id / "state.json", state)

    restarted = Engine(tmp_path)
    restarted.run(run_id)
    assert restarted.status(run_id)["tasks"]["REQUIREMENT_ANALYSIS"]["state"] == "FAILED"


def test_executable_policy_rejects_out_of_scope_and_dangerous_tasks(tmp_path):
    policy = PolicyEngine(ROOT / "policies")
    try:
        policy.validate_task({"id": "bad", "command": "sudo rm -rf /", "autonomy_level": "L2"})
        assert False
    except PolicyViolation:
        pass
    try:
        policy.validate_result({"modified_files": ["../../secrets.txt"]})
        assert False
    except PolicyViolation:
        pass


def test_selective_replanning_invalidates_dependents_only(tmp_path):
    workflow = tmp_path / "replan.yaml"
    workflow.write_text(
        "scenario: test\n"
        "tasks:\n"
        "  - id: A\n    depends_on: []\n"
        "  - id: B\n    depends_on: [A]\n"
        "  - id: C\n    depends_on: [B]\n"
        "  - id: D\n    depends_on: []\n"
    )
    engine = Engine(tmp_path)
    run_id = engine.init(workflow)
    engine.run(run_id)
    affected = engine.replan(run_id, "A")
    state = engine.status(run_id)
    assert affected == ["B", "C"]
    assert state["tasks"]["B"]["state"] == "PENDING"
    assert state["tasks"]["C"]["state"] == "PENDING"
    assert state["tasks"]["D"]["state"] == "COMPLETED"


def test_improvement_policy_rejects_main_source_changes():
    policy = PolicyEngine(ROOT / "policies")
    try:
        policy.validate_result(
            {"modified_files": ["url-shortener/src/main/java/com/example/shortener/App.java"]},
            {"id": "TEST_IMPROVEMENT", "allowed_write_paths": ["url-shortener/src/test/**"]},
        )
        assert False
    except PolicyViolation:
        pass


def test_brownfield_safe_stops_if_baseline_tag_missing(tmp_path):
    workflow = tmp_path / "brownfield.yaml"
    workflow.write_text(
        "scenario: brownfield\n"
        "tasks:\n"
        "  - id: INSPECT\n    depends_on: []\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["INSPECT"]["state"] == "SAFE_STOP"
    assert "v1-baseline tag is missing" in state["safe_stop_reason"]


def test_brownfield_accepts_cache_free_baseline_tag(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "url-shortener").mkdir()
    (tmp_path / "url-shortener" / "pom.xml").write_text("<project><artifactId>baseline</artifactId></project>\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "."], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                    "commit", "-qm", "baseline"], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "tag", "v1-baseline"], check=True)
    workflow = tmp_path / "brownfield.yaml"
    workflow.write_text(
        "scenario: brownfield\n"
        "tasks:\n"
        "  - id: INSPECT\n    depends_on: []\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    assert engine.status(run_id)["tasks"]["INSPECT"]["state"] == "COMPLETED"


def test_claude_failure_falls_back_to_mock(tmp_path):
    class FailingClaude(ClaudeProvider):
        def execute(self, task, workspace):
            raise RuntimeError("Claude unavailable")

    engine = Engine(tmp_path / "runs", provider=FailingClaude(), fallback_provider=MockProvider())
    run_id = engine.init(ROOT / "workflows" / "improvement.yaml")
    engine.run(run_id)
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "PROVIDER_FALLBACK" in audit
    assert engine.status(run_id)["tasks"]["TEST_ANALYSIS"]["state"] == "COMPLETED"


def test_exhausted_failures_roll_back(tmp_path):
    class AlwaysFail:
        def execute(self, task, workspace):
            raise RuntimeError("permanent failure")

    workflow = tmp_path / "failure.yaml"
    workflow.write_text("scenario: test\ntasks:\n  - id: FAIL\n    depends_on: []\n")
    engine = Engine(tmp_path / "runs", provider=AlwaysFail())
    run_id = engine.init(workflow)
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["FAIL"]["state"] == "ROLLED_BACK"
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "ROLLBACK_STARTED" in audit
    assert "ROLLBACK_COMPLETED" in audit


def test_anthropic_http_provider(tmp_path, monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            json.loads(self.rfile.read(length))
            body = json.dumps({"content": [{"type": "text", "text": "live response"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1/messages")
    try:
        result = AnthropicProvider(timeout=5).execute({"id": "LIVE", "prompt": "say hello"}, tmp_path)
        assert result["provider"] == "anthropic"
        assert result["summary"] == "live response"
        assert (tmp_path / "LIVE.provider.txt").read_text() == "live response"
    finally:
        server.shutdown()
        thread.join()


def test_openai_http_provider(tmp_path, monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            json.loads(self.rfile.read(length))
            body = json.dumps({"choices": [{"message": {"content": "live response"}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_BASE_URL", f"http://127.0.0.1:{server.server_port}/v1/chat/completions")
    try:
        result = OpenAIProvider(timeout=5).execute({"id": "LIVE", "prompt": "say hello"}, tmp_path)
        assert result["provider"] == "openai"
        assert result["summary"] == "live response"
    finally:
        server.shutdown()
        thread.join()


def test_audit_chain_and_redaction(tmp_path):
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(ROOT / "workflows/greenfield.yaml")
    engine._audit(tmp_path / "runs" / run_id, "TEST_SECRET",
                  {"run_id": run_id, "api_key": "must-not-leak", "nested": {"password": "hidden"}})
    audit_text = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "must-not-leak" not in audit_text
    assert "hidden" not in audit_text
    verification = engine.verify_audit(run_id)
    assert verification["valid"] is True


def test_audit_tamper_is_detected(tmp_path):
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(ROOT / "workflows/greenfield.yaml")
    audit_path = tmp_path / "runs" / run_id / "audit.jsonl"
    lines = audit_path.read_text().splitlines()
    record = json.loads(lines[0])
    record["event"] = "TAMPERED"
    lines[0] = json.dumps(record)
    audit_path.write_text("\n".join(lines) + "\n")
    assert Engine(tmp_path / "runs").verify_audit(run_id)["valid"] is False


def test_audit_append_refuses_tampered_chain(tmp_path):
    engine = Engine(tmp_path / "runs")
    workflow = tmp_path / "audit.yaml"
    workflow.write_text("tasks:\n  - id: A\n")
    run_id = engine.init(workflow)
    audit_path = tmp_path / "runs" / run_id / "audit.jsonl"
    record = json.loads(audit_path.read_text().strip())
    record["event"] = "TAMPERED"
    audit_path.write_text(json.dumps(record) + "\n")
    with pytest.raises(RuntimeError, match="audit append refused"):
        engine._audit(tmp_path / "runs" / run_id, "SHOULD_NOT_APPEND", {})


def test_independent_reconstruction_detects_missing_events_and_stale_approvals(tmp_path):
    import hashlib
    import subprocess
    from pathlib import Path

    repository = Path(__file__).resolve().parents[2]
    script = repository / "scripts" / "reconstruct_audit.py"

    def write_audit(run_dir, records):
        previous = "GENESIS"
        lines = []
        for sequence, record in enumerate(records, 1):
            record.update({"sequence": sequence, "previous_hash": previous})
            canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
            record["record_hash"] = hashlib.sha256(canonical).hexdigest()
            previous = record["record_hash"]
            lines.append(json.dumps(record))
        (run_dir / "audit.jsonl").write_text("\n".join(lines) + "\n")

    missing_run = tmp_path / "missing-events"
    missing_run.mkdir()
    write_audit(missing_run, [{"event": "WORKFLOW_STARTED", "timestamp": "2026-01-01T00:00:00Z",
                               "correlation_id": "c"}])
    (missing_run / "state.json").write_text(json.dumps({
        "tasks": {"A": {"state": "COMPLETED"}}, "artifacts": {}, "approvals": []
    }))
    result = subprocess.run(["python3", str(script), str(missing_run)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "A:TASK_COMPLETED" in result.stderr

    stale_run = tmp_path / "stale-approval"
    stale_run.mkdir()
    write_audit(stale_run, [{"event": "WORKFLOW_STARTED", "timestamp": "2026-01-01T00:00:00Z",
                             "correlation_id": "c"},
                            {"event": "APPROVAL_GRANTED", "timestamp": "2026-01-01T00:00:01Z",
                             "correlation_id": "c", "task_id": "A"}])
    (stale_run / "state.json").write_text(json.dumps({
        "tasks": {"A": {"state": "COMPLETED"}},
        "artifacts": {"artifact": {"hash": "current", "version": 2, "stale": False}},
        "approvals": [{"task_id": "A", "status": "approved",
                       "artifact_bindings": [{"artifact_id": "artifact", "artifact_hash": "old",
                                              "artifact_version": 1}]}]
    }))
    result = subprocess.run(["python3", str(script), str(stale_run)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "A:stale approved binding" in result.stderr

    tampered_run = tmp_path / "tampered"
    tampered_run.mkdir()
    write_audit(tampered_run, [{"event": "WORKFLOW_STARTED", "timestamp": "2026-01-01T00:00:00Z",
                                "correlation_id": "c"}])
    records = [json.loads(line) for line in (tampered_run / "audit.jsonl").read_text().splitlines()]
    records[0]["event"] = "TAMPERED"
    (tampered_run / "audit.jsonl").write_text(json.dumps(records[0]) + "\n")
    result = subprocess.run(["python3", str(script), str(tampered_run)], capture_output=True, text=True)
    assert result.returncode != 0
    assert "hash mismatch" in result.stderr


def test_replan_marks_changed_and_downstream_artifacts_stale(tmp_path):
    engine = Engine(tmp_path / "runs")
    workflow = tmp_path / "lineage-replan.yaml"
    workflow.write_text(
        "tasks:\n"
        "  - id: A\n"
        "  - id: B\n"
        "    depends_on: [A]\n"
        "    input_artifacts:\n"
        "      upstream: A\n"
    )
    run_id = engine.init(workflow)
    engine.run(run_id)
    engine.replan(run_id, "A")
    _, state = engine._read(run_id)
    assert state["tasks"]["A"]["state"] == State.PENDING.value
    assert state["tasks"]["B"]["state"] == State.PENDING.value
    assert state["tasks"]["B"]["stale"] is True
    assert all(artifact["stale"] for artifact in state["artifacts"].values())
    with pytest.raises(ValueError, match="no upstream artifact"):
        engine._bind_inputs(state, state["tasks"]["B"]["task"])


def test_timeout_is_audited_and_workspace_changes_are_restored(tmp_path):
    class SlowProvider:
        def execute(self, task, workspace):
            Path(workspace, "partial.txt").write_text("partial")
            time.sleep(0.2)
            return {"status": "completed", "summary": "late", "provider": "slow", "artifacts": []}

    workflow = tmp_path / "timeout.yaml"
    workflow.write_text("tasks:\n  - id: SLOW\n    depends_on: []\n")
    engine = Engine(tmp_path / "runs", provider=SlowProvider(), timeout_seconds=0.01)
    run_id = engine.init(workflow)
    engine.run(run_id)
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "TASK_TIMEOUT" in audit
    assert not (tmp_path / "runs" / run_id / "partial.txt").exists()


def test_cancel_safe_stop(tmp_path):
    engine = Engine(tmp_path)
    run_id = engine.init(ROOT / "workflows" / "greenfield.yaml")
    cancelled = engine.cancel(run_id, "operator stop")
    assert cancelled
    state = engine.run(run_id)
    assert state["cancel_requested"] is True
    audit = (tmp_path / run_id / "audit.jsonl").read_text()
    assert "CANCEL_REQUESTED" in audit
    assert "SAFE_STOP_TRIGGERED" in audit


def test_metrics_fixture_has_documented_event_formulas(tmp_path):
    run_dir = tmp_path / "fixture"
    run_dir.mkdir()
    records = [
        {"event": "WORKFLOW_STARTED", "timestamp": "2026-01-01T00:00:00+00:00"},
        {"event": "TASK_STARTED", "timestamp": "2026-01-01T00:00:01+00:00", "task_id": "A"},
        {"event": "RETRY_STARTED", "timestamp": "2026-01-01T00:00:02+00:00", "task_id": "A"},
        {"event": "TASK_COMPLETED", "timestamp": "2026-01-01T00:00:04+00:00", "task_id": "A"},
        {"event": "WORKFLOW_COMPLETED", "timestamp": "2026-01-01T00:00:05+00:00"},
        {"event": "REPLAN_STARTED", "timestamp": "2026-01-01T00:00:06+00:00"},
    ]
    (run_dir / "audit.jsonl").write_text("".join(json.dumps(record) + "\n" for record in records))
    metrics = Engine(tmp_path).metrics("fixture")
    assert metrics["task_success_rate"] == 1
    assert metrics["workflow_latency_seconds"] == 5
    assert metrics["task_retries"] == 1
    assert metrics["replanning_frequency"] == 1
    assert metrics["mean_time_to_recovery_seconds"] == 2


def test_approval_request_changes_rework_cli(tmp_path):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "orchestrator" / "src")
    engine = Engine(ROOT / "runs")
    run_id = engine.init(ROOT / "workflows" / "greenfield.yaml")
    Engine(ROOT / "runs").run(run_id)
    base = ["python3", "-m", "sdlc"]
    subprocess.run(base + ["request-changes", "--run-id", run_id, "--task-id", "HUMAN_APPROVAL",
                           "--actor", "reviewer", "--reason", "revise"],
                   cwd=ROOT / "orchestrator", env=env, check=True)
    subprocess.run(base + ["rework", "--run-id", run_id, "--task-id", "HUMAN_APPROVAL"],
                   cwd=ROOT / "orchestrator", env=env, check=True)
    state = Engine(ROOT / "runs").status(run_id)
    assert state["tasks"]["HUMAN_APPROVAL"]["state"] == "PENDING"


def test_repository_full_lifecycle_qc_fixture(tmp_path):
    workflow = tmp_path / "full-lifecycle.yaml"
    workflow.write_text(
        "scenario: test\n"
        "tasks:\n"
        "  - id: BUILD\n"
        "    depends_on: []\n"
        "  - id: FINAL_QC\n"
        "    depends_on: [BUILD]\n"
        "    requires_approval: true\n"
        "  - id: RELEASE\n"
        "    depends_on: [FINAL_QC]\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    assert engine.status(run_id)["tasks"]["FINAL_QC"]["state"] == "APPROVAL_REQUIRED"

    engine.approve(run_id, "FINAL_QC", "independent-qc", artifact_version=1)
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["BUILD"]["state"] == "COMPLETED"
    assert state["tasks"]["FINAL_QC"]["state"] == "COMPLETED"
    assert state["tasks"]["RELEASE"]["state"] == "COMPLETED"
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "APPROVAL_REQUESTED" in audit
    assert "APPROVAL_GRANTED" in audit
    assert "WORKFLOW_COMPLETED" in audit
    assert engine.audit_completeness(run_id)["complete"] is True
