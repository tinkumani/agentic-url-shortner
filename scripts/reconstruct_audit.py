#!/usr/bin/env python3
import json
import hashlib
import sys
from pathlib import Path


def fail(message):
    raise SystemExit(message)


def verify_chain(records):
    previous = "GENESIS"
    for sequence, record in enumerate(records, 1):
        if record.get("sequence") != sequence:
            fail(f"sequence mismatch at {sequence}")
        if record.get("previous_hash") != previous:
            fail(f"chain predecessor mismatch at {sequence}")
        supplied_hash = record.get("record_hash")
        unsigned = {key: value for key, value in record.items() if key != "record_hash"}
        canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if not supplied_hash or supplied_hash != hashlib.sha256(canonical).hexdigest():
            fail(f"hash mismatch at {sequence}")
        previous = supplied_hash


def state_issues(run_dir, records):
    state_path = run_dir / "state.json"
    if not state_path.exists():
        return []
    state = json.loads(state_path.read_text(encoding="utf-8"))
    events = [record["event"] for record in records]
    issues = []

    if "WORKFLOW_STARTED" not in events:
        issues.append("missing WORKFLOW_STARTED")

    for task_id, task in state.get("tasks", {}).items():
        task_events = [record["event"] for record in records if record.get("task_id") == task_id]
        task_state = task.get("state")
        if task_state == "COMPLETED" and "TASK_COMPLETED" not in task_events and "APPROVAL_GRANTED" not in task_events:
            issues.append(f"{task_id}:TASK_COMPLETED")
        if task_state == "APPROVAL_REQUIRED" and not (
                {"APPROVAL_REQUESTED", "APPROVAL_GRANTED", "APPROVAL_REJECTED",
                 "APPROVAL_CHANGES_REQUESTED"} & set(task_events)):
            issues.append(f"{task_id}:approval event")
        if task_state == "FAILED" and "TASK_FAILED" not in task_events:
            issues.append(f"{task_id}:TASK_FAILED")

    if any(task.get("state") in ("COMPLETED", "APPROVED") for task in state.get("tasks", {}).values()) and "WORKFLOW_COMPLETED" not in events:
        terminal_states = {task.get("state") for task in state.get("tasks", {}).values()}
        if "COMPLETED" in terminal_states and all(task.get("state") in ("COMPLETED", "APPROVED", "INVALIDATED")
                                                    for task in state.get("tasks", {}).values()):
            issues.append("missing WORKFLOW_COMPLETED")

    artifacts = state.get("artifacts", {})
    for approval in state.get("approvals", []):
        if approval.get("status") != "approved":
            continue
        for binding in approval.get("artifact_bindings", []):
            artifact = artifacts.get(binding.get("artifact_id"))
            if (artifact is None or artifact.get("stale", False)
                    or artifact.get("hash") != binding.get("artifact_hash")
                    or artifact.get("version") != binding.get("artifact_version")):
                issues.append(f"{approval.get('task_id')}:stale approved binding")
    return issues


def reconstruct(run_dir):
    audit = run_dir / "audit.jsonl"
    if not audit.exists():
        raise SystemExit(f"audit missing: {audit}")
    records = [json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines() if line]
    verify_chain(records)
    issues = state_issues(run_dir, records)
    if issues:
        raise SystemExit("audit completeness/stale-approval issues: " + "; ".join(sorted(set(issues))))
    lifecycle = []
    for record in records:
        if record["event"] in {
            "TASK_STARTED", "TASK_COMPLETED", "TASK_FAILED", "TASK_TIMEOUT",
            "RETRY_STARTED", "ROLLBACK_STARTED", "ROLLBACK_COMPLETED",
            "GATE_PASSED", "APPROVAL_GRANTED", "APPROVAL_REJECTED",
            "APPROVAL_CHANGES_REQUESTED", "REPLAN_STARTED", "LINEAGE_INVALIDATED",
            "SAFE_STOP_TRIGGERED", "CANCEL_REQUESTED",
        }:
            lifecycle.append({
                "sequence": record["sequence"],
                "timestamp": record["timestamp"],
                "correlation_id": record["correlation_id"],
                "event": record["event"],
                "task_id": record.get("task_id"),
                "gate": record.get("gate"),
            })
    print(json.dumps({"run_id": run_dir.name, "records": len(records),
                      "lifecycle": lifecycle}, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: reconstruct_audit.py RUN_DIR")
    reconstruct(Path(sys.argv[1]))
