"""Run the official, unmodified CLI with project-owned state and a clean environment."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PINNED_CODEX_VERSION = "0.172.0"
TOOL_NAMES = ["get_database_schema", "search_metadata", "execute_sql", "verify_result"]


def clean_environment(state_home: Path) -> dict[str, str]:
    # No inherited OPENAI*, CODEX*, app sockets, gateways, provider keys, or PG auth.
    result = {
        k: os.environ[k]
        for k in ("HOME", "USER", "TMPDIR", "LANG", "LC_ALL", "SYSTEMROOT")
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
    return result


def find_binary(runtime_root: Path) -> Path:
    override = os.environ.get("CODEX_DB_BINARY")
    if override:
        binary = Path(override).expanduser().resolve()
    else:
        candidates = list(
            (runtime_root / "engine/node_modules/@openai").glob(
                "codex-*/vendor/*/bin/codex"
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
