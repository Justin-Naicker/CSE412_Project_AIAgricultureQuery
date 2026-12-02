import copy
import decimal
import json
import os
from contextlib import contextmanager
from types import SimpleNamespace

import psycopg
import pytest

from codex_db.database import DatabaseTools, _json_value


class FakeCursor:
    def __init__(self, rows):
        self.rows = rows
        self.description = [
            SimpleNamespace(name=k) for k in (rows[0] if rows else {"value": None})
        ]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, query):
        self.query = query

    def fetchmany(self, count):
        return copy.deepcopy(self.rows[:count])


def fake_tools(rows, row_limit=200):
    tools = DatabaseTools("unused", row_limit=row_limit)

    @contextmanager
    def connect():
        yield SimpleNamespace(cursor=lambda **kwargs: FakeCursor(rows))

    tools._connection = connect
    return tools


def test_result_cannot_be_forged_or_changed_after_execution():
    tools = fake_tools([{"year": 2020, "value": decimal.Decimal("12.25"), "unit": "t"}])
    result = tools.execute_sql("SELECT year,value,unit FROM country_agricultural")
    assert result["rows"][0]["value"] == 12.25
    json.dumps(result)
    result["rows"][0]["unit"] = "ha"
    verified = tools.verify_result(result["result_id"], {"unit": "t", "year": 2020})
    assert verified["passed"]
    assert not tools.verify_result("invented")["passed"]
    assert not DatabaseTools("unused").verify_result(result["result_id"])["passed"]


def test_limit_fetches_extra_row_and_blocks_complete_verification():
    tools = fake_tools(
        [{"year": 2020, "value": i, "unit": "t"} for i in range(3)], row_limit=2
    )
    result = tools.execute_sql("SELECT year,value,unit FROM country_agricultural")
    assert result["row_count"] == 2
    assert result["truncated"]
    assert not tools.verify_result(result["result_id"])["passed"]


def test_verifier_rejects_stale_rows_after_a_later_query_or_failure():
    tools = fake_tools([{"value": 10, "unit": "ha"}])
    first = tools.execute_sql("SELECT value,unit FROM country_agricultural")
    assert tools.verify_result(first["result_id"])["passed"]
    second = tools.execute_sql("SELECT value,unit FROM country_agricultural LIMIT 1")
    assert "latest" in tools.verify_result(first["result_id"])["error"]
    assert tools.verify_result(second["result_id"])["passed"]
    assert "error" in tools.execute_sql("DELETE FROM country_agricultural")
    assert not tools.verify_result(second["result_id"])["passed"]


def test_missing_years_and_mixed_units_are_visible():
    tools = fake_tools([{"year": 2020, "unit": "t"}, {"year": 2022, "unit": "ha"}])
    result = tools.execute_sql("SELECT year,unit FROM country_agricultural")
    check = tools.verify_result(
        result["result_id"], {"start_year": 2020, "end_year": 2022, "unit": "t"}
    )
    assert not check["passed"]
    assert check["missing_years"] == [2021]
    assert check["warnings"]


def test_no_data_is_verifiable_without_nonempty_expectation():
    tools = fake_tools([])
    result = tools.execute_sql("SELECT value FROM country_agricultural WHERE year=9999")
    assert tools.verify_result(result["result_id"])["passed"]
    assert not tools.verify_result(result["result_id"], {"nonempty": True})["passed"]


def test_unsafe_sql_never_connects():
    tools = DatabaseTools("must-not-connect")
    result = tools.execute_sql("SELECT pg_sleep(99) FROM country_agricultural")
    assert "safe function" in result["error"]
    assert "result_id" not in result


@pytest.mark.parametrize(
    "expectations",
    [
        {"unit": {}},
        {"start_year": 2022, "end_year": 2020},
        {"expected_years": "2020"},
        {"verified": True},
        [],
        False,
        {"nonempty": "false"},
    ],
)
def test_malformed_expectations_are_rejected(expectations):
    tools = fake_tools([{"year": 2020, "unit": "t"}])
    result = tools.execute_sql("SELECT year,unit FROM country_agricultural")
    assert not tools.verify_result(result["result_id"], expectations)["passed"]


def test_json_numbers_are_finite():
    assert _json_value(decimal.Decimal("NaN")) is None
    assert _json_value(float("inf")) is None
    assert _json_value(decimal.Decimal("12.00")) == 12


def test_global_metadata_reads_small_catalogue_and_preserves_matching_and_cache():
    rows = []
    for grouping, field, name in (
        (7, "country", "Kenya"),
        (11, "product", "Maize (corn)"),
        (13, "measurement", "Yield"),
        (14, "unit", "t/ha"),
        (15, None, None),
    ):
        row = dict.fromkeys(("country", "product", "measurement", "unit"))
        row.update(first_year=1961, last_year=2024, records=100, grouping=grouping)
        if field:
            row[field] = name
        rows.append(row)
    cursor = FakeCursor(rows)
    calls = []
    tools = DatabaseTools("unused", view="normalized_agricultural")

    @contextmanager
    def connection():
        calls.append(True)
        yield SimpleNamespace(cursor=lambda **kwargs: cursor)

    tools._connection = connection
    result = tools.search_metadata("Kenya corn yield")
    assert result["year_range"] == [1961, 2024]
    assert result["records"] == 100
    assert result["matches"]["products"][0]["name"] == "Maize (corn)"
    assert "FROM public.normalized_agricultural_metadata" in cursor.query
    assert "GROUP BY" not in cursor.query
    assert "LIMIT 2001" in cursor.query
    assert tools.search_metadata("maize") == tools.search_metadata("corn")
    assert len(calls) == 1


@pytest.mark.parametrize(
    "failure",
    [
        psycopg.errors.UndefinedTable,
        psycopg.errors.InsufficientPrivilege,
        psycopg.errors.ObjectNotInPrerequisiteState,
    ],
)
def test_global_metadata_setup_error_is_actionable_without_slow_fallback(failure):
    calls = []

    class MissingCatalogue(FakeCursor):
        def execute(self, query):
            calls.append(query)
            raise failure("private connection diagnostic")

    tools = DatabaseTools("unused", view="normalized_agricultural")

    @contextmanager
    def connection():
        yield SimpleNamespace(cursor=lambda **kwargs: MissingCatalogue([]))

    tools._connection = connection
    result = tools.search_metadata("Kenya maize yield")
    assert "scripts/refresh_metadata.py" in result["error"]
    assert "private connection diagnostic" not in result["error"]
    assert len(calls) == 1
    assert tools._metadata is None


@pytest.mark.live
def test_real_reader_schema_query_and_verification():
    dsn = os.environ.get("CODEX_DB_TEST_DSN")
    if not dsn:
        pytest.skip("Set CODEX_DB_TEST_DSN to a non-superuser real database reader")
    tools = DatabaseTools(dsn)
    schema = tools.get_database_schema()
    assert "error" not in schema, schema
    assert list(schema["columns"]) == [
        "country",
        "product",
        "measurement",
        "year",
        "value",
        "unit",
    ]
    result = tools.execute_sql(
        "SELECT country,product,measurement,year,value,unit FROM country_agricultural WHERE country='India' AND product='Wheat' AND measurement='Production' AND year=2020"
    )
    assert "error" not in result, result
    assert result["row_count"] == 1
    assert tools.verify_result(
        result["result_id"], {"nonempty": True, "unit": "t", "year": 2020}
    )["passed"]
    metadata = tools.search_metadata("corn India production")
    assert "error" not in metadata, metadata
    assert any(
        item["name"] == "Maize (corn)" for item in metadata["matches"]["products"]
    )


@pytest.mark.live
def test_superuser_configuration_is_rejected():
    dsn = os.environ.get("CODEX_DB_TEST_ADMIN_DSN")
    if not dsn:
        pytest.skip("Set CODEX_DB_TEST_ADMIN_DSN for the isolated project admin only")
    result = DatabaseTools(dsn).get_database_schema()
    assert "non-superuser" in result["error"]


@pytest.mark.live
def test_real_reader_cannot_write_or_read_base_tables():
    dsn = os.environ.get("CODEX_DB_TEST_DSN")
    if not dsn:
        pytest.skip("Set CODEX_DB_TEST_DSN to a non-superuser real database reader")
    for query in (
        "INSERT INTO public.country(country_code,country_name) VALUES ('ZZZ','Test')",
        "SELECT * FROM public.faostat_s LIMIT 1",
    ):
        with psycopg.connect(dsn) as conn, pytest.raises(psycopg.Error) as exc:
            conn.execute(query)
        assert exc.value.sqlstate in ("42501", "25006")


@pytest.mark.live
def test_real_reader_expensive_join_is_canceled_and_can_recover():
    dsn = os.environ.get("CODEX_DB_TEST_DSN")
    if not dsn:
        pytest.skip("Set CODEX_DB_TEST_DSN to a non-superuser real database reader")
    tools = DatabaseTools(dsn, timeout_ms=100)
    result = tools.execute_sql(
        "SELECT COUNT(*) FROM country_agricultural a CROSS JOIN country_agricultural b"
    )
    assert "exceeded its time limit" in result["error"]
    assert "result_id" not in result
    assert "error" not in tools.get_database_schema()


@pytest.mark.live
def test_escaped_statement_text_remains_literal_on_real_postgres():
    dsn = os.environ.get("CODEX_DB_TEST_DSN")
    if not dsn:
        pytest.skip("Set CODEX_DB_TEST_DSN to a non-superuser real database reader")
    tools = DatabaseTools(dsn)
    result = tools.execute_sql(
        r"SELECT E'x\';SELECT pg_sleep(3);--' AS literal FROM country_agricultural LIMIT 1"
    )
    assert "error" not in result, result
    assert result["rows"] == [{"literal": "x';SELECT pg_sleep(3);--"}]
