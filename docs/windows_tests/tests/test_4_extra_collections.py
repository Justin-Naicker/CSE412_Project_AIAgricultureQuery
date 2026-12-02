"""4. Optional extra collections in the agriculture_app database (see REPORT.md).

Skipped unless agriculture_app exists (run the script with -FullSetup).
"""

import psycopg
import pytest
from conftest import dsn_with

from codex_db.agent import DatabaseAgent


@pytest.fixture(scope="module")
def app_dsn(reader_dsn):
    dsn = dsn_with(reader_dsn, dbname="agriculture_app")
    try:
        psycopg.connect(dsn, connect_timeout=5).close()
    except psycopg.OperationalError:
        pytest.skip("agriculture_app not set up")
    return dsn


def count(dsn, view):
    with psycopg.connect(dsn) as conn:
        return conn.execute(f"SELECT count(*) FROM public.{view}").fetchone()[0]


def test_satellite_data_imported(app_dsn):
    assert count(app_dsn, "satellite_agricultural") == 8


def test_global_data_imported(app_dsn):
    """KNOWN ISSUE: normalize_faostat.py times out after 180 s on this PC."""
    assert count(app_dsn, "normalized_agricultural") == 2952061


@pytest.mark.llm
def test_satellite_question(app_dsn):
    agent = DatabaseAgent.from_env(view="satellite_agricultural")
    agent.dsn = app_dsn
    result = agent.ask("What was the satellite-derived Herbaceous crops area in Kenya in 2021 from WorldCover?")
    assert any(r["value"] == 2641030 for r in result["data"])
