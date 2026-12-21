import json
import os
import threading
import uuid
import subprocess
import hashlib
import shutil
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timezone
from pathlib import Path

from .graph import load_workflow, validate_dag
from .model import State, transition
from .providers import MockProvider, ClaudeProvider, AnthropicProvider, OpenAIProvider
from .governance import PolicyEngine, PolicyViolation


def now():
    return datetime.now(timezone.utc).isoformat()


class Engine:
    def __init__(self, run_dir="runs", provider=None, concurrency=4, policy_engine=None,
                 fallback_provider=None, timeout_seconds=120):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.provider = provider or MockProvider()
        self.fallback_provider = fallback_provider or (
            MockProvider() if isinstance(self.provider, (ClaudeProvider, AnthropicProvider, OpenAIProvider)) else None
        )
        self.concurrency = concurrency
        self.lock = threading.RLock()
        self.audit = []
        self.policy_engine = policy_engine or PolicyEngine()
        self.timeout_seconds = timeout_seconds

    def _set_state(self, item, target):
        current = State(item["state"])
        item["state"] = transition(current, target).value

    def init(self, workflow_path):
        workflow = load_workflow(workflow_path)
        validate_dag(workflow)
        run_id = uuid.uuid4().hex[:12]
        run_dir = self.run_dir / run_id
        run_dir.mkdir(parents=True)
        tasks = {t["id"]: {"task": t, "state": State.PENDING.value,
                           "attempts": 0, "artifact_versions": []}
                 for t in workflow["tasks"]}
        state = {"run_id": run_id, "workflow": str(workflow_path),
                 "scenario": workflow.get("scenario"), "tasks": tasks,
                 "entry_gates": workflow.get("entry_gates", []),
                 "exit_gates": workflow.get("exit_gates", []),
                 "provider": type(self.provider).__name__.replace("Provider", "").lower(),
                 "events": [], "approvals": [], "artifacts": {},
                 "context": {}, "decision_lineage": []}
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "WORKFLOW_STARTED", {"workflow": str(workflow_path)})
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
                    unsigned = {k: v for k, v in existing.items() if k != "record_hash"}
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
            canonical = json.dumps(record, sort_keys=True, separators=(",", ":")).encode("utf-8")
            if supplied_hash != hashlib.sha256(canonical).hexdigest():
                return {"valid": False, "reason": f"hash mismatch at {sequence}"}
            previous = supplied_hash
        return {"valid": True, "events": sequence if 'sequence' in locals() else 0}

    def status(self, run_id):
        _, state = self._read(run_id)
        return state

    def run(self, run_id):
        run_dir, state = self._read(run_id)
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
            if state.get("scenario") == "ambiguous":
                for item in state["tasks"].values():
                    if item["state"] == State.APPROVAL_REQUIRED.value:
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
            with ThreadPoolExecutor(max_workers=self.concurrency) as pool:
                futures = {}
                for item in ready[:self.concurrency]:
                    task = item["task"]
                    try:
                        self.policy_engine.validate_task(task)
                    except PolicyViolation as ex:
                        self._set_state(item, State.FAILED)
                        item["error"] = str(ex)
                        self._audit(run_dir, "TASK_FAILED", {"run_id": run_id, "task_id": task["id"],
                                                             "error": str(ex)})
                        self._write(run_dir / "state.json", state)
                        continue
                    try:
                        bound_inputs = self._bind_inputs(state, task)
                        item["input_bindings"] = bound_inputs
                    except ValueError as ex:
                        self._set_state(item, State.FAILED)
                        item["error"] = str(ex)
                        self._audit(run_dir, "TASK_FAILED",
                                    {"run_id": run_id, "task_id": task["id"], "error": str(ex)})
                        self._write(run_dir / "state.json", state)
                        continue
                    task["_input_bindings"] = bound_inputs
                    self._audit(run_dir, "INPUTS_BOUND",
                                {"run_id": run_id, "task_id": task["id"],
                                 "bindings": bound_inputs})
                    self._snapshot_workspace(run_dir, task["id"])
                    self._set_state(item, State.RUNNING)
                    item["attempts"] += 1
                    self._write(run_dir / "state.json", state)
                    self._audit(run_dir, "TASK_STARTED", {"run_id": run_id, "task_id": task["id"]})
                    execution_provider = self.fallback_provider if item.get("fallback_provider") else self.provider
                    futures[pool.submit(execution_provider.execute, task, str(run_dir))] = item
                done, pending = wait(futures, timeout=self.timeout_seconds)
                for future in done:
                    item = futures[future]
                    task = item["task"]
                    try:
                        result = future.result()
                        self.policy_engine.validate_result(result, task)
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
                        if isinstance(ex, TimeoutError) or "timed out" in str(ex).lower():
                            self._audit(run_dir, "TASK_TIMEOUT",
                                        {"run_id": run_id, "task_id": task["id"],
                                         "timeout_seconds": self.timeout_seconds})
                        self._restore_workspace(run_dir, task["id"])
                        if item["attempts"] < 3 and "policy" not in str(ex).lower() and "validation" not in str(ex).lower():
                            self._set_state(item, State.FAILED)
                            self._set_state(item, State.RETRYING)
                            item["error"] = str(ex)
                            self._audit(run_dir, "RETRY_STARTED",
                                        {"run_id": run_id, "task_id": task["id"], "attempt": item["attempts"]})
                            if isinstance(self.provider, (ClaudeProvider, AnthropicProvider, OpenAIProvider)) and not item.get("fallback_provider"):
                                item["fallback_provider"] = True
                                self._audit(run_dir, "PROVIDER_FALLBACK",
                                            {"run_id": run_id, "task_id": task["id"],
                                             "from": type(self.provider).__name__.replace("Provider", "").lower(),
                                             "to": "mock"})
                            self._set_state(item, State.READY)
                        else:
                            self._set_state(item, State.FAILED)
                            item["error"] = str(ex)
                            self._audit(run_dir, "TASK_FAILED",
                                        {"run_id": run_id, "task_id": task["id"], "error": str(ex)})
                            self._set_state(item, State.ROLLED_BACK)
                            self._audit(run_dir, "ROLLBACK_STARTED",
                                        {"run_id": run_id, "task_id": task["id"]})
                            self._audit(run_dir, "ROLLBACK_COMPLETED",
                                        {"run_id": run_id, "task_id": task["id"],
                                         "disposition": "workspace changes not accepted"})
                    self._write(run_dir / "state.json", state)
                for future in pending:
                    item = futures[future]
                    task = item["task"]
                    future.cancel()
                    self._audit(run_dir, "TASK_TIMEOUT",
                                {"run_id": run_id, "task_id": task["id"],
                                 "timeout_seconds": self.timeout_seconds})
                    self._restore_workspace(run_dir, task["id"])
                    self._set_state(item, State.FAILED)
                    item["error"] = "task execution timed out"
                    self._audit(run_dir, "TASK_FAILED",
                                {"run_id": run_id, "task_id": task["id"],
                                 "error": "task execution timed out"})
                    self._set_state(item, State.ROLLED_BACK)
                    self._audit(run_dir, "ROLLBACK_STARTED",
                                {"run_id": run_id, "task_id": task["id"]})
                    self._audit(run_dir, "ROLLBACK_COMPLETED",
                                {"run_id": run_id, "task_id": task["id"],
                                 "disposition": "workspace changes not accepted"})
                    self._write(run_dir / "state.json", state)
            self._mark_ready(state, entry_gate_tasks, run_dir, run_id)
            if state.get("scenario") == "ambiguous":
                for item in state["tasks"].values():
                    if item["state"] == State.APPROVAL_REQUIRED.value:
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
            self._audit(run_dir, "WORKFLOW_COMPLETED", {"run_id": run_id})
        else:
            self._audit(run_dir, "WORKFLOW_COMPLETION_BLOCKED",
                        {"run_id": run_id, "exit_gate_tasks": sorted(exit_gate_tasks),
                         "task_states": {task_id: state["tasks"][task_id]["state"]
                                         for task_id in exit_gate_tasks}})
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
            bindings.append({"name": str(name), "source_task": source_id,
                             "artifact_id": artifact["artifact_id"],
                             "artifact_hash": artifact["hash"]})
        return bindings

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

    def _snapshot_workspace(self, run_dir, task_id):
        snapshot = run_dir / "snapshots" / task_id
        if snapshot.exists():
            shutil.rmtree(snapshot)
        snapshot.mkdir(parents=True)
        protected = {"snapshots", "state.json", "audit.jsonl", "engineering-summary.json",
                     "engineering-summary.md"}
        for source in run_dir.iterdir():
            if source.name in protected:
                continue
            destination = snapshot / source.name
            if source.is_dir():
                shutil.copytree(source, destination)
            else:
                shutil.copy2(source, destination)

    def _restore_workspace(self, run_dir, task_id):
        snapshot = run_dir / "snapshots" / task_id
        protected = {"snapshots", "state.json", "audit.jsonl", "engineering-summary.json",
                     "engineering-summary.md"}
        for source in run_dir.iterdir():
            if source.name in protected:
                continue
            if source.is_dir():
                shutil.rmtree(source)
            else:
                source.unlink()
        if snapshot.exists():
            for source in snapshot.iterdir():
                destination = run_dir / source.name
                if source.is_dir():
                    shutil.copytree(source, destination)
                else:
                    shutil.copy2(source, destination)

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
            "execution_type": "mock" if state.get("provider") == "mock" else "real-adapter",
            "commit": commit,
            "timestamp": now(),
            "environment": {"python": os.sys.version.split()[0]},
            "task_state_counts": counts,
            "approvals": state.get("approvals", []),
            "limitations": "Mock executions demonstrate orchestration only and do not constitute independent engineering verification."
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
            "This summary records orchestrator execution evidence. Mock-provider task results are demonstrations, not independent engineering work.",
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
                        state["approvals"].append({
                            "task_id": item["task"]["id"],
                            "status": "required",
                            "artifact_version": artifact_version,
                            "artifact_bindings": bindings,
                        })
                        if run_dir is not None:
                            self._audit(run_dir, "APPROVAL_REQUESTED",
                                        {"run_id": run_id, "task_id": item["task"]["id"]})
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

    def approve(self, run_id, task_id, actor, artifact_version=None, rationale=None):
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
                    or artifact.get("version") != binding["artifact_version"]):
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
                           and a["actor"] == actor]
        if prior_approvals:
            raise ValueError("approval actor cannot approve the task again")
        self._set_state(item, State.APPROVED)
        state["approvals"].append({"task_id": task_id, "status": "approved",
                                   "actor": actor, "artifact_version": current_version,
                                   "artifact_bindings": bindings,
                                   "rationale": rationale})
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "APPROVAL_GRANTED", {"run_id": run_id, "task_id": task_id,
                                                    "actor": actor,
                                                    "artifact_bindings": bindings})
        self._set_state(item, State.COMPLETED)
        self._write(run_dir / "state.json", state)

    def reject(self, run_id, task_id, actor, rationale=None):
        run_dir, state = self._read(run_id)
        item = state["tasks"].get(task_id)
        if not item or item["state"] not in (State.APPROVAL_REQUIRED.value, State.SAFE_STOP.value):
            raise ValueError("task is not awaiting approval")
        self._set_state(item, State.BLOCKED)
        for approval in state["approvals"]:
            if approval["task_id"] == task_id and approval["status"] == "required":
                approval["status"] = "superseded"
        state["approvals"].append({"task_id": task_id, "status": "rejected",
                                   "actor": actor, "rationale": rationale})
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "APPROVAL_REJECTED",
                    {"run_id": run_id, "task_id": task_id, "actor": actor, "rationale": rationale})

    def request_changes(self, run_id, task_id, actor, rationale=None):
        run_dir, state = self._read(run_id)
        item = state["tasks"].get(task_id)
        if not item or item["state"] != State.APPROVAL_REQUIRED.value:
            raise ValueError("task is not awaiting approval")
        self._set_state(item, State.BLOCKED)
        for approval in state["approvals"]:
            if approval["task_id"] == task_id and approval["status"] == "required":
                approval["status"] = "superseded"
        state["approvals"].append({"task_id": task_id, "status": "changes_requested",
                                   "actor": actor, "rationale": rationale})
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "APPROVAL_CHANGES_REQUESTED",
                    {"run_id": run_id, "task_id": task_id, "actor": actor, "rationale": rationale})

    def rework(self, run_id, task_id):
        run_dir, state = self._read(run_id)
        item = state["tasks"].get(task_id)
        if not item or item["state"] != State.BLOCKED.value:
            raise ValueError("task is not blocked for rework")
        self._set_state(item, State.PENDING)
        bindings = self._approval_artifact_bindings(state, item["task"])
        versions = {binding["artifact_version"] for binding in bindings}
        artifact_version = next(iter(versions)) if len(versions) == 1 else None
        state["approvals"].append({"task_id": task_id, "status": "required",
                                   "artifact_version": artifact_version,
                                   "artifact_bindings": bindings})
        self._write(run_dir / "state.json", state)
        self._audit(run_dir, "REWORK_STARTED", {"run_id": run_id, "task_id": task_id})

    def replan(self, run_id, changed_task_id):
        run_dir, state = self._read(run_id)
        if changed_task_id not in state["tasks"]:
            raise KeyError(f"unknown task {changed_task_id}")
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
                item["state"] = State.SAFE_STOP.value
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
        return {"task_success_rate": completed / (completed + failed) if completed + failed else 0,
                "workflow_success": 1 if workflow_end is not None else 0,
                "task_retries": sum(e["event"] == "RETRY_STARTED" for e in events),
                "rollback_frequency": sum(e["event"] == "ROLLBACK_STARTED" for e in events),
                "rollback_count": sum(e["event"] == "ROLLBACK_COMPLETED" for e in events),
                "mean_time_to_recovery_seconds": mttr,
                "provider_fallback_count": sum(e["event"] == "PROVIDER_FALLBACK" for e in events),
                "failed_validation_count": sum(e["event"] == "TASK_FAILED" and "validation" in str(e).lower() for e in events),
                "replanning_frequency": sum(e["event"] == "REPLAN_STARTED" for e in events),
                "safe_stop_count": sum(e["event"] == "SAFE_STOP_TRIGGERED" for e in events),
                "workflow_latency_seconds": workflow_latency,
                "task_starts": len(started),
                "task_completions": len(completed_events),
                "events": len(events)}
