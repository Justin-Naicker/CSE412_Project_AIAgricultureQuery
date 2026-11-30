"""Exercise Windows branches without claiming a Windows end-to-end run."""

import importlib.util
import os
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from codex_db import runtime


def load_installer():
    script = Path(__file__).resolve().parents[1] / "scripts/setup_engine.py"
    spec = importlib.util.spec_from_file_location("setup_engine", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_windows_environment_has_system_utilities_but_no_personal_routes(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(runtime, "is_windows", lambda: True)
    monkeypatch.setenv("SYSTEMROOT", r"C:\Windows")
    monkeypatch.setenv("USERPROFILE", r"C:\Users\Example")
    monkeypatch.setenv("TEMP", r"C:\Users\Example\AppData\Local\Temp")
    monkeypatch.setenv("PATH", r"C:\PersonalMix;C:\Windows\System32")
    monkeypatch.setenv("CODEX_HOME", r"C:\PersonalMix")
    monkeypatch.setenv("OPENAI_API_KEY", "personal-key-marker")
    monkeypatch.setenv("PGPASSWORD", "old-database-password")
    result = runtime.clean_environment(tmp_path / "state")
    assert result["PATH"] == r"C:\Windows\System32;C:\Windows"
    assert result["SYSTEMROOT"] == result["WINDIR"] == r"C:\Windows"
    assert result["USERPROFILE"] == r"C:\Users\Example"
    assert result["TEMP"].endswith("Temp")
    assert result["CODEX_HOME"] == str(tmp_path / "state")
    assert "OPENAI_API_KEY" not in result and "PGPASSWORD" not in result
    assert "PersonalMix" not in repr(result)
    assert os.environ["CODEX_HOME"] == r"C:\PersonalMix"


def test_windows_binary_discovers_exe_not_unix_or_path_binary(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime, "is_windows", lambda: True)
    monkeypatch.delenv("CODEX_DB_BINARY", raising=False)
    directory = (
        tmp_path
        / "engine/node_modules/@openai/codex-win32-x64/vendor/x86_64-pc-windows-msvc/bin"
    )
    directory.mkdir(parents=True)
    (directory / "codex").write_text("wrong platform")
    with pytest.raises(ValueError):
        runtime.find_binary(tmp_path)
    binary = directory / "codex.exe"
    binary.write_text("official-layout placeholder")
    assert runtime.find_binary(tmp_path) == binary.resolve()


def test_windows_installer_bypasses_cmd_shell_for_paths_with_metacharacters(
    monkeypatch, tmp_path
):
    installer = load_installer()
    monkeypatch.setattr(installer, "is_windows", lambda: True)
    node_root = tmp_path / "Node & tools"
    node_root.mkdir()
    npm = node_root / "npm.cmd"
    node = node_root / "node.exe"
    cli = node_root / "node_modules/npm/bin/npm-cli.js"
    cli.parent.mkdir(parents=True)
    for path in (npm, node, cli):
        path.write_text("placeholder")
    monkeypatch.setattr(installer.shutil, "which", lambda name: str(npm))
    assert installer.npm_command() == [str(node), str(cli)]


def test_nonstandard_windows_npm_install_reports_actionable_error(
    monkeypatch, tmp_path
):
    installer = load_installer()
    monkeypatch.setattr(installer, "is_windows", lambda: True)
    npm = tmp_path / "npm.cmd"
    node = tmp_path / "node.exe"
    npm.write_text("placeholder")
    node.write_text("placeholder")
    monkeypatch.setattr(installer.shutil, "which", lambda name: str(npm))
    with pytest.raises(SystemExit, match="npm-cli.js"):
        installer.npm_command()


def test_windows_launch_uses_creation_flag_instead_of_posix_session(monkeypatch):
    monkeypatch.setattr(runtime, "is_windows", lambda: True)
    monkeypatch.setattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200, raising=False)
    assert runtime.process_launch_options() == {"creationflags": 0x200}


def test_windows_timeout_targets_only_request_pid_and_descendants(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(runtime, "is_windows", lambda: True)
    monkeypatch.setenv("SYSTEMROOT", r"C:\Windows")
    captured = {}

    def fake_run(command, **kwargs):
        captured.update(command=command, **kwargs)
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(runtime.subprocess, "run", fake_run)
    child = SimpleNamespace(pid=1234)
    runtime.terminate_process_tree(child, tmp_path / "state")
    assert captured["command"] == [
        r"C:\Windows\System32\taskkill.exe",
        "/PID",
        "1234",
        "/T",
        "/F",
    ]
    assert captured["timeout"] == 10
    assert not captured.get("shell")
    assert captured["env"]["CODEX_HOME"] == str(tmp_path / "state")


def test_windows_taskkill_failure_still_kills_direct_child(monkeypatch, tmp_path):
    monkeypatch.setattr(runtime, "is_windows", lambda: True)
    monkeypatch.setenv("SYSTEMROOT", r"C:\Windows")
    killed = []
    monkeypatch.setattr(
        runtime.subprocess,
        "run",
        lambda command, **kwargs: subprocess.CompletedProcess(command, 128),
    )
    child = SimpleNamespace(pid=1234, kill=lambda: killed.append(1234))
    runtime.terminate_process_tree(child, tmp_path)
    assert killed == [1234]


def test_timeout_cleanup_escalates_and_never_uses_unbounded_communicate(
    monkeypatch, tmp_path
):
    calls = []
    monkeypatch.setattr(
        runtime,
        "terminate_process_tree",
        lambda *args, **kwargs: calls.append(kwargs.get("force", False)),
    )

    def still_blocked(*, timeout):
        assert timeout == 5
        raise subprocess.TimeoutExpired("request", timeout)

    child = SimpleNamespace(communicate=still_blocked)
    with pytest.raises(subprocess.TimeoutExpired):
        runtime.cleanup_timed_out_process(child, tmp_path)
    assert calls == [False, True]
