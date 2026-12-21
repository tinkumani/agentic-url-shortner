import subprocess
import json
import os
import urllib.request
import urllib.error
from pathlib import Path
from .sandbox import run_provider


class Provider:
    def execute(self, task, workspace):
        raise NotImplementedError


class MockProvider(Provider):
    def execute(self, task, workspace):
        return {"status": "completed", "summary": f"mock execution of {task['id']}",
                "provider": "mock", "artifacts": task.get("mock_artifacts", [])}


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
        return {"status": "completed", "summary": proc.stdout, "provider": "claude",
                "artifacts": task.get("mock_artifacts", [])}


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
        return str(path)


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
                "artifacts": [path]}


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
                "artifacts": [path]}
