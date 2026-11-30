"""Project database selection without starting or changing a real server."""

import argparse
import importlib.util
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from psycopg.conninfo import conninfo_to_dict


def load_helper():
    script = Path(__file__).resolve().parents[1] / "scripts/setup_database.py"
    spec = importlib.util.spec_from_file_location("setup_database", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def setup_run(monkeypatch, tmp_path):
    if os.name == "nt":
        pytest.skip("The local-cluster helper is intentionally macOS/Linux only")
    helper = load_helper()
    monkeypatch.setattr(helper, "__file__", str(tmp_path / "scripts/setup_database.py"))
    data = tmp_path / ".runtime/postgres/data"
    data.mkdir(parents=True)
    (data / "PG_VERSION").write_text("18\n")
    dump = tmp_path / "team.dump"
    dump.write_bytes(b"trusted-dump-placeholder")
    captured = SimpleNamespace(
        commands=[],
        connections=[],
        queries=[],
        role_exists=False,
        reader_database="agriculture_db",
    )

    def fake_run(command, **kwargs):
        captured.commands.append(command)
        return subprocess.CompletedProcess(
            command,
            0,
            "postgres (PostgreSQL) 18.7\n" if "--version" in command else "",
        )

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, query, params=None):
            query = query if isinstance(query, str) else query.as_string()
            captured.queries.append((query, params))
            if query == "SHOW data_directory":
                row = (str(data),)
            elif "FROM pg_database" in query:
                row = None
            elif "to_regclass" in query:
                row = (None,)
            elif "FROM pg_tables" in query:
                row = (0,)
            elif "FROM pg_roles" in query:
                row = (1,) if captured.role_exists else None
            elif query == "SELECT current_user, current_database()":
                row = ("agricultural_agent", captured.reader_database)
            else:
                row = (42,)
            return SimpleNamespace(fetchone=lambda: row)

    def connect(*args, **kwargs):
        captured.connections.append((args, kwargs))
        return FakeConnection()

    monkeypatch.setattr(helper.subprocess, "run", fake_run)
    monkeypatch.setattr(helper.psycopg, "connect", connect)
    with tempfile.TemporaryDirectory(prefix="cdb-setup-") as socket_dir:

        def run(database=None):
            argv = [
                "setup_database.py",
                "--pg-bin",
                str(tmp_path / "bin"),
                "--dump",
                str(dump),
                "--socket-dir",
                socket_dir,
            ]
            if database is not None:
                argv += ["--database", database]
            monkeypatch.setattr(sys, "argv", argv)
            helper.main()

        yield run, captured, tmp_path


@pytest.mark.parametrize("database", [None, "agriculture_app"])
def test_selected_database_is_used_for_restore_grants_connection_and_env(
    setup_run, database, capsys
):
    run, captured, root = setup_run
    expected = database or "agriculture_db"
    run(database)
    restore = next(c for c in captured.commands if Path(c[0]).name == "pg_restore")
    assert restore[restore.index("-d") + 1] == expected
    assert all(
        kwargs.get("dbname") in {"postgres", expected}
        for _, kwargs in captured.connections
    )
    queries = [query for query, _ in captured.queries]
    assert f'CREATE DATABASE "{expected}"' in queries
    assert f'GRANT CONNECT ON DATABASE "{expected}" TO agricultural_agent' in queries
    assert (
        "SELECT 1 FROM pg_database WHERE datname = %s",
        (expected,),
    ) in captured.queries
    env = load_helper().dotenv_values(root / ".env")
    assert conninfo_to_dict(env["CODEX_DB_DSN"])["dbname"] == expected
    assert f'"database": "{expected}"' in capsys.readouterr().out


def test_existing_reader_dsn_is_retained_and_database_mismatch_is_explicit(
    setup_run, capsys
):
    run, captured, root = setup_run
    original = 'CODEX_DB_DSN="dbname=agriculture_db user=agricultural_agent"\n'
    (root / ".env").write_text(original)
    run("agriculture_app")
    assert (root / ".env").read_text() == original
    assert not any("PASSWORD" in query for query, _ in captured.queries)
    output = capsys.readouterr().out
    assert "database 'agriculture_db'" in output
    assert "Requested database 'agriculture_app'" in output
    assert ".env still targets 'agriculture_db'" in output
    assert "no password was reset" in output


def test_existing_cluster_reader_is_never_given_a_new_password_without_dsn(
    setup_run, capsys
):
    run, captured, root = setup_run
    captured.role_exists = True
    with pytest.raises(SystemExit) as exc:
        run("agriculture_app")
    assert exc.value.code == 2
    assert not (root / ".env").exists()
    assert not any("PASSWORD" in query for query, _ in captured.queries)
    assert "refusing to reset" in capsys.readouterr().err


@pytest.mark.parametrize(
    "name",
    ["bad;DROP DATABASE postgres", "postgres", "template1", "pg_internal", "a" * 64],
)
def test_unsafe_or_system_database_names_are_rejected(name):
    with pytest.raises(argparse.ArgumentTypeError):
        load_helper().database_name(name)
