import os
import shutil
import subprocess
from pathlib import Path


SENSITIVE_ENV_MARKERS = ("KEY", "TOKEN", "PASSWORD", "SECRET", "CREDENTIAL")


def workspace_path(workspace):
    path = Path(workspace).resolve()
    if not path.exists() or not path.is_dir():
        raise RuntimeError("provider workspace does not exist or is not a directory")
    return path


def provider_environment(base=None, allow_credentials=False):
    source = os.environ if base is None else base
    keep = {"PATH", "HOME", "USER", "LOGNAME", "TMPDIR", "LANG", "LC_ALL", "SYSTEMROOT"}
    if allow_credentials:
        keep.update({"ANTHROPIC_API_KEY", "OPENAI_API_KEY"})
    return {key: value for key, value in source.items() if key in keep}


def os_sandbox_argv(argv, workspace, mode="auto", network_allowed=True):
    """Return an argv wrapped by an available OS sandbox.

    This is defense-in-depth, not a claim of perfect provider isolation.  In
    "required" mode, absence of a supported OS sandbox is a provider failure.
    """
    workspace = str(workspace_path(workspace))
    if mode == "off":
        return list(argv)
    mac_sandbox = shutil.which("sandbox-exec")
    bwrap = shutil.which("bwrap")
    if mac_sandbox:
        def quote(value):
            return str(value).replace("\\", "\\\\").replace("\"", "\\\"")
        profile = [
            "(version 1)",
            "(deny default)",
            "(allow process*)",
            "(allow file-read*)",
            f'(allow file-write* (subpath "{quote(workspace)}"))',
            '(allow file-write* (subpath "/dev"))',
        ]
        if network_allowed:
            profile.append("(allow network*)")
        return [mac_sandbox, "-p", "\n".join(profile), *argv]
    if bwrap:
        wrapped = [bwrap, "--die-with-parent", "--ro-bind", "/", "/", "--bind", workspace, workspace,
                   "--dev", "/dev", "--proc", "/proc", "--chdir", workspace]
        if not network_allowed:
            wrapped.append("--unshare-net")
        return [*wrapped, *argv]
    if mode == "required":
        raise RuntimeError("required OS sandbox is unavailable (sandbox-exec/bwrap not found)")
    return list(argv)


def run_provider(argv, workspace, timeout=120, os_sandbox="auto", network_allowed=True,
                 allow_credentials=False):
    workspace = workspace_path(workspace)
    sandboxed = os_sandbox_argv(argv, workspace, os_sandbox, network_allowed)
    return subprocess.run(sandboxed, cwd=workspace, text=True, capture_output=True,
                          timeout=timeout, env=provider_environment(allow_credentials=allow_credentials),
                          check=False)
