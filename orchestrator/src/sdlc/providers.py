import subprocess
import json
import os
import urllib.request
import urllib.error
import re
import sys
from pathlib import Path
from pathlib import PurePosixPath
from .sandbox import run_provider


class Provider:
    def execute(self, task, workspace):
        raise NotImplementedError


class MockProvider(Provider):
    def execute(self, task, workspace):
        return {"status": "completed", "summary": f"mock execution of {task['id']}",
                "provider": "mock", "artifacts": task.get("mock_artifacts", [])}


class LocalEngineeringProvider(Provider):
    provider_name = "local-engineering"

    @staticmethod
    def _safe_relative_path(value):
        if not isinstance(value, str) or "\\" in value:
            raise ValueError(f"workspace path must be a relative POSIX path: {value!r}")
        path = PurePosixPath(value)
        if path.is_absolute() or not path.parts or any(part in ("", ".", "..") for part in path.parts):
            raise ValueError(f"workspace path escapes its root: {value!r}")
        return path

    @staticmethod
    def _write_file(root, relative, content):
        path = LocalEngineeringProvider._safe_relative_path(relative)
        target = root.joinpath(*path.parts)
        resolved_root = root.resolve()
        if not target.resolve().is_relative_to(resolved_root):
            raise ValueError(f"workspace path escapes its root: {relative!r}")
        parent = target.parent
        while parent != root:
            if parent.is_symlink():
                raise ValueError(f"workspace path traverses a symlink: {relative!r}")
            parent = parent.parent
        if not isinstance(content, str):
            raise ValueError(f"workspace file content must be text: {relative!r}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return path.as_posix()

    def execute(self, task, workspace):
        root = Path(workspace).resolve()
        if not root.is_dir():
            raise RuntimeError("local engineering workspace does not exist")
        all_files = {}
        for binding in task.get("_input_bindings", []):
            source_files = binding.get("files", {})
            if not isinstance(source_files, dict):
                raise ValueError("upstream artifact files must be a mapping")
            for name, content in source_files.items():
                relative = self._safe_relative_path(name).as_posix()
                if relative in all_files and all_files[relative] != content:
                    raise ValueError(f"conflicting upstream artifact file: {relative}")
                all_files[relative] = content

        for relative, content in all_files.items():
            self._write_file(root, relative, content)

        new_files = []
        declared_files = task.get("local_files", {})
        if not isinstance(declared_files, dict):
            raise ValueError("local_files must be a path-to-text mapping")
        for relative, content in declared_files.items():
            safe_name = self._write_file(root, relative, content)
            all_files[safe_name] = content
            new_files.append(safe_name)

        selected_decision = None
        decision_contract = task.get("decision_contract")
        if decision_contract:
            if not isinstance(decision_contract, dict):
                raise ValueError("decision_contract must be an object")
            source_task = decision_contract.get("source_task")
            key = decision_contract.get("key")
            choices = decision_contract.get("choices")
            output_path = decision_contract.get("output_path")
            if (not isinstance(source_task, str) or not isinstance(key, str)
                    or not isinstance(choices, list) or not choices
                    or any(not isinstance(choice, str) for choice in choices)
                    or not isinstance(output_path, str)):
                raise ValueError("decision_contract is incomplete")
            approvals = [decision for decision in task.get("_approval_decisions", [])
                         if decision.get("task_id") == source_task]
            if len(approvals) != 1:
                raise ValueError(f"required upstream approval decision is missing: {source_task}")
            rationale = approvals[0].get("rationale", "")
            prefix = f"{key}="
            if not isinstance(rationale, str) or not rationale.startswith(prefix):
                raise ValueError(f"approval rationale must select {key}=<choice>")
            value = rationale[len(prefix):]
            if value not in choices:
                raise ValueError(f"approval choice is not allowed for {key}")
            selected_decision = {
                "key": key,
                "value": value,
                "rationale": rationale,
                "source_task": source_task,
                "artifact_bindings": approvals[0].get("artifact_bindings", []),
            }
            decision_text = json.dumps(selected_decision, indent=2, sort_keys=True) + "\n"
            safe_name = self._write_file(root, output_path, decision_text)
            all_files[safe_name] = decision_text
            new_files.append(safe_name)

        test_config = task.get("test_discovery")
        command_results = []
        if test_config:
            if not isinstance(test_config, dict):
                raise ValueError("test_discovery must be an object")
            test_dir = self._safe_relative_path(test_config.get("start_dir", "."))
            pattern = test_config.get("pattern", "test_*.py")
            if not isinstance(pattern, str) or not re.fullmatch(r"[A-Za-z0-9_*?.-]+", pattern):
                raise ValueError("test discovery pattern contains unsupported characters")
            if not root.joinpath(*test_dir.parts).is_dir():
                raise ValueError(f"test discovery directory does not exist: {test_dir}")
            interpreter = str(Path(sys.executable).resolve())
            command = [interpreter, "-m", "unittest", "discover",
                       "-s", test_dir.as_posix(), "-p", pattern, "-v"]
            env = {"PATH": os.pathsep.join((str(Path(interpreter).parent), os.defpath)),
                   "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"}
            completed = subprocess.run(
                command, cwd=root, env=env, text=True, capture_output=True,
                timeout=min(max(int(task.get("test_timeout_seconds", 60)), 1), 120),
                check=False,
            )
            command_result = {
                "command": ["python", "-m", "unittest", "discover", "-s",
                            test_dir.as_posix(), "-p", pattern, "-v"],
                "returncode": completed.returncode,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            }
            command_results.append(command_result)
            report_name = task.get("validation_report", "local-validation.json")
            report = json.dumps(command_result, indent=2, sort_keys=True) + "\n"
            safe_report = self._write_file(root, report_name, report)
            all_files[safe_report] = report
            new_files.append(safe_report)
            if completed.returncode != 0:
                details = (completed.stdout + completed.stderr)[-2000:]
                raise RuntimeError(f"local engineering tests failed ({completed.returncode}): {details}")

        required_files = task.get("required_files", [])
        if not isinstance(required_files, list):
            raise ValueError("required_files must be a list")
        missing = [name for name in required_files
                   if self._safe_relative_path(name).as_posix() not in all_files]
        if missing:
            raise ValueError(f"required workspace artifacts are missing: {sorted(missing)}")

        required_validations = task.get("required_validations", [])
        if not isinstance(required_validations, list):
            raise ValueError("required_validations must be a list")
        validations = []
        for name in required_validations:
            safe_name = self._safe_relative_path(name).as_posix()
            try:
                validation = json.loads(all_files[safe_name])
            except (KeyError, json.JSONDecodeError, TypeError) as ex:
                raise ValueError(f"validation evidence is missing or malformed: {safe_name}") from ex
            if validation.get("returncode") != 0:
                raise ValueError(f"validation did not pass: {safe_name}")
            validations.append({"path": safe_name, "returncode": 0})

        readiness_report = task.get("readiness_report")
        if readiness_report:
            report = json.dumps({
                "status": "ready",
                "required_files": sorted(required_files),
                "validations": validations,
            }, indent=2, sort_keys=True) + "\n"
            safe_report = self._write_file(root, readiness_report, report)
            all_files[safe_report] = report
            new_files.append(safe_report)

        actual_files = {}
        for path in sorted(root.rglob("*")):
            if path.is_symlink():
                raise ValueError(f"unexpected symlink in local engineering workspace: {path}")
            if path.is_file():
                relative = path.relative_to(root).as_posix()
                if relative not in all_files:
                    raise ValueError(f"unexpected file in local engineering workspace: {relative}")
                actual_files[relative] = path.read_text(encoding="utf-8")

        if set(actual_files) != set(all_files):
            raise ValueError("local engineering workspace is missing a declared artifact file")
        summary = (f"wrote {len(new_files)} files; "
                   f"passed {len(command_results)} local test commands")
        return {
            "status": "completed",
            "summary": summary,
            "provider": self.provider_name,
            "execution_type": "deterministic-local-engineering",
            "artifacts": sorted(actual_files),
            "files": actual_files,
            "workspace_files": sorted(set(new_files)),
            "modified_files": [],
            "commands": command_results,
            "decision": selected_decision,
        }


class ClaudeProvider(Provider):
    def execute(self, task, workspace, timeout=120):
        prompt = task.get("prompt", task["id"])
        try:
            proc = run_provider(["claude", "-p", prompt], workspace, timeout=timeout,
                                os_sandbox=task.get("os_sandbox", "required"),
                                network_allowed=task.get("network_allowed", True),
                                allow_credentials=True)
        except FileNotFoundError as ex:
            raise RuntimeError("Claude CLI is not installed") from ex
        except subprocess.TimeoutExpired as ex:
            raise RuntimeError("Claude execution timed out") from ex
        if proc.returncode != 0:
            raise RuntimeError(f"Claude failed ({proc.returncode}): {proc.stderr[:500]}")
        response_path = Path(workspace) / f"{task['id'].replace('/', '_')}.provider.txt"
        response_path.write_text(proc.stdout, encoding="utf-8")
        relative = response_path.relative_to(Path(workspace).resolve()).as_posix()
        return {"status": "completed", "summary": proc.stdout, "provider": "claude",
                "execution_type": "external-adapter",
                "model": task.get("model", "claude-cli"),
                "artifacts": [relative], "workspace_files": [relative],
                "modified_files": []}


class _HttpProvider(Provider):
    def _post(self, url, headers, payload, timeout):
        request = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"),
                                         headers={**headers, "Content-Type": "application/json"},
                                         method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as ex:
            detail = ex.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"{self.name} API failed ({ex.code}): {detail}") from ex
        except urllib.error.URLError as ex:
            raise RuntimeError(f"{self.name} API unavailable: {ex.reason}") from ex

    def _save_response(self, workspace, task, text):
        safe_id = "".join(c if c.isalnum() or c in "-_" else "_" for c in task["id"])
        path = Path(workspace) / f"{safe_id}.provider.txt"
        path.write_text(text, encoding="utf-8")
        return path.name


class AnthropicProvider(_HttpProvider):
    name = "anthropic"

    def __init__(self, timeout=120):
        self.timeout = timeout

    def execute(self, task, workspace):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set")
        url = os.getenv("ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1/messages")
        model = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-20250514")
        prompt = task.get("prompt", task["id"])
        response = self._post(url,
                              {"x-api-key": api_key, "anthropic-version": "2023-06-01"},
                              {"model": model, "max_tokens": task.get("max_tokens", 4096),
                               "messages": [{"role": "user", "content": prompt}]},
                              self.timeout)
        text = "".join(block.get("text", "") for block in response.get("content", [])
                       if block.get("type") == "text")
        if not text:
            raise RuntimeError("Anthropic response contained no text")
        path = self._save_response(workspace, task, text)
        return {"status": "completed", "summary": text, "provider": "anthropic",
                "execution_type": "external-adapter", "model": model,
                "artifacts": [path], "workspace_files": [path],
                "modified_files": []}


class OpenAIProvider(_HttpProvider):
    name = "openai"

    def __init__(self, timeout=120):
        self.timeout = timeout

    def execute(self, task, workspace):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY is not set")
        url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1/chat/completions")
        model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        prompt = task.get("prompt", task["id"])
        response = self._post(url, {"Authorization": f"Bearer {api_key}"},
                              {"model": model,
                               "messages": [{"role": "user", "content": prompt}],
                               "max_tokens": task.get("max_tokens", 4096)},
                              self.timeout)
        try:
            text = response["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as ex:
            raise RuntimeError("OpenAI response contained no text") from ex
        path = self._save_response(workspace, task, text)
        return {"status": "completed", "summary": text, "provider": "openai",
                "execution_type": "external-adapter", "model": model,
                "artifacts": [path], "workspace_files": [path],
                "modified_files": []}
