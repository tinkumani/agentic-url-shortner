import json
import os
import threading
import uuid
import subprocess
import hashlib
import shutil
import statistics
import time
import pwd
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path

from .graph import load_workflow, validate_dag
from .model import State, transition
from .providers import (
    MockProvider, LocalEngineeringProvider, ClaudeProvider,
    AnthropicProvider, OpenAIProvider,
)
from .governance import PolicyEngine, PolicyViolation


def now():
    return datetime.now(timezone.utc).isoformat()


def elapsed_seconds(start, end):
    try:
        return (datetime.fromisoformat(end) - datetime.fromisoformat(start)).total_seconds()
    except (TypeError, ValueError):
        return None


def authenticated_actor():
    if not hasattr(os, "geteuid"):
        raise RuntimeError("approval requires a POSIX-authenticated local account")
    uid = os.geteuid()
    username = pwd.getpwuid(uid).pw_name
    return f"uid:{uid}:{username}"


class Engine:
    def __init__(self, run_dir="runs", provider=None, concurrency=4, policy_engine=None,
                 fallback_provider=None, timeout_seconds=120, retry_backoff_seconds=0.1):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.provider = provider or MockProvider()
        self.fallback_provider = fallback_provider
        self.concurrency = concurrency
        self.lock = threading.RLock()
        self.audit = []
        self.policy_engine = policy_engine or PolicyEngine()
        self.timeout_seconds = timeout_seconds
        self.retry_backoff_seconds = max(0, retry_backoff_seconds)

    @staticmethod
    def _provider_name(provider):
        return getattr(provider, "provider_name",
                       type(provider).__name__.replace("Provider", "").lower())

    def _set_state(self, item, target):
        current = State(item["state"])
        item["state"] = transition(current, target).value

    @staticmethod
    def _discard_workspace(workspace):
        path = Path(workspace)
        if path.is_symlink():
            path.unlink()
        elif path.exists():
            shutil.rmtree(path)
        if path.exists() or path.is_symlink():
            raise RuntimeError(f"workspace rollback did not remove {path}")

    def _discard_cancelled_task(self, run_id, task_id, workspace):
        run_dir, state = self._read(run_id)
        item = state["tasks"][task_id]
        if item["state"] == State.RUNNING.value:
            self._set_state(item, State.SAFE_STOP)
        self._audit(run_dir, "TASK_CANCELLED",
                    {"run_id": run_id, "task_id": task_id,
                     "reason": state.get("cancel_reason", "cancel requested")})
        self._write(run_dir / "state.json", state)
        self._discard_workspace(workspace)
        return state

    def init(self, workflow_path):
        workflow = load_workflow(workflow_path)
        validate_dag(workflow)
        run_id = uuid.uuid4().hex[:12]
        run_dir = self.run_dir / run_id
        run_dir.mkdir(parents=True)
        source_commit = None
        source_dirty = None
        try:
            source_commit = subprocess.run(
                ["git", "-C", str(self.run_dir.parent), "rev-parse", "HEAD"],
                check=True, capture_output=True, text=True,
            ).stdout.strip()
            source_dirty = subprocess.run(
                ["git", "-C", str(self.run_dir.parent), "status", "--porcelain"],
                check=True, capture_output=True, text=True,
            ).stdout != ""
        except (FileNotFoundError, subprocess.CalledProcessError):
            source_commit = None
            source_dirty = None
        tasks = {t["id"]: {"task": t, "state": State.PENDING.value,
                           "attempts": 0, "artifact_versions": []}
                 for t in workflow["tasks"]}
        state = {"run_id": run_id, "workflow": str(workflow_path),
                 "scenario": workflow.get("scenario"), "tasks": tasks,
                 "source_snapshot": {"git_commit": source_commit,
                                     "worktree_dirty": source_dirty},
                 "entry_gates": workflow.get("entry_gates", []),
                 "exit_gates": workflow.get("exit_gates", []),
                 "provider": self._provider_name(self.provider),
                 "events": [], "approvals": [], "artifacts": {},
                 "context": {}, "decision_lineage": []}
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "WORKFLOW_STARTED", {"workflow": str(workflow_path),
                                                   "source_snapshot": state["source_snapshot"]})
        if workflow.get("scenario") == "brownfield":
            precondition = self._check_brownfield_precondition(self.run_dir.parent)
            if precondition is not True:
                for item in tasks.values():
                    self._set_state(item, State.SAFE_STOP)
                state["safe_stop_reason"] = precondition
                self._write(run_dir / "state.json", state)
                self._audit(run_dir, "SAFE_STOP_TRIGGERED",
                            {"run_id": run_id, "reason": precondition})
        return run_id

    def _check_brownfield_precondition(self, repository):
        try:
            subprocess.run(["git", "-C", str(repository), "rev-parse", "--verify", "v1-baseline"],
                           check=True, capture_output=True)
        except (FileNotFoundError, subprocess.CalledProcessError):
            return "v1-baseline tag is missing"
        try:
            pom = subprocess.run(["git", "-C", str(repository), "show", "v1-baseline:url-shortener/pom.xml"],
                                 check=True, capture_output=True, text=True).stdout
            cache_files = subprocess.run(["git", "-C", str(repository), "grep", "-I", "-l",
                                          "-E", "Caffeine|spring-cache|CacheManager|@EnableCaching",
                                          "v1-baseline", "--", "url-shortener"],
                                         capture_output=True, text=True)
        except (FileNotFoundError, subprocess.CalledProcessError) as ex:
            return f"unable to inspect v1-baseline: {ex}"
        if "caffeine" in pom.lower() or "spring-boot-starter-cache" in pom.lower() or cache_files.stdout.strip():
            return "v1-baseline contains caching code or dependencies"
        return True

    def _paths(self, run_id):
        run_dir = self.run_dir / run_id
        return run_dir, run_dir / "state.json"

    def _read(self, run_id):
        run_dir, state_path = self._paths(run_id)
        if not state_path.exists():
            raise KeyError(f"unknown run {run_id}")
        with open(state_path, encoding="utf-8") as f:
            return run_dir, json.load(f)

    def _write(self, path, value):
        tmp = path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(value, f, indent=2, sort_keys=True)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)

    def _audit(self, run_dir, event, details):
        with self.lock:
            audit_path = run_dir / "audit.jsonl"
            previous = "GENESIS"
            sequence = 0
            if audit_path.exists():
                previous_hash = "GENESIS"
                expected_sequence = 0
                for expected_sequence, line in enumerate(audit_path.read_text(encoding="utf-8").splitlines(), 1):
                    if not line:
                        raise RuntimeError("audit append refused: empty audit record")
                    existing = json.loads(line)
                    if existing.get("sequence") != expected_sequence:
                        raise RuntimeError("audit append refused: audit sequence is invalid")
                    if existing.get("previous_hash") != previous_hash:
                        raise RuntimeError("audit append refused: audit chain is invalid")
                    supplied_hash = existing.get("record_hash")
                    unsigned = {k: v for k, v in existing.items()
                                if k not in ("record_hash", "record_hmac")}
                    canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
                    if not supplied_hash or supplied_hash != hashlib.sha256(canonical).hexdigest():
                        raise RuntimeError("audit append refused: audit record hash is invalid")
                    previous_hash = supplied_hash
                sequence = expected_sequence
                previous = previous_hash
            redacted = self._redact(details)
            record = {"sequence": sequence + 1, "event": event, "timestamp": now(),
                      "correlation_id": uuid.uuid4().hex, **redacted,
                      "previous_hash": previous}
            canonical = json.dumps({k: v for k, v in record.items() if k != "record_hash"},
                                   sort_keys=True, separators=(",", ":")).encode("utf-8")
            record["record_hash"] = hashlib.sha256(canonical).hexdigest()
            hmac_key = os.environ.get("SDLC_AUDIT_HMAC_KEY")
            if hmac_key:
                import hmac
                record["record_hmac"] = hmac.new(
                    hmac_key.encode("utf-8"),
                    json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8"),
                    hashlib.sha256,
                ).hexdigest()
            fd = os.open(audit_path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
            try:
                payload = (json.dumps(record, sort_keys=True) + "\n").encode("utf-8")
                written = os.write(fd, payload)
                if written != len(payload):
                    raise RuntimeError("audit append refused: short write")
                os.fsync(fd)
            finally:
                os.close(fd)
            self.audit.append(record)

    @staticmethod
    def _redact(value):
        sensitive = ("secret", "token", "password", "authorization", "api_key", "credential")
        if isinstance(value, dict):
            return {key: "[REDACTED]" if any(mark in str(key).lower() for mark in sensitive)
                    else Engine._redact(item) for key, item in value.items()}
        if isinstance(value, list):
            return [Engine._redact(item) for item in value]
        return value

    def verify_audit(self, run_id):
        run_dir = self.run_dir / run_id
        audit_path = run_dir / "audit.jsonl"
        if not audit_path.exists():
            return {"valid": False, "reason": "audit missing"}
        previous = "GENESIS"
        for sequence, line in enumerate(audit_path.read_text(encoding="utf-8").splitlines(), 1):
            record = json.loads(line)
            if record.get("sequence") != sequence:
                return {"valid": False, "reason": f"sequence mismatch at {sequence}"}
            if record.get("previous_hash") != previous:
                return {"valid": False, "reason": f"chain mismatch at {sequence}"}
            supplied_hash = record.pop("record_hash", None)
            supplied_hmac = record.pop("record_hmac", None)
            canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
            if supplied_hash != hashlib.sha256(canonical).hexdigest():
                return {"valid": False, "reason": f"hash mismatch at {sequence}"}
            hmac_key = os.environ.get("SDLC_AUDIT_HMAC_KEY")
            if hmac_key:
                import hmac
                signed_payload = json.dumps(
                    {**record, "record_hash": supplied_hash},
                    sort_keys=True, separators=(",", ":"),
                ).encode("utf-8")
                expected_hmac = hmac.new(
                    hmac_key.encode("utf-8"), signed_payload, hashlib.sha256,
                ).hexdigest()
                if supplied_hmac != expected_hmac:
                    return {"valid": False, "reason": f"HMAC mismatch at {sequence}"}
            elif supplied_hmac is not None:
                return {"valid": False, "reason": f"HMAC key missing at {sequence}"}
            previous = supplied_hash
        return {"valid": True, "events": sequence if 'sequence' in locals() else 0}

    def status(self, run_id):
        _, state = self._read(run_id)
        return state

    def run(self, run_id):
        run_dir, state = self._read(run_id)
        configured_provider = self._provider_name(self.provider)
        if configured_provider != state.get("provider"):
            raise ValueError(f"run requires provider {state.get('provider')}, not {configured_provider}")
        if state.get("cancel_requested"):
            self._audit(run_dir, "SAFE_STOP_TRIGGERED",
                        {"run_id": run_id, "reason": state.get("cancel_reason", "cancel requested")})
            return state
        workflow = load_workflow(state["workflow"])
        validate_dag(workflow)
        entry_gate_tasks = self._gate_tasks(workflow, "entry_gates")
        exit_gate_tasks = self._gate_tasks(workflow, "exit_gates")
        with self.lock:
            for item in state["tasks"].values():
                if item["state"] == State.RUNNING.value:
                    self._set_state(item, State.FAILED)
                    self._audit(run_dir, "TASK_FAILED",
                                {"run_id": run_id, "task_id": item["task"]["id"],
                                 "error": "orchestrator restart interrupted task"})
                    self._audit(run_dir, "RESTART_RECONCILED",
                                {"run_id": run_id, "task_id": item["task"]["id"],
                                 "from_state": "RUNNING", "to_state": "FAILED"})
            self._mark_ready(state, entry_gate_tasks, run_dir, run_id)
            if entry_gate_tasks and all(state["tasks"][task_id]["state"] in (
                    State.COMPLETED.value, State.APPROVED.value) for task_id in entry_gate_tasks):
                for gate in workflow.get("entry_gates", []):
                    gate_id = gate.get("id") if isinstance(gate, dict) else gate
                    gate_key = str(gate_id)
                    if gate_key not in state.setdefault("gate_passages", []):
                        state["gate_passages"].append(gate_key)
                        self._audit(run_dir, "GATE_PASSED",
                                    {"run_id": run_id, "gate": gate_key, "gate_type": "entry",
                                     "tasks": sorted(self._gate_tasks(workflow, "entry_gates", gate_id))})
            if str(state.get("scenario", "")).startswith("ambiguous"):
                for item in state["tasks"].values():
                    if (item["state"] == State.APPROVAL_REQUIRED.value
                            and item["task"]["id"] in {"PRIVACY_DECISION", "PRIVACY_CLARIFICATION"}):
                        self._set_state(item, State.SAFE_STOP)
                        self._audit(run_dir, "SAFE_STOP_TRIGGERED",
                                    {"run_id": run_id, "task_id": item["task"]["id"],
                                     "reason": "human privacy decisions required"})
            self._write(run_dir / "state.json", state)

        while True:
            _, state = self._read(run_id)
            ready = [t for t in state["tasks"].values()
                     if t["state"] == State.READY.value
                     and not t["task"].get("requires_approval")]
            if not ready:
                break
            discarded_workspaces = []
            with ThreadPoolExecutor(max_workers=self.concurrency) as pool:
                futures = {}
                for item in ready[:self.concurrency]:
                    task = item["task"]
                    try:
                        self.policy_engine.validate_task(task)
                        self._audit(run_dir, "POLICY_CHECK_PASSED",
                                    {"run_id": run_id, "task_id": task["id"],
                                     "decision": "allow", "stage": "task"})
                    except PolicyViolation as ex:
                        self._audit(run_dir, "POLICY_DENIED",
                                    {"run_id": run_id, "task_id": task["id"],
                                     "decision": "deny", "stage": "task",
                                     "reason": str(ex)})
                        self._set_state(item, State.FAILED)
                        item["error"] = str(ex)
                        self._audit(run_dir, "TASK_FAILED", {"run_id": run_id, "task_id": task["id"],
                                                             "error": str(ex)})
                        self._write(run_dir / "state.json", state)
                        continue
                    try:
                        bound_inputs = self._bind_inputs(state, task)
                        approval_decisions = self._approval_decisions(state, task)
                        item["input_bindings"] = [
                            {key: value for key, value in binding.items() if key != "files"}
                            for binding in bound_inputs
                        ]
                    except ValueError as ex:
                        self._set_state(item, State.FAILED)
                        item["error"] = str(ex)
                        self._audit(run_dir, "TASK_FAILED",
                                    {"run_id": run_id, "task_id": task["id"], "error": str(ex)})
                        self._write(run_dir / "state.json", state)
                        continue
                    self._audit(run_dir, "INPUTS_BOUND",
                                {"run_id": run_id, "task_id": task["id"],
                                 "bindings": item["input_bindings"]})
                    execution_task = dict(
                        task,
                        _input_bindings=bound_inputs,
                        _approval_decisions=approval_decisions,
                    )
                    self._set_state(item, State.RUNNING)
                    item["attempts"] += 1
                    workspace = run_dir / "workspaces" / task["id"] / f"attempt-{item['attempts']}"
                    workspace.mkdir(parents=True, exist_ok=True)
                    self._write(run_dir / "state.json", state)
                    self._audit(run_dir, "TASK_STARTED", {"run_id": run_id, "task_id": task["id"]})
                    execution_provider = self.fallback_provider if item.get("fallback_provider") else self.provider
                    futures[pool.submit(execution_provider.execute, execution_task,
                                         str(workspace))] = (item, workspace, execution_task)
                done, pending = wait(futures, timeout=self.timeout_seconds)
                for future in done:
                    item, workspace, task = futures[future]
                    latest_state = self.status(run_id)
                    if latest_state.get("cancel_requested"):
                        future.cancel()
                        state = self._discard_cancelled_task(run_id, task["id"], workspace)
                        discarded_workspaces.append(workspace)
                        continue
                    try:
                        result = future.result()
                        self._validate_provider_result(task, result)
                        self.policy_engine.validate_result(result, task)
                        self._audit(run_dir, "POLICY_CHECK_PASSED",
                                    {"run_id": run_id, "task_id": task["id"],
                                     "decision": "allow", "stage": "result"})
                        self._set_state(item, State.VALIDATING)
                        item["result"] = result
                        artifact = self._record_artifact(state, task, result, item["attempts"])
                        self._set_state(item, State.COMPLETED)
                        state["decision_lineage"].append({
                            "task_id": task["id"], "artifact_id": artifact["artifact_id"],
                            "artifact_hash": artifact["hash"], "timestamp": now()
                        })
                        self._audit(run_dir, "TASK_COMPLETED", {"run_id": run_id, "task_id": task["id"]})
                        self._audit(run_dir, "ARTIFACT_CREATED",
                                    {"run_id": run_id, "task_id": task["id"],
                                     "artifact_version": artifact["version"],
                                     "artifact_id": artifact["artifact_id"],
                                     "artifact_hash": artifact["hash"]})
                    except Exception as ex:
                        if isinstance(ex, PolicyViolation):
                            self._audit(run_dir, "POLICY_DENIED",
                                        {"run_id": run_id, "task_id": task["id"],
                                         "decision": "deny", "stage": "result",
                                         "reason": str(ex)})
                        if isinstance(ex, TimeoutError) or "timed out" in str(ex).lower():
                            self._audit(run_dir, "TASK_TIMEOUT",
                                        {"run_id": run_id, "task_id": task["id"],
                                         "timeout_seconds": self.timeout_seconds})
                        discarded_workspaces.append(workspace)
                        if (item["attempts"] < 3 and not isinstance(ex, PolicyViolation)
                                and "policy" not in str(ex).lower() and "validation" not in str(ex).lower()):
                            self._set_state(item, State.FAILED)
                            self._set_state(item, State.RETRYING)
                            item["error"] = str(ex)
                            self._audit(run_dir, "TASK_FAILED",
                                        {"run_id": run_id, "task_id": task["id"],
                                         "error": str(ex), "attempt": item["attempts"]})
                            self._audit(run_dir, "RETRY_STARTED",
                                        {"run_id": run_id, "task_id": task["id"], "attempt": item["attempts"]})
                            backoff = min(self.retry_backoff_seconds * (2 ** (item["attempts"] - 1)), 2.0)
                            if backoff:
                                self._audit(run_dir, "RETRY_BACKOFF",
                                            {"run_id": run_id, "task_id": task["id"],
                                             "attempt": item["attempts"], "seconds": backoff})
                                time.sleep(backoff)
                            if self.fallback_provider is not None and not item.get("fallback_provider"):
                                item["fallback_provider"] = True
                                self._audit(run_dir, "PROVIDER_FALLBACK",
                                            {"run_id": run_id, "task_id": task["id"],
                                             "from": type(self.provider).__name__.replace("Provider", "").lower(),
                                             "to": type(self.fallback_provider).__name__.replace("Provider", "").lower()})
                            self._set_state(item, State.READY)
                        else:
                            self._set_state(item, State.FAILED)
                            item["error"] = str(ex)
                            self._audit(run_dir, "TASK_FAILED",
                                        {"run_id": run_id, "task_id": task["id"], "error": str(ex)})
                            self._set_state(item, State.ROLLED_BACK)
                            self._audit(run_dir, "ROLLBACK_STARTED",
                                        {"run_id": run_id, "task_id": task["id"]})
                            self._discard_workspace(workspace)
                            self._audit(run_dir, "ROLLBACK_COMPLETED",
                                        {"run_id": run_id, "task_id": task["id"],
                                         "disposition": "workspace changes not accepted"})
                    self._write(run_dir / "state.json", state)
                for future in pending:
                    item, workspace, task = futures[future]
                    future.cancel()
                    latest_state = self.status(run_id)
                    if latest_state.get("cancel_requested"):
                        state = self._discard_cancelled_task(run_id, task["id"], workspace)
                        discarded_workspaces.append(workspace)
                        continue
                    self._audit(run_dir, "TASK_TIMEOUT",
                                {"run_id": run_id, "task_id": task["id"],
                                 "timeout_seconds": self.timeout_seconds})
                    discarded_workspaces.append(workspace)
                    self._set_state(item, State.FAILED)
                    item["error"] = "task execution timed out"
                    self._audit(run_dir, "TASK_FAILED",
                                {"run_id": run_id, "task_id": task["id"],
                                 "error": "task execution timed out"})
                    self._set_state(item, State.ROLLED_BACK)
                    self._audit(run_dir, "ROLLBACK_STARTED",
                                {"run_id": run_id, "task_id": task["id"]})
                    self._discard_workspace(workspace)
                    self._audit(run_dir, "ROLLBACK_COMPLETED",
                                {"run_id": run_id, "task_id": task["id"],
                                 "disposition": "workspace changes not accepted"})
                    self._write(run_dir / "state.json", state)
            for workspace in discarded_workspaces:
                self._discard_workspace(workspace)
            state = self.status(run_id)
            if state.get("cancel_requested"):
                break
            self._mark_ready(state, entry_gate_tasks, run_dir, run_id)
            if str(state.get("scenario", "")).startswith("ambiguous"):
                for item in state["tasks"].values():
                    if (item["state"] == State.APPROVAL_REQUIRED.value
                            and item["task"]["id"] in {"PRIVACY_DECISION", "PRIVACY_CLARIFICATION"}):
                        self._set_state(item, State.SAFE_STOP)
                        self._audit(run_dir, "SAFE_STOP_TRIGGERED",
                                    {"run_id": run_id, "task_id": item["task"]["id"],
                                     "reason": "human privacy decisions required"})
            if entry_gate_tasks and all(state["tasks"][task_id]["state"] in (
                    State.COMPLETED.value, State.APPROVED.value) for task_id in entry_gate_tasks):
                for gate in workflow.get("entry_gates", []):
                    gate_id = gate.get("id") if isinstance(gate, dict) else gate
                    gate_key = str(gate_id)
                    if gate_key not in state.setdefault("gate_passages", []):
                        state["gate_passages"].append(gate_key)
                        self._audit(run_dir, "GATE_PASSED",
                                    {"run_id": run_id, "gate": gate_key, "gate_type": "entry",
                                     "tasks": sorted(self._gate_tasks(workflow, "entry_gates", gate_id))})
            self._write(run_dir / "state.json", state)
        exit_passed = (
            all(item["state"] in (State.COMPLETED.value, State.APPROVED.value)
                for item in state["tasks"].values())
            and all(state["tasks"][task_id]["state"] in (State.COMPLETED.value, State.APPROVED.value)
                    for task_id in exit_gate_tasks)
        )
        if exit_passed:
            for gate in workflow.get("exit_gates", []):
                gate_id = gate.get("id") if isinstance(gate, dict) else gate
                gate_key = str(gate_id)
                if gate_key not in state.setdefault("gate_passages", []):
                    state["gate_passages"].append(gate_key)
                    self._audit(run_dir, "GATE_PASSED",
                                {"run_id": run_id, "gate": gate_key, "gate_type": "exit",
                                 "tasks": sorted(self._gate_tasks(workflow, "exit_gates", gate_id))})
            if not state.get("workflow_completion_recorded"):
                self._audit(run_dir, "WORKFLOW_COMPLETED", {"run_id": run_id})
                state["workflow_completion_recorded"] = True
        else:
            self._audit(run_dir, "WORKFLOW_COMPLETION_BLOCKED",
                        {"run_id": run_id, "exit_gate_tasks": sorted(exit_gate_tasks),
                         "task_states": {task_id: state["tasks"][task_id]["state"]
                                         for task_id in exit_gate_tasks}})
        self._write(run_dir / "state.json", state)
        self._write_engineering_summary(run_dir, state)
        return state

    @staticmethod
    def _bind_inputs(state, task):
        declarations = task.get("input_artifacts")
        if declarations is None:
            declarations = task.get("inputs", {})
        if not declarations:
            return []
        bindings = []
        if isinstance(declarations, dict):
            declarations = declarations.items()
        else:
            declarations = [(str(source), source) for source in declarations]
        for name, source_task in declarations:
            source_id = source_task if isinstance(source_task, str) else str(source_task)
            candidates = [artifact for artifact in state["artifacts"].values()
                          if artifact["task_id"] == source_id and not artifact.get("stale", False)]
            if not candidates:
                raise ValueError(f"task {task['id']} input {name} has no upstream artifact "
                                 f"from {source_id}")
            artifact = max(candidates, key=lambda value: value["version"])
            if not Engine._artifact_integrity(artifact):
                raise ValueError(f"task {task['id']} input {name} has a corrupt upstream artifact")
            bindings.append({"name": str(name), "source_task": source_id,
                             "artifact_id": artifact["artifact_id"],
                             "artifact_hash": artifact["hash"],
                             "files": artifact["result"].get("files", {})})
        return bindings

    @staticmethod
    def _approval_decisions(state, task):
        decisions = []
        for dependency in task.get("depends_on", []):
            approvals = [approval for approval in state.get("approvals", [])
                         if approval.get("task_id") == dependency
                         and approval.get("status") == "approved"]
            if not approvals:
                continue
            approval = approvals[-1]
            for binding in approval.get("artifact_bindings", []):
                artifact = state.get("artifacts", {}).get(binding.get("artifact_id"))
                if (artifact is None or artifact.get("stale", False)
                        or artifact.get("hash") != binding.get("artifact_hash")
                        or artifact.get("version") != binding.get("artifact_version")
                        or not Engine._artifact_integrity(artifact)):
                    raise ValueError(f"approval decision for {dependency} is stale")
            decisions.append({
                "task_id": dependency,
                "actor": approval.get("actor"),
                "rationale": approval.get("rationale"),
                "artifact_bindings": approval.get("artifact_bindings", []),
            })
        return decisions

    @staticmethod
    def _gate_tasks(workflow, gate_name, gate_id=None):
        result = set()
        for gate in workflow.get(gate_name, []):
            if isinstance(gate, str):
                if gate_id is not None and gate != gate_id:
                    continue
                result.update([gate])
            elif isinstance(gate, dict):
                if gate_id is not None and gate.get("id") != gate_id:
                    continue
                result.update(gate.get("tasks", []))
        return result

    def _record_artifact(self, state, task, result, version):
        payload = json.dumps({"task": task["id"], "result": result, "version": version},
                             sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        artifact_id = f"{state['run_id']}:{task['id']}:v{version}"
        record = {"artifact_id": artifact_id, "task_id": task["id"], "version": version,
                  "hash": digest, "timestamp": now(), "result": result}
        state["artifacts"][artifact_id] = record
        item = state["tasks"][task["id"]]
        item["artifact_versions"].append({"artifact_id": artifact_id, "version": version, "hash": digest})
        return record

    @staticmethod
    def _artifact_integrity(artifact):
        payload = json.dumps({"task": artifact["task_id"], "result": artifact["result"],
                              "version": artifact["version"]},
                             sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(payload).hexdigest() == artifact.get("hash")

    @staticmethod
    def _validate_provider_result(task, result):
        if not isinstance(result, dict):
            raise ValueError("validation failed: provider result must be an object")
        if result.get("status") != "completed":
            raise ValueError("validation failed: provider did not return a completed result")
        if not isinstance(result.get("provider"), str) or not result["provider"].strip():
            raise ValueError("validation failed: provider identity is missing")
        if "execution_type" not in result:
            result["execution_type"] = (
                "mock" if result["provider"] == "mock" else "configured-adapter"
            )
        contract = task.get("result_contract")
        if contract:
            required_fields = contract.get("required_fields", [])
            missing = [name for name in required_fields
                       if name not in result or result[name] in (None, "", [], {})]
            if missing:
                raise ValueError(
                    f"validation failed: provider result missing fields: {sorted(missing)}"
                )
            required_artifacts = set(contract.get("required_artifacts", []))
            declared_artifacts = set(result.get("artifacts", []))
            workspace_files = set(result.get("workspace_files", []))
            missing_artifacts = sorted(required_artifacts - declared_artifacts - workspace_files)
            if missing_artifacts:
                raise ValueError(
                    f"validation failed: provider result missing artifacts: {missing_artifacts}"
                )

    def _write_engineering_summary(self, run_dir, state):
        counts = {}
        for item in state["tasks"].values():
            counts[item["state"]] = counts.get(item["state"], 0) + 1
        try:
            commit = subprocess.run(["git", "-C", str(self.run_dir.parent), "rev-parse", "HEAD"],
                                    check=True, capture_output=True, text=True).stdout.strip()
        except (FileNotFoundError, subprocess.CalledProcessError):
            commit = None
        summary = {
            "run_id": state["run_id"],
            "scenario": state.get("scenario"),
            "workflow": state["workflow"],
            "provider": state.get("provider"),
            "execution_type": (
                "mock" if state.get("provider") == "mock" else
                "deterministic-local-engineering"
                if state.get("provider") == "local-engineering" else
                "mixed-adapter-and-mock" if any(
                    item.get("result", {}).get("provider") == "mock"
                    for item in state["tasks"].values()
                ) else "configured-provider-adapter"
            ),
            "commit": commit,
            "timestamp": now(),
            "environment": {"python": os.sys.version.split()[0]},
            "task_state_counts": counts,
            "plan": [{"task_id": task_id, "depends_on": item["task"].get("depends_on", []),
                      "state": item["state"]}
                     for task_id, item in state["tasks"].items()],
            "artifacts": [{"artifact_id": artifact["artifact_id"], "hash": artifact["hash"],
                           "stale": artifact.get("stale", False)}
                          for artifact in state["artifacts"].values()],
            "approvals": state.get("approvals", []),
            "rationale": "Dependencies and approval gates are defined by the selected workflow.",
            "validation": (
                "Declared local test commands and workspace policy checks were executed; "
                "their evidence is in task artifacts."
                if state.get("provider") == "local-engineering" else
                "Task states reflect provider results and local policy checks, not independent code or test verification."
            ),
            "risks": "Provider isolation, authenticated approvals, durable concurrency and cancellation are incomplete.",
            "assumptions": "The workflow and caller-provided approval identities are trusted inputs.",
            "limitations": (
                "Deterministic local engineering tasks are source-defined and are not LLM/provider-generated."
                if state.get("provider") == "local-engineering" else
                "Mock executions demonstrate orchestration only and do not constitute independent engineering verification."
            )
        }
        self._write(run_dir / "engineering-summary.json", summary)
        lines = [
            f"# Engineering Summary: {summary['scenario']}",
            "",
            f"- Run: `{state['run_id']}`",
            f"- Provider: `{summary['provider']}` ({summary['execution_type']})",
            f"- Task states: `{json.dumps(counts, sort_keys=True)}`",
            "",
            "## Scope",
            ("This deterministic local workflow writes source-defined artifacts and executes the declared local tests; "
             "it is not an external or LLM-provider run."
             if summary["execution_type"] == "deterministic-local-engineering" else
             "This summary records orchestrator execution evidence. Mock-provider task results are demonstrations, not independent engineering work."),
            "",
            "## Plan and rationale",
            summary["rationale"],
            "```json",
            json.dumps(summary["plan"], indent=2),
            "```",
            "",
            "## Artifacts",
            "```json",
            json.dumps(summary["artifacts"], indent=2),
            "```",
            "",
            "## Validation, risks, assumptions and limitations",
            summary["validation"],
            summary["risks"],
            summary["assumptions"],
            summary["limitations"],
            "",
            "## Approvals",
            json.dumps(summary["approvals"], indent=2),
        ]
        (run_dir / "engineering-summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _mark_ready(self, state, entry_gate_tasks=None, run_dir=None, run_id=None):
        entry_gate_tasks = entry_gate_tasks or set()
        entry_passed = all(state["tasks"][task_id]["state"] == State.COMPLETED.value
                           for task_id in entry_gate_tasks)
        for item in state["tasks"].values():
            if item["state"] != State.PENDING.value:
                continue
            if item["task"]["id"] not in entry_gate_tasks and entry_gate_tasks and not entry_passed:
                continue
            deps = item["task"].get("depends_on", [])
            if all(state["tasks"][d]["state"] == State.COMPLETED.value for d in deps):
                if item["task"].get("requires_approval"):
                    self._set_state(item, State.APPROVAL_REQUIRED)
                    if not any(a["task_id"] == item["task"]["id"] and a["status"] == "required"
                               for a in state["approvals"]):
                        bindings = self._approval_artifact_bindings(state, item["task"])
                        versions = {binding["artifact_version"] for binding in bindings}
                        artifact_version = next(iter(versions)) if len(versions) == 1 else None
                        requested_at = now()
                        state["approvals"].append({
                            "task_id": item["task"]["id"],
                            "status": "required",
                            "artifact_version": artifact_version,
                            "artifact_bindings": bindings,
                            "requested_at": requested_at,
                        })
                        if run_dir is not None:
                            self._audit(run_dir, "APPROVAL_REQUESTED",
                                        {"run_id": run_id, "task_id": item["task"]["id"],
                                         "requested_at": requested_at})
                else:
                    self._set_state(item, State.READY)

    def _approval_artifact_bindings(self, state, task):
        bindings = []
        for source_task in task.get("depends_on", []):
            candidates = [artifact for artifact in state["artifacts"].values()
                          if artifact["task_id"] == source_task and not artifact.get("stale", False)]
            if not candidates:
                continue
            artifact = max(candidates, key=lambda value: value["version"])
            bindings.append({
                "artifact_id": artifact["artifact_id"],
                "artifact_hash": artifact["hash"],
                "artifact_version": artifact["version"],
            })
        return bindings

    @staticmethod
    def _approval_actor(actor):
        authenticated = authenticated_actor()
        if actor is not None and actor != authenticated:
            raise ValueError("approval identity must come from the authenticated local account")
        return authenticated

    def approve(self, run_id, task_id, actor=None, artifact_version=None, rationale=None, role=None):
        actor = self._approval_actor(actor)
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("approval requires a rationale")
        role = role or os.environ.get("SDLC_APPROVAL_ROLE", "human-reviewer")
        if not isinstance(role, str) or not role.strip():
            raise ValueError("approval role must be a non-empty string")
        run_dir, state = self._read(run_id)
        item = state["tasks"].get(task_id)
        if not item or item["state"] not in (State.APPROVAL_REQUIRED.value, State.SAFE_STOP.value):
            raise ValueError("task is not awaiting approval")
        required = [a for a in state["approvals"] if a["task_id"] == task_id and a["status"] == "required"]
        if not required:
            raise ValueError("approval request has no artifact version")
        request = required[-1]
        bindings = request.get("artifact_bindings", [])
        if not bindings:
            raise ValueError("approval request has no immutable artifact binding")
        for binding in bindings:
            artifact = state["artifacts"].get(binding["artifact_id"])
            if (artifact is None or artifact.get("stale", False)
                    or artifact.get("hash") != binding["artifact_hash"]
                    or artifact.get("version") != binding["artifact_version"]
                    or not self._artifact_integrity(artifact)):
                raise ValueError("approval artifact version is stale")
        current_version = request.get("artifact_version")
        if artifact_version is not None and current_version is not None and int(artifact_version) != int(current_version):
            raise ValueError("approval artifact version is stale")
        if artifact_version is not None and current_version is None:
            if int(artifact_version) not in {binding["artifact_version"] for binding in bindings}:
                raise ValueError("approval artifact version is stale")
        if item["task"].get("executor") == actor:
            raise ValueError("task executor cannot self-approve")
        prior_approvals = [a for a in state["approvals"]
                           if a["task_id"] == task_id and a["status"] == "approved"
                           and a["actor"] == actor and a.get("artifact_bindings") == bindings]
        if prior_approvals:
            raise ValueError("approval actor cannot approve the task again")
        decided_at = now()
        wait_seconds = elapsed_seconds(request.get("requested_at"), decided_at)
        self._set_state(item, State.APPROVED)
        state["approvals"].append({"task_id": task_id, "status": "approved",
                                   "actor": actor, "artifact_version": current_version,
                                   "role": role.strip(),
                                   "artifact_bindings": bindings,
                                   "rationale": rationale.strip(),
                                   "decided_at": decided_at, "wait_seconds": wait_seconds})
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "APPROVAL_GRANTED", {"run_id": run_id, "task_id": task_id,
                                                    "actor": actor,
                                                    "actor_source": "local-os-uid",
                                                    "role": role.strip(),
                                                    "rationale": rationale.strip(),
                                                    "artifact_bindings": bindings,
                                                    "decided_at": decided_at,
                                                    "wait_seconds": wait_seconds})
        self._set_state(item, State.COMPLETED)
        self._write(run_dir / "state.json", state)

    def release_approve(self, run_id, rationale, actor=None):
        actor = self._approval_actor(actor)
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("release approval requires a rationale")
        run_dir, state = self._read(run_id)
        if not state.get("workflow_completion_recorded") or any(
                item["state"] != State.COMPLETED.value for item in state["tasks"].values()):
            raise ValueError("release approval requires a completed workflow")
        required_task_ids = {
            task_id for task_id, item in state["tasks"].items()
            if item["task"].get("requires_approval")
        }
        for task_id in required_task_ids:
            decisions = [approval for approval in state["approvals"]
                         if approval["task_id"] == task_id]
            if not decisions or decisions[-1]["status"] != "approved":
                raise ValueError(f"release approval requires current human approval for {task_id}")
        audit_status = self.verify_audit(run_id)
        if not audit_status["valid"]:
            raise ValueError(f"release approval requires a valid audit: {audit_status['reason']}")
        completeness = self.audit_completeness(run_id)
        if not completeness["complete"]:
            raise ValueError("release approval requires complete audit evidence")

        artifacts = []
        for artifact in state["artifacts"].values():
            if artifact.get("stale") or not self._artifact_integrity(artifact):
                raise ValueError("release approval requires current, intact artifacts")
            artifacts.append({
                "artifact_id": artifact["artifact_id"],
                "task_id": artifact["task_id"],
                "version": artifact["version"],
                "sha256": artifact["hash"],
            })
        artifacts.sort(key=lambda artifact: artifact["artifact_id"])

        repository = self.run_dir.parent
        try:
            commit = subprocess.run(
                ["git", "-C", str(repository), "rev-parse", "HEAD"],
                check=True, capture_output=True, text=True,
            ).stdout.strip()
            worktree = subprocess.run(
                ["git", "-C", str(repository), "status", "--porcelain"],
                check=True, capture_output=True, text=True,
            ).stdout.splitlines()
        except (FileNotFoundError, subprocess.CalledProcessError):
            commit, worktree = None, None
        audit_lines = (run_dir / "audit.jsonl").read_text(encoding="utf-8").splitlines()
        audit_head = json.loads(audit_lines[-1])["record_hash"] if audit_lines else "GENESIS"
        policy_decisions = []
        for line in audit_lines:
            event = json.loads(line)
            if event["event"].startswith("POLICY_"):
                policy_decisions.append({
                    "sequence": event["sequence"],
                    "event": event["event"],
                    "task_id": event.get("task_id"),
                    "decision": event.get("decision"),
                })
        test_evidence = []
        if state.get("provider") == "local-engineering":
            for task_id, item in state["tasks"].items():
                result = item.get("result", {})
                if result.get("provider") != "local-engineering":
                    continue
                artifact = next((candidate for candidate in state["artifacts"].values()
                                 if candidate["task_id"] == task_id
                                 and not candidate.get("stale", False)), None)
                for command_result in result.get("commands", []):
                    if command_result.get("returncode") != 0:
                        raise ValueError(f"release approval found a failed local test command in {task_id}")
                    output = (command_result.get("stdout", "") + "\0" +
                              command_result.get("stderr", "")).encode("utf-8")
                    test_evidence.append({
                        "task_id": task_id,
                        "execution_type": result.get("execution_type"),
                        "command": command_result.get("command"),
                        "returncode": 0,
                        "output_sha256": hashlib.sha256(output).hexdigest(),
                        "artifact_id": artifact.get("artifact_id") if artifact else None,
                        "artifact_sha256": artifact.get("hash") if artifact else None,
                    })
        previous_releases = state.setdefault("release_manifests", [])
        version = len(previous_releases) + 1
        manifest = {
            "schema_version": 1,
            "run_id": run_id,
            "release_version": version,
            "scenario": state.get("scenario"),
            "workflow": state["workflow"],
            "provider": state.get("provider"),
            "execution_type": (
                "mock" if state.get("provider") == "mock" else
                "deterministic-local-engineering"
                if state.get("provider") == "local-engineering" else
                "mixed-provider-results" if any(
                    item.get("result", {}).get("provider") == "mock"
                    for item in state["tasks"].values()
                ) else "configured-provider-adapter"
            ),
            "source": {
                "commit": commit,
                "worktree_clean": bool(worktree == []),
                "uncommitted_path_count": len(worktree) if worktree is not None else None,
            },
            "created_at": now(),
            "release_approval": {"actor": actor, "actor_source": "local-os-uid",
                                 "rationale": rationale.strip()},
            "artifacts": artifacts,
            "task_states": {task_id: item["state"] for task_id, item in state["tasks"].items()},
            "policy_decisions": policy_decisions,
            "approvals": state.get("approvals", []),
            "audit_head_sha256": audit_head,
            "test_evidence": test_evidence,
            "test_evidence_status": (
                "recorded-local-command-output" if test_evidence
                else "not_attested_by_orchestrator"
            ),
            "limitations": [
                "This manifest records local workflow and approval evidence; it does not certify production readiness.",
                ("Local command exit statuses and output hashes are recorded; tests are source-defined "
                 "and are not independently reviewed."
                 if test_evidence else
                 "No test results are attested unless the configured workflow captures them."),
                "The local OS account identifies the approver; separate human identities and SSO are not provided.",
            ],
        }
        canonical = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode("utf-8")
        manifest_hash = hashlib.sha256(canonical).hexdigest()
        manifest["manifest_sha256"] = manifest_hash
        manifest_path = run_dir / f"release-manifest-v{version}.json"
        fd = os.open(manifest_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o400)
        try:
            payload = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
            if os.write(fd, payload) != len(payload):
                raise RuntimeError("release manifest write failed")
            os.fsync(fd)
        finally:
            os.close(fd)
        previous_releases.append({
            "version": version,
            "path": manifest_path.name,
            "sha256": manifest_hash,
            "status": "approved",
            "artifacts": [{"artifact_id": artifact["artifact_id"], "sha256": artifact["sha256"]}
                          for artifact in artifacts],
        })
        self._audit(run_dir, "RELEASE_APPROVED",
                    {"run_id": run_id, "release_version": version, "actor": actor,
                     "actor_source": "local-os-uid", "rationale": rationale.strip(),
                     "manifest_sha256": manifest_hash})
        self._write(run_dir / "state.json", state)
        return manifest

    def reject(self, run_id, task_id, actor=None, rationale=None):
        actor = self._approval_actor(actor)
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("rejection requires a rationale")
        run_dir, state = self._read(run_id)
        item = state["tasks"].get(task_id)
        if not item or item["state"] not in (State.APPROVAL_REQUIRED.value, State.SAFE_STOP.value):
            raise ValueError("task is not awaiting approval")
        self._set_state(item, State.BLOCKED)
        request = None
        for approval in state["approvals"]:
            if approval["task_id"] == task_id and approval["status"] == "required":
                approval["status"] = "superseded"
                request = approval
        decided_at = now()
        wait_seconds = elapsed_seconds(request.get("requested_at"), decided_at) if request else None
        state["approvals"].append({"task_id": task_id, "status": "rejected",
                                   "actor": actor, "rationale": rationale.strip(),
                                   "decided_at": decided_at, "wait_seconds": wait_seconds})
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "APPROVAL_REJECTED",
                    {"run_id": run_id, "task_id": task_id, "actor": actor,
                     "actor_source": "local-os-uid", "rationale": rationale.strip(),
                     "decided_at": decided_at, "wait_seconds": wait_seconds})

    def request_changes(self, run_id, task_id, actor=None, rationale=None):
        actor = self._approval_actor(actor)
        if not isinstance(rationale, str) or not rationale.strip():
            raise ValueError("requesting changes requires a rationale")
        run_dir, state = self._read(run_id)
        item = state["tasks"].get(task_id)
        if not item or item["state"] != State.APPROVAL_REQUIRED.value:
            raise ValueError("task is not awaiting approval")
        self._set_state(item, State.BLOCKED)
        request = None
        for approval in state["approvals"]:
            if approval["task_id"] == task_id and approval["status"] == "required":
                approval["status"] = "superseded"
                request = approval
        decided_at = now()
        wait_seconds = elapsed_seconds(request.get("requested_at"), decided_at) if request else None
        state["approvals"].append({"task_id": task_id, "status": "changes_requested",
                                   "actor": actor, "rationale": rationale.strip(),
                                   "decided_at": decided_at, "wait_seconds": wait_seconds})
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "APPROVAL_CHANGES_REQUESTED",
                    {"run_id": run_id, "task_id": task_id, "actor": actor,
                     "actor_source": "local-os-uid", "rationale": rationale.strip(),
                     "decided_at": decided_at, "wait_seconds": wait_seconds})

    def rework(self, run_id, task_id):
        run_dir, state = self._read(run_id)
        item = state["tasks"].get(task_id)
        if not item or item["state"] != State.BLOCKED.value:
            raise ValueError("task is not blocked for rework")
        self._set_state(item, State.PENDING)
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "REWORK_STARTED", {"run_id": run_id, "task_id": task_id})

    def replan(self, run_id, changed_task_id):
        run_dir, state = self._read(run_id)
        if changed_task_id not in state["tasks"]:
            raise KeyError(f"unknown task {changed_task_id}")
        for release in state.get("release_manifests", []):
            if release["status"] == "approved":
                release["status"] = "superseded"
                release["superseded_at"] = now()
                self._audit(run_dir, "RELEASE_INVALIDATED",
                            {"run_id": run_id, "release_version": release["version"],
                             "reason": "workflow replanned"})
        state["workflow_completion_recorded"] = False
        state["gate_passages"] = []
        changed_item = state["tasks"][changed_task_id]
        if changed_item["state"] == State.COMPLETED.value:
            self._set_state(changed_item, State.INVALIDATED)
            self._set_state(changed_item, State.PENDING)
        elif changed_item["state"] not in (State.PENDING.value, State.INVALIDATED.value):
            changed_item["state"] = State.PENDING.value
        for artifact_id, artifact in state["artifacts"].items():
            if artifact["task_id"] == changed_task_id:
                artifact["stale"] = True
                artifact["superseded_at"] = now()
        affected = set()
        changed = {changed_task_id}
        while changed:
            candidates = set()
            for task_id, item in state["tasks"].items():
                deps = item["task"].get("depends_on", [])
                if set(deps) & changed:
                    candidates.add(task_id)
            changed = candidates - affected - {changed_task_id}
            affected |= candidates
        affected.discard(changed_task_id)
        invalidated_tasks = affected | {changed_task_id}
        for approval in state["approvals"]:
            if approval["task_id"] in invalidated_tasks and approval["status"] in ("required", "approved"):
                approval["status"] = "superseded"
        affected_items = []
        for task_id in affected:
            item = state["tasks"][task_id]
            if item["state"] in (State.COMPLETED.value, State.INVALIDATED.value):
                self._set_state(item, State.INVALIDATED)
                self._set_state(item, State.PENDING)
            elif item["state"] in (State.READY.value, State.APPROVAL_REQUIRED.value,
                                   State.APPROVED.value, State.BLOCKED.value,
                                   State.FAILED.value, State.ROLLED_BACK.value,
                                   State.SAFE_STOP.value):
                item["state"] = State.PENDING.value
            item.pop("input_bindings", None)
            item["stale"] = True
            affected_items.append(task_id)
            for artifact in state["artifacts"].values():
                if artifact["task_id"] == task_id:
                    artifact["stale"] = True
                    artifact["superseded_at"] = now()
        self._audit(run_dir, "REPLAN_STARTED",
                    {"run_id": run_id, "changed_task_id": changed_task_id,
                     "affected_tasks": sorted(affected_items)})
        self._audit(run_dir, "LINEAGE_INVALIDATED",
                    {"run_id": run_id, "changed_task_id": changed_task_id,
                     "affected_tasks": sorted(affected_items)})
        self._write(run_dir / "state.json", state)
        return sorted(affected_items)

    def cancel(self, run_id, reason="cancel requested"):
        run_dir, state = self._read(run_id)
        cancelled = []
        for task_id, item in state["tasks"].items():
            if item["state"] in (State.RUNNING.value, State.READY.value, State.PENDING.value):
                self._set_state(item, State.SAFE_STOP)
                cancelled.append(task_id)
        state["cancel_requested"] = True
        state["cancel_reason"] = reason
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "CANCEL_REQUESTED", {"run_id": run_id, "reason": reason,
                                                   "tasks": sorted(cancelled)})
        self._audit(run_dir, "SAFE_STOP_TRIGGERED", {"run_id": run_id, "reason": reason,
                                                      "tasks": sorted(cancelled)})
        return sorted(cancelled)

    def audit_completeness(self, run_id):
        run_dir, state = self._read(run_id)
        audit_path = run_dir / "audit.jsonl"
        if not audit_path.exists():
            return {"complete": False, "missing": ["audit.jsonl"]}
        records = [json.loads(line) for line in audit_path.read_text(encoding="utf-8").splitlines() if line]
        events = [record["event"] for record in records]
        missing = []
        if "WORKFLOW_STARTED" not in events:
            missing.append("WORKFLOW_STARTED")
        terminal = {"WORKFLOW_COMPLETED", "WORKFLOW_COMPLETION_BLOCKED", "SAFE_STOP_TRIGGERED"}
        if not terminal.intersection(events):
            missing.append("workflow terminal event")
        for task_id, item in state["tasks"].items():
            task_events = [record for record in records if record.get("task_id") == task_id]
            task_event_names = {record["event"] for record in task_events}
            state_name = item["state"]
            is_approval_completed = item["task"].get("requires_approval") and "APPROVAL_GRANTED" in task_event_names
            if state_name == State.COMPLETED.value and "TASK_COMPLETED" not in task_event_names and not is_approval_completed:
                missing.append(f"{task_id}:TASK_COMPLETED")
            if state_name in (State.FAILED.value, State.ROLLED_BACK.value) and "TASK_FAILED" not in task_event_names:
                missing.append(f"{task_id}:TASK_FAILED")
            if state_name == State.APPROVAL_REQUIRED.value and not (
                    {"APPROVAL_REQUESTED", "APPROVAL_GRANTED", "APPROVAL_REJECTED",
                     "APPROVAL_CHANGES_REQUESTED"}.intersection(task_event_names)):
                missing.append(f"{task_id}:approval event")
        for artifact_id, artifact in state["artifacts"].items():
            if not any(record["event"] == "ARTIFACT_CREATED"
                       and record.get("task_id") == artifact["task_id"]
                       and record.get("artifact_id") == artifact_id
                       for record in records):
                missing.append(f"{artifact_id}:ARTIFACT_CREATED")
        return {"complete": not missing, "missing": missing,
                "records": len(records), "workflow": state["run_id"]}

    def metrics(self, run_id):
        run_dir = self.run_dir / run_id
        events = []
        audit = run_dir / "audit.jsonl"
        if audit.exists():
            events = [json.loads(line) for line in audit.read_text().splitlines()]
        completed = sum(e["event"] == "TASK_COMPLETED" for e in events)
        failed = sum(e["event"] == "TASK_FAILED" for e in events)
        started = [e for e in events if e["event"] == "TASK_STARTED"]
        completed_events = [e for e in events if e["event"] == "TASK_COMPLETED"]
        workflow_start = next((e for e in events if e["event"] == "WORKFLOW_STARTED"), None)
        workflow_end = next((e for e in events if e["event"] == "WORKFLOW_COMPLETED"), None)
        def seconds_between(start, end):
            try:
                return (datetime.fromisoformat(end.replace("Z", "+00:00")) -
                        datetime.fromisoformat(start.replace("Z", "+00:00"))).total_seconds()
            except (TypeError, ValueError):
                return None
        workflow_latency = None
        if workflow_start and workflow_end:
            workflow_latency = seconds_between(workflow_start["timestamp"], workflow_end["timestamp"])
        mttr_samples = []
        retry_events = [e for e in events if e["event"] == "RETRY_STARTED"]
        for retry in retry_events:
            later = [e for e in completed_events
                     if e.get("task_id") == retry.get("task_id") and e["timestamp"] >= retry["timestamp"]]
            if later:
                mttr_samples.append(seconds_between(retry["timestamp"], later[0]["timestamp"]))
        mttr_samples = [value for value in mttr_samples if value is not None]
        mttr = sum(mttr_samples) / len(mttr_samples) if mttr_samples else None
        task_starts = {}
        approval_requests = {}
        task_durations = []
        approval_waits = []
        for event in events:
            task_id = event.get("task_id")
            event_type = event["event"]
            if event_type == "TASK_STARTED":
                task_starts[task_id] = event["timestamp"]
            elif event_type in ("TASK_COMPLETED", "TASK_FAILED", "TASK_TIMEOUT"):
                start = task_starts.pop(task_id, None)
                duration = seconds_between(start, event["timestamp"]) if start else None
                if duration is not None:
                    task_durations.append(duration)
            elif event_type == "APPROVAL_REQUESTED":
                approval_requests[task_id] = event["timestamp"]
            elif event_type in ("APPROVAL_GRANTED", "APPROVAL_REJECTED", "APPROVAL_CHANGES_REQUESTED"):
                start = approval_requests.pop(task_id, None)
                duration = seconds_between(start, event["timestamp"]) if start else None
                if duration is not None:
                    approval_waits.append(duration)
        def summarize(samples):
            return {"count": len(samples),
                    "mean_seconds": statistics.mean(samples) if samples else None,
                    "median_seconds": statistics.median(samples) if samples else None}
        return {"task_success_rate": completed / (completed + failed) if completed + failed else 0,
                "task_success_denominator": completed + failed,
                "workflow_success": 1 if workflow_end is not None else 0,
                "task_retries": sum(e["event"] == "RETRY_STARTED" for e in events),
                "rollback_frequency": sum(e["event"] == "ROLLBACK_STARTED" for e in events),
                "rollback_count": sum(e["event"] == "ROLLBACK_COMPLETED" for e in events),
                "mean_time_to_recovery_seconds": mttr,
                "recovery_sample_count": len(mttr_samples),
                "task_duration": summarize(task_durations),
                "approval_wait": summarize(approval_waits),
                "provider_fallback_count": sum(e["event"] == "PROVIDER_FALLBACK" for e in events),
                "failed_validation_count": sum(e["event"] == "TASK_FAILED" and "validation" in str(e).lower() for e in events),
                "replanning_frequency": sum(e["event"] == "REPLAN_STARTED" for e in events),
                "safe_stop_count": sum(e["event"] == "SAFE_STOP_TRIGGERED" for e in events),
                "workflow_latency_seconds": workflow_latency,
                "task_starts": len(started),
                "task_completions": len(completed_events),
                "events": len(events)}
