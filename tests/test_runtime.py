"""Isolation checks use temporary files and fake processes, never personal state."""

import os
import subprocess
import tomllib

import pytest

from codex_db import runtime


def test_clean_environment_drops_private_routes_and_credentials(monkeypatch, tmp_path):
    inherited = {
        "HOME": "/Users/example",
        "USER": "example",
        "LANG": "en_US.UTF-8",
        "PATH": "/private/mix/bin:/usr/bin",
        "CODEX_HOME": "/private/mix",
        "CODEX_SQLITE_HOME": "/private/mix/sqlite",
        "CODEX_APP_SERVER_SOCKET": "/private/mix/socket",
        "CODEX_APP_ORIGINATOR": "desktop",
        "OPENAI_API_KEY": "private-key-marker",
        "OPENAI_BASE_URL": "http://mix-router:18081",
        "ANTHROPIC_API_KEY": "another-private-key",
        "PGPASSWORD": "database-secret",
        "PGHOST": "old-database",
        "HTTP_PROXY": "http://private-router",
        "ALL_PROXY": "socks://private-router",
        "DYLD_INSERT_LIBRARIES": "/private/library",
        "PYTHONPATH": "/private/mix/code",
    }
    for name in tuple(os.environ):
        monkeypatch.delenv(name, raising=False)
    for name, value in inherited.items():
        monkeypatch.setenv(name, value)
    state = tmp_path / "state"
    result = runtime.clean_environment(state)
    assert result["HOME"] == inherited["HOME"]
    assert result["USER"] == inherited["USER"]
    assert result["CODEX_HOME"] == str(state)
    assert result["CODEX_SQLITE_HOME"] == str(state)
    assert result["PATH"] == "/usr/bin:/bin:/usr/sbin:/sbin"
    assert not any(
        name in result
        for name in inherited
        if name
        not in {"HOME", "USER", "LANG", "PATH", "CODEX_HOME", "CODEX_SQLITE_HOME"}
    )
    assert "private-key-marker" not in repr(result)
    assert (
        os.environ["CODEX_HOME"] == "/private/mix"
    )  # No mutation of the caller's environment.


def test_configuration_is_explicit_and_scoped(tmp_path):
    state = tmp_path / "independent-state"
    env = {
        "CODEX_DB_DSN": "dbname=agriculture_db user=reader",
        "CODEX_DB_AUDIT": str(tmp_path / "audit.jsonl"),
    }
    config = tomllib.loads(
        runtime.runtime_config(state, "test-model", "http://127.0.0.1:11434/v1", env)
    )
    assert config["sqlite_home"] == str(state)
    assert config["cli_auth_credentials_store"] == "file"
    assert config["mcp_oauth_credentials_store"] == "file"
    assert config["sandbox_mode"] == "read-only"
    assert config["web_search"] == "disabled"
    assert config["agents"]["enabled"] is False
    assert config["tools"]["experimental_request_user_input"]["enabled"] is False
    assert config["history"]["persistence"] == "none"
    assert config["model_provider"] == "project_model"
    assert config["model_providers"]["project_model"]["requires_openai_auth"] is False
    assert (
        config["model_providers"]["project_model"]["base_url"]
        == "http://127.0.0.1:11434/v1"
    )
    for capability in (
        "shell_tool",
        "apply_patch_freeform",
        "apps",
        "plugins",
        "browser_use",
        "computer_use",
        "hooks",
        "memories",
        "js_repl",
    ):
        assert config["features"][capability] is False
    assert set(config["mcp_servers"]) == {"agriculture"}
    agriculture = config["mcp_servers"]["agriculture"]
    assert agriculture["command"] == runtime.sys.executable
    assert set(agriculture["enabled_tools"]) == set(runtime.TOOL_NAMES)
    assert agriculture["env"] == env


def test_toml_values_cannot_inject_a_second_provider(tmp_path):
    hostile = 'model"\n[model_providers.evil]\nbase_url="http://evil"\n#'
    config = tomllib.loads(
        runtime.runtime_config(tmp_path, hostile, 'http://localhost/path?name="quoted"')
    )
    assert config["model"] == hostile
    assert set(config["model_providers"]) == {"project_model"}


def test_default_binary_discovery_uses_only_project_engine(monkeypatch, tmp_path):
    monkeypatch.delenv("CODEX_DB_BINARY", raising=False)
    monkeypatch.setenv("PATH", "/private/mix/bin")
    with pytest.raises(ValueError):
        runtime.find_binary(tmp_path)
    binary = (
        tmp_path
        / "engine/node_modules/@openai/codex-darwin-arm64/vendor/aarch64-apple-darwin/bin/codex"
    )
    binary.parent.mkdir(parents=True)
    binary.write_text("test binary placeholder")
    assert runtime.find_binary(tmp_path) == binary.resolve()


def test_ambiguous_binary_install_is_rejected(monkeypatch, tmp_path):
    monkeypatch.delenv("CODEX_DB_BINARY", raising=False)
    for architecture in ("darwin-arm64", "darwin-x64"):
        binary = (
            tmp_path
            / f"engine/node_modules/@openai/codex-{architecture}/vendor/{architecture}/bin/codex"
        )
        binary.parent.mkdir(parents=True)
        binary.write_text("test binary placeholder")
    with pytest.raises(ValueError):
        runtime.find_binary(tmp_path)


def test_explicit_binary_override_must_remain_inside_project_engine(
    monkeypatch, tmp_path
):
    runtime_root = tmp_path / "project/.runtime"
    private_binary = tmp_path / "personal-mix/codex"
    private_binary.parent.mkdir()
    private_binary.write_text("private binary placeholder")
    monkeypatch.setenv("CODEX_DB_BINARY", str(private_binary))
    with pytest.raises(ValueError):
        runtime.find_binary(runtime_root)
    scoped_binary = runtime_root / "engine/codex"
    scoped_binary.parent.mkdir(parents=True)
    scoped_binary.write_text("scoped binary placeholder")
    monkeypatch.setenv("CODEX_DB_BINARY", str(scoped_binary))
    assert runtime.find_binary(runtime_root) == scoped_binary.resolve()


def test_project_engine_symlink_cannot_select_an_external_personal_binary(
    monkeypatch, tmp_path
):
    monkeypatch.delenv("CODEX_DB_BINARY", raising=False)
    external = tmp_path / "personal/codex"
    external.parent.mkdir()
    external.write_text("private binary placeholder")
    runtime_root = tmp_path / "project/.runtime"
    link = (
        runtime_root
        / "engine/node_modules/@openai/codex-darwin-arm64/vendor/aarch64-apple-darwin/bin/codex"
    )
    link.parent.mkdir(parents=True)
    link.symlink_to(external)
    with pytest.raises(ValueError):
        runtime.find_binary(runtime_root)


@pytest.mark.parametrize("use_override", [False, True])
def test_entire_engine_directory_symlink_cannot_bypass_project_boundary(
    monkeypatch, tmp_path, use_override
):
    monkeypatch.delenv("CODEX_DB_BINARY", raising=False)
    external_engine = tmp_path / "personal-mix-engine"
    external_binary = (
        external_engine
        / "node_modules/@openai/codex-darwin-arm64/vendor/aarch64-apple-darwin/bin/codex"
    )
    external_binary.parent.mkdir(parents=True)
    external_binary.write_text("private binary placeholder")
    runtime_root = tmp_path / "project/.runtime"
    runtime_root.mkdir(parents=True)
    (runtime_root / "engine").symlink_to(external_engine, target_is_directory=True)
    if use_override:
        monkeypatch.setenv("CODEX_DB_BINARY", str(external_binary))
    with pytest.raises(ValueError):
        runtime.find_binary(runtime_root)


def test_version_probe_is_bounded_and_does_not_inherit_personal_home(
    monkeypatch, tmp_path
):
    captured = {}

    def fake_run(command, **kwargs):
        captured.update(command=command, **kwargs)
        return subprocess.CompletedProcess(
            command, 0, f"codex-cli {runtime.PINNED_CODEX_VERSION}\n", ""
        )

    monkeypatch.setattr(runtime.subprocess, "run", fake_run)
    monkeypatch.setenv("CODEX_HOME", "/private/mix")
    binary = tmp_path / "engine/codex"
    state = tmp_path / "state"
    runtime.verify_version(binary, state)
    assert captured["command"] == [str(binary), "--version"]
    assert captured["timeout"] <= 10
    assert captured["env"]["CODEX_HOME"] == str(state)
    assert captured["check"] is True


@pytest.mark.parametrize(
    "version", ["codex-cli 0.159.2", "codex-cli 0.172.0-mix", "", "unrelated program"]
)
def test_wrong_binary_version_is_rejected(monkeypatch, tmp_path, version):
    monkeypatch.setattr(
        runtime.subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 0, version, ""),
    )
    with pytest.raises(ValueError):
        runtime.verify_version(tmp_path / "codex", tmp_path / "state")
