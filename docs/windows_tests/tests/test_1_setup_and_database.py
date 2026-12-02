"""1. Installation on Windows, the database, and database security. No model calls."""

import hashlib
import json
import shutil

import psycopg
import pytest
from conftest import ROOT, dsn_with, settings


def query(dsn, sql):
    with psycopg.connect(dsn, connect_timeout=5) as conn:
        return conn.execute(sql).fetchall()


# --- Installation -----------------------------------------------------------

def test_codex_engine_installed():
    """setup_engine.py installed the pinned Codex 0.172.0 inside the project."""
    from codex_db.runtime import find_binary, verify_version

    binary = find_binary(ROOT / ".runtime")
    state = ROOT / ".runtime" / "wt-check"
    state.mkdir(exist_ok=True)
    try:
        verify_version(binary, state)  # raises if not codex-cli 0.172.0
    finally:
        shutil.rmtree(state, ignore_errors=True)


def test_env_uses_read_only_login():
    dsn = settings()["CODEX_DB_DSN"]
    assert "user=agricultural_agent" in dsn and "user=postgres" not in dsn


@pytest.mark.parametrize("csv, manifest, field", [
    ("area_geography.csv", "area_geography_source.json", "registry_sha256"),
    ("satellite_snapshot.csv", "satellite_source.json", "snapshot_sha256"),
])
def test_data_files_not_corrupted_by_windows_line_endings(csv, manifest, field):
    """Git on Windows can convert these to CRLF, which breaks the import checksum."""
    data = (ROOT / "database" / csv).read_bytes()
    expected = json.loads((ROOT / "database" / manifest).read_text())[field]
    assert hashlib.sha256(data).hexdigest() == expected


# --- Database -----------------------------------------------------------------

def test_login_works(reader_dsn):
    assert query(reader_dsn, "SELECT current_user")[0][0] == "agricultural_agent"


def test_wrong_password_rejected(reader_dsn):
    with pytest.raises(psycopg.OperationalError):
        query(dsn_with(reader_dsn, password="wrong"), "SELECT 1")


def test_six_country_data_loaded(reader_dsn):
    assert query(reader_dsn, "SELECT count(*) FROM country_agricultural")[0][0] == 150781


def test_reference_value(reader_dsn):
    """Brazil maize 2020 is the value the docs use to confirm a correct restore."""
    rows = query(reader_dsn, "SELECT value, unit FROM country_agricultural WHERE country='Brazil' "
                             "AND product='Maize (corn)' AND measurement='Production' AND year=2020")
    assert rows == [(103990935, "t")]


# --- Security: the AI can only read, never change data ------------------------

@pytest.mark.parametrize("sql", ["DELETE FROM country", "CREATE TABLE x(id int)"])
def test_database_login_cannot_write(reader_dsn, sql):
    with pytest.raises((psycopg.errors.ReadOnlySqlTransaction, psycopg.errors.InsufficientPrivilege)):
        query(reader_dsn, sql)


def test_database_login_cannot_read_raw_table(reader_dsn):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        query(reader_dsn, "SELECT count(*) FROM faostat_s")


def test_slow_queries_are_stopped_after_10s(reader_dsn):
    with pytest.raises(psycopg.errors.QueryCanceled):
        query(reader_dsn, "SELECT pg_sleep(15)")


@pytest.mark.parametrize("sql", [
    "DROP TABLE country",
    "SELECT 1; DELETE FROM country",
    "SELECT * FROM faostat_s",
    "SELECT pg_read_file('C:/Windows/win.ini')",
])
def test_app_blocks_unsafe_sql(reader_dsn, sql):
    """The app's own SQL checker rejects these before they reach the database."""
    from codex_db.database import DatabaseTools

    assert DatabaseTools(reader_dsn).execute_sql(sql).get("error")
