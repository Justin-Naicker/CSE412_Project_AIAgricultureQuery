"""Run the official, unmodified CLI with project-owned state and a clean environment."""

from __future__ import annotations

import json
import ntpath
import os
import signal
import subprocess
import sys
from pathlib import Path

PINNED_CODEX_VERSION = "0.172.0"
TOOL_NAMES = ["get_database_schema", "search_metadata", "execute_sql", "verify_result"]


def is_windows() -> bool:
    return sys.platform == "win32"


def windows_system_root() -> str:
    root = os.environ.get("SYSTEMROOT") or os.environ.get("SystemRoot")
    if not root or not ntpath.isabs(root):
        raise ValueError(
            "Windows requires an absolute SYSTEMROOT environment variable."
        )
    return root


def clean_environment(state_home: Path) -> dict[str, str]:
    # No inherited OPENAI*, CODEX*, app sockets, gateways, provider keys, or PG auth.
    result = {
        k: os.environ[k]
        for k in (
            "HOME",
            "USER",
            "TMPDIR",
            "LANG",
            "LC_ALL",
            "SYSTEMROOT",
            "USERPROFILE",
            "USERNAME",
            "TEMP",
            "TMP",
        )
        if k in os.environ
    }
    result.update(
        {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
            "CODEX_HOME": str(state_home),
            "CODEX_SQLITE_HOME": str(state_home),
            "RUST_LOG": "error",
        }
    )
    if is_windows():
        system_root = windows_system_root()
        result["SYSTEMROOT"] = system_root
        result["WINDIR"] = system_root
        # Do not inherit a user's PATH (which can select a personal Codex/router).
        # Python and Codex are launched by absolute paths; system utilities live here.
        result["PATH"] = ";".join((ntpath.join(system_root, "System32"), system_root))
    return result


def find_binary(runtime_root: Path) -> Path:
    override = os.environ.get("CODEX_DB_BINARY")
    if override:
        binary = Path(override).expanduser().resolve()
    else:
        executable = "codex.exe" if is_windows() else "codex"
        candidates = list(
            (runtime_root / "engine/node_modules/@openai").glob(
                f"codex-*/vendor/*/bin/{executable}"
            )
        )
        if len(candidates) != 1:
            raise ValueError(
                "Install the pinned official CLI with: python scripts/setup_engine.py"
            )
        binary = candidates[0].resolve()
    if not binary.is_file():
        raise ValueError(
            "The project Codex binary does not exist. Run scripts/setup_engine.py."
        )
    if not binary.is_relative_to(runtime_root.resolve() / "engine"):
        raise ValueError(
            "Codex must be installed inside this project's engine directory."
        )
    return binary


def process_launch_options() -> dict:
    if is_windows():
        # A separate console process group keeps request termination scoped.
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
    return {"start_new_session": True}


def terminate_process_tree(
    process: subprocess.Popen, state_home: Path, *, force: bool = False
) -> None:
    """Stop only this request's process tree, with a bounded utility invocation."""
    if is_windows():
        # terminate()/kill() alone leave the MCP Python grandchild running on Windows.
        # No shell, image-name wildcard, global Codex shutdown, or inherited PATH.
        command = [
            ntpath.join(windows_system_root(), "System32", "taskkill.exe"),
            "/PID",
            str(process.pid),
            "/T",
            "/F",
        ]
        try:
            result = subprocess.run(
                command,
                env=clean_environment(state_home),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=10,
                check=False,
            )
            if result.returncode == 0:
                return
        except (OSError, subprocess.TimeoutExpired):
            pass
        # A process may already have exited. Reap the direct child even if taskkill
        # is unavailable; this fallback alone does not prove descendant cleanup.
        process.kill()
        return
    try:
        os.killpg(process.pid, signal.SIGKILL if force else signal.SIGTERM)
    except ProcessLookupError:
        pass


def cleanup_timed_out_process(process: subprocess.Popen, state_home: Path) -> None:
    terminate_process_tree(process, state_home)
    try:
        process.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        terminate_process_tree(process, state_home, force=True)
        # Never follow a failed tree cleanup with an unbounded pipe read.
        process.communicate(timeout=5)


def toml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def runtime_config(
    state_home: Path,
    model: str,
    base_url: str,
    mcp_env: dict[str, str] | None = None,
    project_api_key: bool = False,
) -> str:
    lines = [
        f"model = {toml_string(model)}",
        'model_provider = "project_model"',
        'approval_policy = "never"',
        'sandbox_mode = "read-only"',
        'web_search = "disabled"',
        'cli_auth_credentials_store = "file"',
        'mcp_oauth_credentials_store = "file"',
        "check_for_update_on_startup = false",
        "project_doc_max_bytes = 0",
        "project_root_markers = []",
        "hide_agent_reasoning = true",
        "tool_output_token_limit = 6000",
        f"sqlite_home = {toml_string(str(state_home))}",
        "[history]",
        'persistence = "none"',
        "[analytics]",
        "enabled = false",
        "[feedback]",
        "enabled = false",
        "[agents]",
        "enabled = false",
        "[tools.experimental_request_user_input]",
        "enabled = false",
        "[features]",
    ]
    for name in (
        "shell_tool",
        "apply_patch_freeform",
        "apps",
        "plugins",
        "browser_use",
        "computer_use",
        "image_generation",
        "view_image",
        "multi_agent_v2",
        "memories",
        "js_repl",
        "code_mode",
        "code_mode_host",
        "hooks",
        "skill_search",
        "tool_search",
        "shell_snapshot",
        "goals",
        "sleep_tool",
    ):
        lines.append(f"{name} = false")
    lines += [
        "[model_providers.project_model]",
        'name = "Project model endpoint"',
        f"base_url = {toml_string(base_url)}",
        'wire_api = "responses"',
        "requires_openai_auth = false",
        "request_max_retries = 0",
        "stream_max_retries = 0",
        "stream_idle_timeout_ms = 180000",
    ]
    if project_api_key:
        lines.append('env_key = "CODEX_DB_MODEL_API_KEY"')
    if mcp_env is not None:
        lines += [
            "[mcp_servers.agriculture]",
            f"command = {toml_string(sys.executable)}",
            'args = ["-m", "codex_db.mcp_server"]',
            "required = true",
            'default_tools_approval_mode = "approve"',
            "startup_timeout_sec = 30",
            "tool_timeout_sec = 30",
            "enabled_tools = " + json.dumps(TOOL_NAMES),
            "[mcp_servers.agriculture.env]",
        ]
        lines.extend(f"{k} = {toml_string(v)}" for k, v in mcp_env.items())
    return "\n".join(lines) + "\n"


def verify_version(binary: Path, state_home: Path) -> None:
    completed = subprocess.run(
        [str(binary), "--version"],
        env=clean_environment(state_home),
        capture_output=True,
        text=True,
        timeout=10,
        check=True,
    )
    if completed.stdout.strip() != f"codex-cli {PINNED_CODEX_VERSION}":
        raise ValueError(
            f"Expected official Codex CLI {PINNED_CODEX_VERSION}; re-run setup_engine.py."
        )
