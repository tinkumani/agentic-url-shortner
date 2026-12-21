from pathlib import Path
import tempfile
import subprocess
import threading
import time
import os
import hashlib
import pytest

from sdlc.engine import Engine, authenticated_actor
from sdlc.graph import validate_dag, load_workflow
from sdlc.model import State, transition
from sdlc.governance import PolicyEngine, PolicyViolation
from sdlc.providers import (
    ClaudeProvider, MockProvider, LocalEngineeringProvider,
    AnthropicProvider, OpenAIProvider,
)
from http.server import BaseHTTPRequestHandler, HTTPServer
import json


ROOT = Path(__file__).resolve().parents[2]
PROVIDER_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "providers"


def load_provider_fixture(name):
    return (PROVIDER_FIXTURES / name).read_bytes()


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


@pytest.mark.parametrize(
    ("workflow", "message"),
    [
        ({"tasks": [{"id": "A", "depends_on": ["A"]}]}, "depend on itself"),
        ({"tasks": [{"id": "A", "depends_on": "B"}]}, "depends_on must be a list"),
        ({"tasks": [{"id": "A", "requires_approval": "yes"}]}, "requires_approval must be a boolean"),
        ({"tasks": [{"id": "A", "inputs": ["MISSING"]}]}, "unknown task MISSING"),
        (
            {"tasks": [{"id": "A"}, {"id": "B", "inputs": ["A"]}]},
            "must reference an upstream dependency",
        ),
        (
            {"tasks": [{"id": "A"}, {"id": "B", "inputs": ["A"], "input_artifacts": ["A"]}]},
            "cannot declare both inputs and input_artifacts",
        ),
    ],
)
def test_invalid_task_contract_rejected(workflow, message):
    with pytest.raises(ValueError, match=message):
        validate_dag(workflow)


def test_agent_and_result_contract_validation():
    valid_contract = {
        "version": "1",
        "role": "developer",
        "goal": "implement the bounded task",
        "bounded_context": ["requirements.md"],
        "allowed_inputs": ["requirements.md"],
        "declared_outputs": ["implementation"],
        "acceptance_criteria": ["tests pass"],
        "allowed_actions": ["write workspace files"],
        "resource_limits": {"timeout_seconds": 60},
    }
    assert validate_dag({
        "tasks": [{
            "id": "BUILD",
            "agent_contract": valid_contract,
            "result_contract": {
                "required_fields": ["status", "provider"],
                "required_artifacts": ["implementation"],
            },
        }]
    })

    invalid_contract = dict(valid_contract)
    invalid_contract.pop("resource_limits")
    with pytest.raises(ValueError, match="resource_limits"):
        validate_dag({"tasks": [{"id": "BUILD", "agent_contract": invalid_contract}]})


@pytest.mark.parametrize(
    ("workflow", "message"),
    [
        (
            {
                "entry_gates": [{"id": "entry", "tasks": ["A"]}],
                "tasks": [{"id": "A"}, {"id": "ORPHAN"}],
            },
            "orphan root tasks",
        ),
        (
            {
                "exit_gates": [{"id": "exit", "tasks": ["A"]}],
                "tasks": [{"id": "A"}, {"id": "ORPHAN"}],
            },
            "orphan terminal tasks",
        ),
        (
            {"entry_gates": [{"id": "entry", "tasks": []}], "tasks": [{"id": "A"}]},
            "must have a non-empty tasks list",
        ),
    ],
)
def test_orphan_or_malformed_gate_rejected(workflow, message):
    with pytest.raises(ValueError, match=message):
        validate_dag(workflow)


def test_all_repository_workflows_have_valid_graph_contracts():
    for workflow_path in (ROOT / "workflows").glob("*.yaml"):
        assert validate_dag(load_workflow(workflow_path))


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


def test_deterministic_local_engineering_workflow_writes_runs_tests_and_approves(tmp_path):
    run_root = tmp_path / "runs"
    engine = Engine(run_root, provider=LocalEngineeringProvider())
    run_id = engine.init(ROOT / "workflows/local-engineering.yaml")
    engine.run(run_id)

    state = engine.status(run_id)
    assert state["provider"] == "local-engineering"
    assert state["tasks"]["TESTING"]["state"] == "COMPLETED"
    assert state["tasks"]["DOCUMENTATION"]["state"] == "COMPLETED"
    assert state["tasks"]["RELEASE_READINESS"]["state"] == "COMPLETED", {
        task_id: (item["state"], item.get("error"))
        for task_id, item in state["tasks"].items()
    }
    assert state["tasks"]["HUMAN_RELEASE_APPROVAL"]["state"] == "APPROVAL_REQUIRED"
    implementation = next(
        artifact["result"] for artifact in state["artifacts"].values()
        if artifact["task_id"] == "IMPLEMENTATION"
    )
    assert "class UrlShortener" in implementation["files"]["engineering/shortener.py"]
    validation = next(
        artifact["result"] for artifact in state["artifacts"].values()
        if artifact["task_id"] == "TESTING"
    )
    report = json.loads(validation["files"]["local-validation.json"])
    assert report["returncode"] == 0
    assert "Ran 5 tests" in report["stderr"]
    assert state["tasks"]["RELEASE_READINESS"]["input_bindings"]
    assert all("files" not in binding
               for binding in state["tasks"]["RELEASE_READINESS"]["input_bindings"])
    audit = (run_root / run_id / "audit.jsonl").read_text()
    assert "class UrlShortener" not in audit

    engine.approve(run_id, "HUMAN_RELEASE_APPROVAL",
                   rationale="Reviewed generated files and five passing local tests")
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["workflow_completion_recorded"] is True
    summary = json.loads((run_root / run_id / "engineering-summary.json").read_text())
    assert summary["execution_type"] == "deterministic-local-engineering"
    assert "not an external or LLM-provider run" in (
        run_root / run_id / "engineering-summary.md"
    ).read_text()
    assert engine.verify_audit(run_id)["valid"]
    assert engine.audit_completeness(run_id)["complete"]
    manifest = engine.release_approve(
        run_id, "Reviewed local engineering artifacts and passing tests"
    )
    assert manifest["test_evidence_status"] == "recorded-local-command-output"
    assert len(manifest["test_evidence"]) == 1
    assert manifest["test_evidence"][0]["returncode"] == 0
    assert manifest["test_evidence"][0]["execution_type"] == "deterministic-local-engineering"
    assert manifest["test_evidence"][0]["artifact_sha256"]


def test_local_engineering_provider_rejects_workspace_escape(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    provider = LocalEngineeringProvider()
    with pytest.raises(ValueError, match="escapes"):
        provider.execute({"local_files": {"../outside.txt": "no"}}, str(workspace))


def test_ambiguous_local_workflow_safe_stops_then_applies_human_decision(tmp_path):
    run_root = tmp_path / "runs"
    engine = Engine(run_root, provider=LocalEngineeringProvider())
    run_id = engine.init(ROOT / "workflows/ambiguous-local.yaml")
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["PRIVACY_DECISION"]["state"] == "SAFE_STOP"
    assert state["tasks"]["IMPLEMENTATION"]["state"] == "PENDING"
    assert not any(artifact["task_id"] == "IMPLEMENTATION"
                   for artifact in state["artifacts"].values())

    engine.approve(run_id, "PRIVACY_DECISION", rationale="track_referrer=no")
    engine.run(run_id)
    state = engine.status(run_id)
    task_diagnostics = {
        task_id: f"{item['state']}: {item.get('error')}"
        for task_id, item in state["tasks"].items()
    }
    assert state["tasks"]["RELEASE_READINESS"]["state"] == "COMPLETED", task_diagnostics
    implementation = next(
        artifact["result"] for artifact in state["artifacts"].values()
        if artifact["task_id"] == "IMPLEMENTATION"
    )
    decision = json.loads(implementation["files"]["engineering/privacy-decision.json"])
    assert decision["value"] == "no"
    assert decision["rationale"] == "track_referrer=no"
    validation = next(
        artifact["result"] for artifact in state["artifacts"].values()
        if artifact["task_id"] == "TESTING"
    )
    assert json.loads(validation["files"]["local-validation.json"])["returncode"] == 0
    assert state["tasks"]["HUMAN_RELEASE_APPROVAL"]["state"] == "APPROVAL_REQUIRED"
    engine.approve(run_id, "HUMAN_RELEASE_APPROVAL",
                   rationale="Approved release after privacy test and documentation review")
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["workflow_completion_recorded"] is True
    assert engine.verify_audit(run_id)["valid"]


def test_local_brownfield_workflow_tests_baseline_then_approved_enhancement(tmp_path):
    run_root = tmp_path / "runs"
    engine = Engine(run_root, provider=LocalEngineeringProvider())
    run_id = engine.init(ROOT / "workflows/local-brownfield.yaml")
    engine.run(run_id)
    state = engine.status(run_id)
    baseline = next(
        artifact["result"] for artifact in state["artifacts"].values()
        if artifact["task_id"] == "INSPECT_BASELINE"
    )
    assert json.loads(baseline["files"]["local-validation.json"])["returncode"] == 0
    assert state["tasks"]["CHANGE_APPROVAL"]["state"] == "APPROVAL_REQUIRED"
    assert state["tasks"]["IMPLEMENT_ANALYTICS"]["state"] == "PENDING"

    engine.approve(run_id, "CHANGE_APPROVAL",
                   rationale="Approved host-only aggregation; do not retain full referrers")
    engine.run(run_id)
    state = engine.status(run_id)
    task_diagnostics = {
        task_id: f"{item['state']}: {item.get('error')}"
        for task_id, item in state["tasks"].items()
    }
    assert state["tasks"]["RELEASE_READINESS"]["state"] == "COMPLETED", task_diagnostics
    updated = next(
        artifact["result"] for artifact in state["artifacts"].values()
        if artifact["task_id"] == "IMPLEMENT_ANALYTICS"
    )
    source = updated["files"]["engineering/analytics.py"]
    assert "referrer_hosts" in source
    assert "parsed.path" not in source
    regression = next(
        artifact["result"] for artifact in state["artifacts"].values()
        if artifact["task_id"] == "REGRESSION_TESTING"
    )
    test_report = json.loads(regression["files"]["local-validation.json"])
    assert test_report["returncode"] == 0
    assert "Ran 3 tests" in test_report["stderr"]
    assert state["tasks"]["HUMAN_RELEASE_APPROVAL"]["state"] == "APPROVAL_REQUIRED"
    engine.approve(run_id, "HUMAN_RELEASE_APPROVAL",
                   rationale="Approved brownfield release after baseline and regression review")
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["workflow_completion_recorded"] is True
    assert engine.verify_audit(run_id)["valid"]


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


def test_approval_wait_and_rationale_are_persisted_and_audited(tmp_path):
    workflow = tmp_path / "approval-state.yaml"
    workflow.write_text(
        "tasks:\n"
        "  - id: BUILD\n"
        "  - id: REVIEW\n    depends_on: [BUILD]\n    requires_approval: true\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    requested = next(approval for approval in engine.status(run_id)["approvals"]
                     if approval["status"] == "required")
    assert requested["requested_at"]

    engine.approve(run_id, "REVIEW", rationale="Reviewed the produced artifact")
    decisions = engine.status(run_id)["approvals"]
    approved = next(approval for approval in decisions if approval["status"] == "approved")
    assert approved["decided_at"]
    assert approved["wait_seconds"] >= 0
    assert approved["rationale"] == "Reviewed the produced artifact"

    events = [json.loads(line) for line in
              (tmp_path / "runs" / run_id / "audit.jsonl").read_text().splitlines()]
    request_event = next(event for event in events if event["event"] == "APPROVAL_REQUESTED")
    approval_event = next(event for event in events if event["event"] == "APPROVAL_GRANTED")
    assert request_event["requested_at"] == requested["requested_at"]
    assert approval_event["wait_seconds"] == approved["wait_seconds"]
    assert approval_event["rationale"] == approved["rationale"]


def test_stale_approval_version_is_rejected(tmp_path):
    engine = Engine(tmp_path)
    run_id = engine.init(ROOT / "workflows/greenfield.yaml")
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["HUMAN_APPROVAL"]["state"] == "APPROVAL_REQUIRED"
    try:
        engine.approve(run_id, "HUMAN_APPROVAL", authenticated_actor(), artifact_version=999,
                       rationale="Review stale binding")
        assert False
    except ValueError as ex:
        assert "stale" in str(ex)


def test_release_manifest_requires_approval_and_is_invalidated_by_replan(tmp_path):
    workflow = tmp_path / "release.yaml"
    workflow.write_text(
        "scenario: release-test\n"
        "tasks:\n"
        "  - id: BUILD\n"
        "  - id: REVIEW\n    depends_on: [BUILD]\n    requires_approval: true\n"
        "  - id: PACKAGE\n    depends_on: [REVIEW]\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    with pytest.raises(ValueError, match="completed workflow"):
        engine.release_approve(run_id, "Ready")

    engine.approve(run_id, "REVIEW", rationale="Reviewed current build output")
    engine.run(run_id)
    with pytest.raises(ValueError, match="requires a rationale"):
        engine.release_approve(run_id, " ")

    manifest = engine.release_approve(run_id, "Release reviewed package")
    manifest_path = tmp_path / "runs" / run_id / "release-manifest-v1.json"
    original_bytes = manifest_path.read_bytes()
    assert manifest_path.stat().st_mode & 0o222 == 0
    manifest_hash = manifest.pop("manifest_sha256")
    assert hashlib.sha256(
        json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest() == manifest_hash
    assert manifest["release_approval"]["rationale"] == "Release reviewed package"
    assert manifest["execution_type"] == "mock"
    assert manifest["test_evidence"] == []
    assert manifest["test_evidence_status"] == "not_attested_by_orchestrator"
    assert manifest["policy_decisions"]

    engine.replan(run_id, "BUILD")
    release_state = engine.status(run_id)["release_manifests"][0]
    assert release_state["status"] == "superseded"
    assert manifest_path.read_bytes() == original_bytes
    with pytest.raises(ValueError, match="completed workflow"):
        engine.release_approve(run_id, "Approve stale release")
    assert "RELEASE_INVALIDATED" in (
        tmp_path / "runs" / run_id / "audit.jsonl"
    ).read_text()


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
        engine.approve(run_id, "HUMAN_APPROVAL", authenticated_actor(), artifact_version=1,
                       rationale="Review altered artifact")


def test_approval_rejects_modified_artifact_payload(tmp_path):
    engine = Engine(tmp_path)
    run_id = engine.init(ROOT / "workflows/greenfield.yaml")
    engine.run(run_id)
    _, state = engine._read(run_id)
    request = next(a for a in state["approvals"] if a["status"] == "required")
    artifact = state["artifacts"][request["artifact_bindings"][0]["artifact_id"]]
    artifact["result"]["summary"] = "modified after review request"
    engine._write(tmp_path / run_id / "state.json", state)
    with pytest.raises(ValueError, match="stale"):
        engine.approve(run_id, "HUMAN_APPROVAL", authenticated_actor(),
                       rationale="Review altered payload")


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
    engine.reject(run_id, "APPROVED_GATE", authenticated_actor(), "not acceptable")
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


def test_provider_failure_never_silently_falls_back_to_mock(tmp_path):
    class FailingClaude(ClaudeProvider):
        def execute(self, task, workspace):
            raise RuntimeError("Claude unavailable")

    workflow = tmp_path / "workflow.yaml"
    workflow.write_text("tasks:\n  - id: BUILD\n")
    engine = Engine(tmp_path / "runs", provider=FailingClaude())
    run_id = engine.init(workflow)
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["BUILD"]["state"] == "ROLLED_BACK"
    assert not state["artifacts"]
    assert "PROVIDER_FALLBACK" not in (tmp_path / "runs" / run_id / "audit.jsonl").read_text()


def test_resume_rejects_different_provider(tmp_path):
    engine = Engine(tmp_path, provider=AnthropicProvider())
    run_id = engine.init(ROOT / "workflows" / "greenfield.yaml")
    with pytest.raises(ValueError, match="requires provider anthropic"):
        Engine(tmp_path).run(run_id)


def test_replan_refreshes_pending_approval_and_allows_new_review(tmp_path):
    workflow = tmp_path / "workflow.yaml"
    workflow.write_text(
        "tasks:\n"
        "  - id: BUILD\n"
        "  - id: REVIEW\n    depends_on: [BUILD]\n    requires_approval: true\n"
    )
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(workflow)
    engine.run(run_id)
    engine.replan(run_id, "BUILD")
    engine.run(run_id)
    state = engine.status(run_id)
    requests = [a for a in state["approvals"] if a["task_id"] == "REVIEW"]
    assert [a["status"] for a in requests] == ["superseded", "required"]
    assert requests[0]["artifact_bindings"] != requests[1]["artifact_bindings"]
    engine.approve(run_id, "REVIEW", authenticated_actor(), rationale="Reviewed new artifact")
    engine.replan(run_id, "BUILD")
    engine.run(run_id)
    engine.approve(run_id, "REVIEW", authenticated_actor(), rationale="Reviewed revised artifact")
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "Reviewed revised artifact" in audit
    assert '"actor_source": "local-os-uid"' in audit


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
    assert engine.audit_completeness(run_id)["complete"] is True


def test_anthropic_http_provider(tmp_path, monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            json.loads(self.rfile.read(length))
            body = load_provider_fixture("anthropic-messages-response.json")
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
        assert result["summary"] == "simulated fixture response"
        assert (tmp_path / "LIVE.provider.txt").read_text() == "simulated fixture response"
    finally:
        server.shutdown()
        thread.join()


def test_openai_http_provider(tmp_path, monkeypatch):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            json.loads(self.rfile.read(length))
            body = load_provider_fixture("openai-chat-completions-response.json")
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
        assert result["summary"] == "simulated fixture response"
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


def test_main_scenarios_load_and_validate(monkeypatch):
    for name in ("greenfield", "brownfield", "ambiguous"):
        workflow = load_workflow(ROOT / "workflows" / f"{name}.yaml")
        assert validate_dag(workflow)
        assert workflow["scenario"] == name


def test_audit_hmac_verification(monkeypatch, tmp_path):
    monkeypatch.setenv("SDLC_AUDIT_HMAC_KEY", "test-audit-signing-key")
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(ROOT / "workflows" / "greenfield.yaml")
    engine._audit(tmp_path / "runs" / run_id, "SIGNED_TEST", {"run_id": run_id})
    audit_path = tmp_path / "runs" / run_id / "audit.jsonl"
    record = json.loads(audit_path.read_text().splitlines()[-1])
    assert record["record_hmac"]
    assert engine.verify_audit(run_id)["valid"] is True

    record["event"] = "TAMPERED_HMAC_PAYLOAD"
    lines = audit_path.read_text().splitlines()
    lines[-1] = json.dumps(record)
    audit_path.write_text("\n".join(lines) + "\n")
    assert Engine(tmp_path / "runs").verify_audit(run_id)["valid"] is False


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
            Path(workspace, "late.txt").write_text("late")
            return {"status": "completed", "summary": "late", "provider": "slow", "artifacts": []}

    workflow = tmp_path / "timeout.yaml"
    workflow.write_text("tasks:\n  - id: SLOW\n    depends_on: []\n")
    engine = Engine(tmp_path / "runs", provider=SlowProvider(), timeout_seconds=0.01)
    run_id = engine.init(workflow)
    engine.run(run_id)
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert "TASK_TIMEOUT" in audit
    assert not (tmp_path / "runs" / run_id / "partial.txt").exists()
    assert not (tmp_path / "runs" / run_id / "workspaces" / "SLOW" / "attempt-1").exists()


def test_parallel_failure_does_not_remove_successful_workspace(tmp_path):
    class MixedProvider:
        def execute(self, task, workspace):
            Path(workspace, "output.txt").write_text(task["id"])
            if task["id"] == "FAIL":
                raise RuntimeError("validation failed")
            return {"status": "completed", "provider": "mixed", "artifacts": ["output.txt"]}

    workflow = tmp_path / "parallel.yaml"
    workflow.write_text("tasks:\n  - id: GOOD\n  - id: FAIL\n")
    engine = Engine(tmp_path / "runs", provider=MixedProvider(), concurrency=2)
    run_id = engine.init(workflow)
    engine.run(run_id)
    workspaces = tmp_path / "runs" / run_id / "workspaces"
    assert (workspaces / "GOOD" / "attempt-1" / "output.txt").read_text() == "GOOD"
    assert not (workspaces / "FAIL" / "attempt-1").exists()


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


def test_metrics_report_task_duration_and_approval_wait(tmp_path):
    run_dir = tmp_path / "fixture"
    run_dir.mkdir()
    records = [
        {"event": "TASK_STARTED", "timestamp": "2026-01-01T00:00:00+00:00", "task_id": "A"},
        {"event": "TASK_COMPLETED", "timestamp": "2026-01-01T00:00:04+00:00", "task_id": "A"},
        {"event": "APPROVAL_REQUESTED", "timestamp": "2026-01-01T00:00:05+00:00", "task_id": "B"},
        {"event": "APPROVAL_GRANTED", "timestamp": "2026-01-01T00:00:15+00:00", "task_id": "B"},
    ]
    (run_dir / "audit.jsonl").write_text("".join(json.dumps(record) + "\n" for record in records))
    metrics = Engine(tmp_path).metrics("fixture")
    assert metrics["task_duration"] == {"count": 1, "mean_seconds": 4, "median_seconds": 4}
    assert metrics["approval_wait"] == {"count": 1, "mean_seconds": 10, "median_seconds": 10}
    assert metrics["task_success_denominator"] == 1


def test_metrics_cover_failure_recovery_fallback_rollback_and_safe_stop(tmp_path):
    run_dir = tmp_path / "fixture"
    run_dir.mkdir()
    records = [
        {"event": "WORKFLOW_STARTED", "timestamp": "2026-01-01T00:00:00+00:00"},
        {"event": "TASK_STARTED", "timestamp": "2026-01-01T00:00:01+00:00", "task_id": "A"},
        {"event": "TASK_FAILED", "timestamp": "2026-01-01T00:00:02+00:00",
         "task_id": "A", "error": "validation failed"},
        {"event": "RETRY_STARTED", "timestamp": "2026-01-01T00:00:02+00:00", "task_id": "A"},
        {"event": "PROVIDER_FALLBACK", "timestamp": "2026-01-01T00:00:02+00:00",
         "task_id": "A"},
        {"event": "TASK_COMPLETED", "timestamp": "2026-01-01T00:00:04+00:00", "task_id": "A"},
        {"event": "TASK_STARTED", "timestamp": "2026-01-01T00:00:05+00:00", "task_id": "B"},
        {"event": "TASK_FAILED", "timestamp": "2026-01-01T00:00:06+00:00",
         "task_id": "B", "error": "permanent"},
        {"event": "ROLLBACK_STARTED", "timestamp": "2026-01-01T00:00:06+00:00",
         "task_id": "B"},
        {"event": "ROLLBACK_COMPLETED", "timestamp": "2026-01-01T00:00:06+00:00",
         "task_id": "B"},
        {"event": "SAFE_STOP_TRIGGERED", "timestamp": "2026-01-01T00:00:07+00:00"},
        {"event": "WORKFLOW_COMPLETION_BLOCKED", "timestamp": "2026-01-01T00:00:08+00:00"},
    ]
    (run_dir / "audit.jsonl").write_text(
        "".join(json.dumps(record) + "\n" for record in records))

    metrics = Engine(tmp_path).metrics("fixture")

    assert metrics["task_success_rate"] == pytest.approx(1 / 3)
    assert metrics["task_success_denominator"] == 3
    assert metrics["task_retries"] == 1
    assert metrics["mean_time_to_recovery_seconds"] == 2
    assert metrics["provider_fallback_count"] == 1
    assert metrics["rollback_frequency"] == 1
    assert metrics["rollback_count"] == 1
    assert metrics["failed_validation_count"] == 1
    assert metrics["safe_stop_count"] == 1
    assert metrics["workflow_latency_seconds"] is None
    assert metrics["workflow_success"] == 0


def test_provider_failure_result_is_not_accepted(tmp_path):
    class FailureResult:
        def execute(self, task, workspace):
            return {"status": "failed", "summary": "did not complete"}

    workflow = tmp_path / "workflow.yaml"
    workflow.write_text("tasks:\n  - id: BUILD\n")
    engine = Engine(tmp_path / "runs", provider=FailureResult())
    run_id = engine.init(workflow)
    engine.run(run_id)
    assert engine.status(run_id)["tasks"]["BUILD"]["state"] == "ROLLED_BACK"
    assert not engine.status(run_id)["artifacts"]


def test_policy_result_denial_is_not_retried(tmp_path):
    class BadProvider:
        def execute(self, task, workspace):
            return {"status": "completed", "modified_files": ["../../outside"]}

    workflow = tmp_path / "workflow.yaml"
    workflow.write_text("tasks:\n  - id: BUILD\n")
    engine = Engine(tmp_path / "runs", provider=BadProvider())
    run_id = engine.init(workflow)
    engine.run(run_id)
    state = engine.status(run_id)
    assert state["tasks"]["BUILD"]["attempts"] == 1
    assert state["tasks"]["BUILD"]["state"] == "ROLLED_BACK"
    assert "RETRY_STARTED" not in (tmp_path / "runs" / run_id / "audit.jsonl").read_text()


@pytest.mark.parametrize("task_id", ["../outside", "A/B", ".", "A B"])
def test_graph_rejects_task_ids_that_escape_workspace(task_id):
    with pytest.raises(ValueError, match="unsafe characters"):
        validate_dag({"tasks": [{"id": task_id}]})


def test_approval_request_changes_rework_cli(tmp_path):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(ROOT / "orchestrator" / "src")
    env["SDLC_RUN_DIR"] = str(tmp_path / "runs")
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(ROOT / "workflows" / "greenfield.yaml")
    Engine(tmp_path / "runs").run(run_id)
    base = ["python3", "-m", "sdlc"]
    subprocess.run(base + ["request-changes", "--run-id", run_id, "--task-id", "HUMAN_APPROVAL",
                           "--reason", "revise"],
                   cwd=ROOT / "orchestrator", env=env, check=True)
    subprocess.run(base + ["rework", "--run-id", run_id, "--task-id", "HUMAN_APPROVAL"],
                   cwd=ROOT / "orchestrator", env=env, check=True)
    state = Engine(tmp_path / "runs").status(run_id)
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

    engine.approve(run_id, "FINAL_QC", artifact_version=1,
                   rationale="Final quality review passed")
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
    summary = json.loads((tmp_path / "runs" / run_id / "engineering-summary.json").read_text())
    assert {entry["task_id"] for entry in summary["plan"]} == {"BUILD", "FINAL_QC", "RELEASE"}
    assert summary["artifacts"] and summary["validation"] and summary["limitations"]
    engine.run(run_id)
    audit = (tmp_path / "runs" / run_id / "audit.jsonl").read_text()
    assert audit.count('"event": "WORKFLOW_COMPLETED"') == 1


def test_approval_rejects_caller_supplied_identity(tmp_path):
    engine = Engine(tmp_path / "runs")
    run_id = engine.init(ROOT / "workflows" / "greenfield.yaml")
    engine.run(run_id)

    with pytest.raises(ValueError, match="authenticated local account"):
        engine.approve(run_id, "HUMAN_APPROVAL", "forged-reviewer")


def test_cancel_during_provider_execution_discards_workspace_and_result(tmp_path):
    started = threading.Event()
    release = threading.Event()

    class WaitingProvider:
        def execute(self, task, workspace):
            Path(workspace, "partial.txt").write_text("unaccepted")
            started.set()
            assert release.wait(timeout=3)
            Path(workspace, "late.txt").write_text("late")
            return {"status": "completed", "summary": "must not be accepted",
                    "provider": "waiting", "artifacts": []}

    workflow = tmp_path / "cancel-running.yaml"
    workflow.write_text("tasks:\n  - id: BUILD\n    depends_on: []\n")
    run_dir = tmp_path / "runs"
    engine = Engine(run_dir, provider=WaitingProvider(), timeout_seconds=2)
    run_id = engine.init(workflow)
    runner = threading.Thread(target=engine.run, args=(run_id,))
    runner.start()
    assert started.wait(timeout=2)
    Engine(run_dir).cancel(run_id, "test cancellation")
    release.set()
    runner.join(timeout=3)

    assert not runner.is_alive()
    state = Engine(run_dir).status(run_id)
    assert state["tasks"]["BUILD"]["state"] == "SAFE_STOP"
    assert not state["artifacts"]
    assert not (run_dir / run_id / "workspaces" / "BUILD" / "attempt-1").exists()
    audit = (run_dir / run_id / "audit.jsonl").read_text()
    assert "TASK_CANCELLED" in audit


def test_cancel_pending_provider_cleans_workspace_after_late_provider_return(tmp_path):
    started = threading.Event()
    release = threading.Event()

    class LateWriter:
        def execute(self, task, workspace):
            started.set()
            assert release.wait(timeout=3)
            Path(workspace).mkdir(parents=True, exist_ok=True)
            Path(workspace, "late.txt").write_text("unaccepted")
            return {"status": "completed", "summary": "must not be accepted",
                    "provider": "late-writer", "artifacts": []}

    workflow = tmp_path / "cancel-pending.yaml"
    workflow.write_text("tasks:\n  - id: BUILD\n    depends_on: []\n")
    run_dir = tmp_path / "runs"
    engine = Engine(run_dir, provider=LateWriter(), timeout_seconds=0.01)
    run_id = engine.init(workflow)
    runner = threading.Thread(target=engine.run, args=(run_id,))
    runner.start()
    assert started.wait(timeout=2)
    Engine(run_dir).cancel(run_id, "cancel pending provider")
    time.sleep(0.05)
    release.set()
    runner.join(timeout=3)

    assert not runner.is_alive()
    state = Engine(run_dir).status(run_id)
    assert state["tasks"]["BUILD"]["state"] == "SAFE_STOP"
    assert not state["artifacts"]
    assert not (run_dir / run_id / "workspaces" / "BUILD" / "attempt-1").exists()


def test_retry_records_bounded_backoff_before_fallback(tmp_path):
    class OnceFail:
        def __init__(self):
            self.calls = 0

        def execute(self, task, workspace):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("temporary failure")
            return {"status": "completed", "summary": "recovered",
                    "provider": "retry", "artifacts": []}

    workflow = tmp_path / "retry.yaml"
    workflow.write_text("tasks:\n  - id: RETRY\n    depends_on: []\n")
    engine = Engine(tmp_path / "runs", provider=OnceFail(),
                    retry_backoff_seconds=0.001)
    run_id = engine.init(workflow)
    engine.run(run_id)
    events = [json.loads(line) for line in
              (tmp_path / "runs" / run_id / "audit.jsonl").read_text().splitlines()]
    backoff = [event for event in events if event["event"] == "RETRY_BACKOFF"]

    assert len(backoff) == 1
    assert 0 < backoff[0]["seconds"] <= 2
    assert Engine(tmp_path / "runs").status(run_id)["tasks"]["RETRY"]["state"] == "COMPLETED"
