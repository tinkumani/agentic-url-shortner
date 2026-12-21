import fnmatch
import posixpath
from pathlib import Path

import yaml


class PolicyViolation(ValueError):
    pass


class PolicyEngine:
    def __init__(self, policy_dir=None):
        if policy_dir is None:
            policy_dir = Path(__file__).resolve().parents[3] / "policies"
        self.policy_dir = Path(policy_dir)

    def _load(self, name):
        path = self.policy_dir / name
        if not path.exists():
            return {}
        with open(path, encoding="utf-8") as handle:
            return yaml.safe_load(handle) or {}

    def validate_task(self, task):
        autonomy = self._load("autonomy.yaml")
        allowed_level = autonomy.get("maximum_execute_level", "L2")
        task_level = task.get("autonomy_level", "L2")
        if task_level not in {"L0", "L1", "L2"}:
            raise PolicyViolation(f"autonomy level {task_level} is not permitted")
        levels = {"L0": 0, "L1": 1, "L2": 2}
        if levels[task_level] > levels.get(allowed_level, 2):
            raise PolicyViolation(f"autonomy level {task_level} exceeds policy maximum {allowed_level}")
        if task.get("can_approve_self", False):
            raise PolicyViolation("agents cannot approve their own work")

        execution = self._load("execution.yaml")
        command = task.get("command")
        if command:
            prohibited = execution.get("prohibited_commands", [])
            if any(token in command for token in prohibited):
                raise PolicyViolation("command is prohibited by execution policy")
            allowed_prefixes = execution.get("allowed_command_prefixes")
            if allowed_prefixes and not any(command.strip().startswith(prefix) for prefix in allowed_prefixes):
                raise PolicyViolation("command is not allowlisted by execution policy")
        serialized = str(task).lower()
        if any(marker in serialized for marker in ("anthropic_api_key=", "openai_api_key=", "private_key=")):
            raise PolicyViolation("credentials must not be embedded in task contracts")
        if task.get("network") not in (None, False) and task.get("network_allowed") is not True:
            raise PolicyViolation("task network access requires explicit policy allowance")
        workspace = task.get("workspace")
        if workspace:
            normalized = posixpath.normpath(str(workspace).replace("\\", "/"))
            if normalized == ".." or normalized.startswith("../") or normalized.startswith("/"):
                raise PolicyViolation("task workspace is outside the run workspace")
        change_control = self._load("change-control.yaml")
        impacts_value = task.get("change_impact", task.get("impacts", []))
        impacts = {impacts_value} if isinstance(impacts_value, str) else set(impacts_value)
        required = set(change_control.get("approval_required_for", []))
        if impacts & required and not task.get("requires_approval"):
            raise PolicyViolation("change-control impact requires an approval gate")
        return True

    def validate_result(self, result, task=None):
        autonomy = self._load("autonomy.yaml")
        allowed_paths = autonomy.get("allowed_write_paths", [])
        workspace_files = result.get("workspace_files", []) if isinstance(result, dict) else []
        if not isinstance(workspace_files, list):
            raise PolicyViolation("workspace_files must be a list")
        for path in workspace_files:
            if not isinstance(path, str):
                raise PolicyViolation(f"workspace file path must be text: {path!r}")
            normalized = posixpath.normpath(path.replace("\\", "/"))
            if normalized in ("", ".", "..") or normalized.startswith("../") or normalized.startswith("/"):
                raise PolicyViolation(f"workspace file escapes its task workspace: {path}")
            task_paths = task.get("workspace_write_paths", []) if task else []
            if not task_paths or not any(fnmatch.fnmatch(normalized, pattern) for pattern in task_paths):
                raise PolicyViolation(f"workspace file is outside task workspace_write_paths: {path}")
        for path in result.get("modified_files", []) if isinstance(result, dict) else []:
            normalized = posixpath.normpath(str(path).replace("\\", "/"))
            if normalized == ".." or normalized.startswith("../") or normalized.startswith("/") or normalized == ".":
                raise PolicyViolation(f"modified file is outside workspace: {path}")
            if task and task.get("allowed_write_paths"):
                if not any(fnmatch.fnmatch(normalized, pattern) for pattern in task["allowed_write_paths"]):
                    raise PolicyViolation(f"modified file is outside task allowed paths: {path}")
            if not any(fnmatch.fnmatch(normalized, pattern) for pattern in allowed_paths):
                raise PolicyViolation(f"modified file is outside allowed paths: {path}")
            if task and task.get("id") in {"TEST_ANALYSIS", "TEST_IMPROVEMENT", "DOCUMENTATION_ANALYSIS", "DOCUMENTATION_UPDATE"} and "src/main" in path:
                raise PolicyViolation("Scenario D prohibits src/main changes")
        return True
