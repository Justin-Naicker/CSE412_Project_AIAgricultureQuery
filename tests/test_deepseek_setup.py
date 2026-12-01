"""Project-only credential configuration, without real keys or API calls."""

import importlib.util
import stat
from pathlib import Path

import pytest
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "configure_deepseek", ROOT / "scripts/configure_deepseek.py"
)
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)


def test_configuration_preserves_database_and_never_prints_key(tmp_path, capsys):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# Existing private database\nCODEX_DB_DSN='dbname=fixture user=reader'\nCODEX_DB_VIEW=normalized_agricultural\nCODEX_DB_MODEL=old-local-model\n",
        encoding="utf-8",
    )
    setup.configure(tmp_path, "fixture-project-key")
    values = dotenv_values(env_file)
    assert values["CODEX_DB_DSN"] == "dbname=fixture user=reader"
    assert values["CODEX_DB_VIEW"] == "normalized_agricultural"
    assert values["CODEX_DB_MODEL"] == "deepseek-flash"
    assert values["CODEX_DB_MODEL_URL"] == "https://api.deepseek.com"
    assert values["CODEX_DB_MODEL_API_KEY"] == "fixture-project-key"
    assert "# Existing private database" in env_file.read_text()
    assert not capsys.readouterr().out
    import os

    if os.name == "posix":
        assert stat.S_IMODE(env_file.stat().st_mode) == 0o600


def test_invalid_key_does_not_create_or_alter_configuration(tmp_path):
    with pytest.raises(ValueError):
        setup.configure(tmp_path, "fake\ninjected=value")
    assert not (tmp_path / ".env").exists()


def test_configuration_refuses_symlink_to_another_checkout(tmp_path):
    target = tmp_path / "other.env"
    target.write_text("KEEP=original\n")
    try:
        (tmp_path / ".env").symlink_to(target)
    except OSError:
        pytest.skip("This Windows account cannot create symlinks")
    with pytest.raises(ValueError):
        setup.configure(tmp_path, "fixture-project-key")
    assert target.read_text() == "KEEP=original\n"
