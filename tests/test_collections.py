"""Collection boundaries must preserve source and prevent cross-view SQL reads."""

from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from codex_db.agent import DatabaseAgent
from codex_db.collections import COLLECTIONS, configured_views
from codex_db.database import DatabaseTools
from codex_db.sql_guard import UnsafeSQL, validate_sql


def test_collection_selection_is_explicit_and_does_not_mutate_env(
    monkeypatch, tmp_path
):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.setenv("CODEX_DB_DSN", "unused-test-reader")
    monkeypatch.setenv("CODEX_DB_VIEW", "country_agricultural")
    assert configured_views("country_agricultural", None) == ["country_agricultural"]
    assert configured_views(
        "country_agricultural",
        "country_agricultural, satellite_agricultural, satellite_agricultural",
    ) == ["country_agricultural", "satellite_agricultural"]
    assert (
        DatabaseAgent.from_env(view="satellite_agricultural").view
        == "satellite_agricultural"
    )
    assert DatabaseAgent.from_env().view == "country_agricultural"
    with pytest.raises(ValueError):
        configured_views("country_agricultural", "pg_catalog.pg_roles")


@pytest.mark.parametrize("view", COLLECTIONS)
def test_selected_view_is_the_only_permitted_physical_relation(view):
    assert f"FROM {view}" in validate_sql(f"SELECT value,unit FROM {view}", view)
    other = next(name for name in COLLECTIONS if name != view)
    with pytest.raises(UnsafeSQL):
        validate_sql(f"SELECT value FROM {other}", view)
    with pytest.raises(UnsafeSQL):
        validate_sql(
            f"SELECT a.value FROM {view} a JOIN satellite_observation b ON true", view
        )
    with pytest.raises(UnsafeSQL):
        validate_sql("SELECT * FROM normalized_agricultural_metadata", view)


def test_satellite_schema_discloses_real_metric_and_source():
    tools = DatabaseTools("unused", view="satellite_agricultural")

    @contextmanager
    def connection():
        yield SimpleNamespace(
            execute=lambda _: SimpleNamespace(
                description=[
                    SimpleNamespace(name=n)
                    for n in (
                        "country",
                        "product",
                        "measurement",
                        "year",
                        "value",
                        "unit",
                    )
                ]
            )
        )

    tools._connection = connection
    schema = tools.get_database_schema()
    assert "error" not in schema
    assert "satellite-derived" in schema["source"]
    assert "WorldCover 2021" in schema["scope"]
    assert any("not harvested area" in note for note in schema["notes"])
    assert not any("No satellite data" in note for note in schema["notes"])


@pytest.mark.live
def test_live_satellite_reader_owns_and_verifies_original_area():
    import os

    dsn = os.environ.get("CODEX_DB_TEST_SATELLITE_DSN")
    if not dsn:
        pytest.skip("Requires next-stage database with the real satellite snapshot")
    tools = DatabaseTools(dsn, view="satellite_agricultural")
    assert "error" not in tools.get_database_schema()
    metadata = tools.search_metadata("Kenya Herbaceous crops WorldCover")
    assert metadata["year_range"] == [2021, 2021]
    result = tools.execute_sql(
        "SELECT country,product,measurement,year,value,unit FROM satellite_agricultural WHERE country='Kenya'"
    )
    assert result["rows"] == [
        {
            "country": "Kenya",
            "product": "Herbaceous crops",
            "measurement": "Area from WorldCover",
            "year": 2021,
            "value": 2641030,
            "unit": "ha",
        }
    ]
    assert tools.verify_result(
        result["result_id"], {"unit": "ha", "expected_years": [2021], "nonempty": True}
    )["passed"]
    assert "satellite-derived" in result["source"]
    assert "error" in tools.execute_sql("SELECT * FROM satellite_observation")


@pytest.mark.live
def test_live_normalized_reader_has_global_scope_without_base_table_access():
    import os

    import psycopg

    dsn = os.environ.get("CODEX_DB_TEST_NORMALIZED_DSN")
    if not dsn:
        pytest.skip("Requires the normalized next-stage reader")
    tools = DatabaseTools(dsn, view="normalized_agricultural")
    schema = tools.get_database_schema()
    assert len(schema["columns"]) == 13
    assert {"hemisphere", "region", "item_type", "source_flag"}.issubset(
        schema["columns"]
    )
    metadata = tools.search_metadata("Kenya maize yield")
    assert metadata["records"] == 2952061
    assert metadata["year_range"] == [1961, 2024]
    assert any(row["name"] == "Kenya" for row in metadata["matches"]["countries"])
    assert any(row["name"] == "Maize (corn)" for row in metadata["matches"]["products"])
    result = tools.execute_sql(
        "SELECT country,year,value,unit FROM normalized_agricultural WHERE product='Wheat' AND measurement='Production' AND unit='t' AND year=2021 ORDER BY value DESC,country LIMIT 10"
    )
    assert result["row_count"] == 10
    assert result["rows"][0]["country"] == "China, mainland"
    assert result["rows"][0]["value"] == 136946000
    assert all(
        row["country"] not in {"World", "China", "Asia"} for row in result["rows"]
    )
    assert tools.verify_result(result["result_id"], {"unit": "t", "year": 2021})[
        "passed"
    ]
    assert "error" in tools.execute_sql("SELECT * FROM faostat.observation LIMIT 1")
    for query in (
        "SELECT * FROM public.faostat_s LIMIT 1",
        "SELECT * FROM faostat.observation LIMIT 1",
        "UPDATE faostat.observation SET value=0 WHERE false",
        "REFRESH MATERIALIZED VIEW public.normalized_agricultural_metadata",
    ):
        with psycopg.connect(dsn) as connection, pytest.raises(psycopg.Error) as exc:
            connection.execute(query)
        assert exc.value.sqlstate in {"42501", "25006"}
