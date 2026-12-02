"""Reviewed registry validation and opt-in fresh-database migration checks."""

import importlib.util
import os
from contextlib import nullcontext
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "normalize_faostat", ROOT / "scripts/normalize_faostat.py"
)
normalizer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(normalizer)


@pytest.mark.parametrize("value", [0, -1, 86401, "off", "1.5", None, True])
def test_import_timeout_rejects_unbounded_or_invalid_values(value):
    with pytest.raises(ValueError, match="1-86400"):
        normalizer.statement_timeout_seconds(value)


@pytest.mark.parametrize("override, expected", [(None, "1800s"), (3600, "3600s")])
def test_import_uses_transaction_local_installation_limit(
    monkeypatch, override, expected
):
    calls = []

    class Connection:
        def transaction(self):
            return nullcontext()

        def execute(self, query, parameters=None):
            calls.append((query, parameters))
            return self

        def fetchone(self):
            return ("agriculture_timeout_test",)

    class ReachedSourceCheck(Exception):
        pass

    def stop_before_import(connection):
        raise ReachedSourceCheck

    monkeypatch.setattr(normalizer, "validate_source", stop_before_import)
    kwargs = {} if override is None else {"timeout_seconds": override}
    with pytest.raises(ReachedSourceCheck):
        normalizer.normalize(
            Connection(), normalizer.DEFAULT_GEOGRAPHY.read_bytes(), **kwargs
        )
    assert ("SELECT set_config('statement_timeout', %s, true)", (expected,)) in calls


def test_canceled_cli_explains_safe_retry_without_connection_secrets(
    monkeypatch, capsys
):
    monkeypatch.setenv("CODEX_DB_ADMIN_DSN", "private-admin-connection")
    monkeypatch.setattr("sys.argv", ["normalize_faostat.py"])

    def canceled(*args, **kwargs):
        raise psycopg.errors.QueryCanceled("private-admin-connection")

    monkeypatch.setattr(normalizer.psycopg, "connect", canceled)
    with pytest.raises(SystemExit) as exc:
        normalizer.main()
    assert exc.value.code == 2
    output = capsys.readouterr()
    assert "1800s" in output.out
    assert "rolled back" in output.err
    assert "--statement-timeout-seconds 3600" in output.err
    assert "private-admin-connection" not in output.out + output.err


def registry_row(canonical="true", area_code="114"):
    return (
        "area_code,area_m49,area_name,canonical_reporting,region_code,region_name,hemisphere,min_lat,max_lat,geometry_iso3,classification_note\n"
        f"{area_code},404,Kenya,{canonical},002,Africa,Both,-4.7,5.0,KEN,Reviewed source area\n"
    ).encode()


def test_registry_requires_known_boolean_and_rejects_overlapping_composite():
    assert normalizer.geography_rows(registry_row())[0]["canonical_reporting"] is True
    with pytest.raises(ValueError, match="boolean"):
        normalizer.geography_rows(registry_row(canonical="perhaps"))
    with pytest.raises(ValueError, match="aggregate"):
        normalizer.geography_rows(registry_row(area_code="351"))
    with pytest.raises(ValueError, match="aggregate"):
        normalizer.geography_rows(registry_row(area_code="5000"))


def test_registry_rejects_duplicate_reporting_areas_and_missing_columns():
    data = registry_row()
    with pytest.raises(ValueError, match="duplicate"):
        normalizer.geography_rows(data + data.splitlines(keepends=True)[1])
    with pytest.raises(ValueError, match="required columns"):
        normalizer.geography_rows(b"area_code\n114\n")


@pytest.mark.live
def test_live_import_timeout_rolls_back_and_restores_session_limit(monkeypatch):
    dsn = os.environ.get("CODEX_DB_NORMALIZATION_TEST_DSN")
    if not dsn:
        pytest.skip("Requires a disposable next-stage database")

    def slow_source(connection):
        assert connection.execute("SHOW statement_timeout").fetchone()[0] == "1s"
        connection.execute("SELECT pg_sleep(1.2)")
        pytest.fail("The import statement limit was not enforced")

    monkeypatch.setattr(normalizer, "validate_source", slow_source)
    with psycopg.connect(dsn, autocommit=True) as connection:
        connection.execute("SET statement_timeout = '7s'")
        with pytest.raises(psycopg.errors.QueryCanceled):
            normalizer.normalize(
                connection, normalizer.DEFAULT_GEOGRAPHY.read_bytes(), timeout_seconds=1
            )
        assert connection.execute("SHOW statement_timeout").fetchone()[0] == "7s"
        assert connection.execute("SELECT 1").fetchone()[0] == 1


@pytest.mark.live
def test_live_repeat_and_source_revision_are_safe():
    dsn = os.environ.get("CODEX_DB_NORMALIZATION_TEST_DSN")
    if not dsn:
        pytest.skip("Requires a disposable already-normalized next-stage database")
    registry = normalizer.DEFAULT_GEOGRAPHY.read_bytes()
    with psycopg.connect(dsn) as connection:
        database = connection.execute("SELECT current_database()").fetchone()[0]
        if database in normalizer.PROTECTED_DATABASES:
            pytest.fail("Refusing to modify a protected database even inside rollback")
        connection.rollback()
        # All source perturbations and any migration changes are rolled back.
        with connection.transaction(force_rollback=True):
            result = normalizer.normalize(connection, registry)
            assert result["inserted"] == 0
            assert result["counts"]["observation"] == result["source_rows"]
            original = connection.execute(
                "SELECT source_flag FROM faostat.observation WHERE country_code='114' AND item_code='56' AND element_code='5412' AND year=2020"
            ).fetchone()[0]
            connection.execute(
                "UPDATE public.faostat_s SET flag='unreviewed-revision' WHERE area_code='114' AND item_code='56' AND element_code='5412' AND year='2020'"
            )
            with pytest.raises(ValueError, match="differ from the source"):
                normalizer.normalize(connection, registry)
            assert (
                connection.execute(
                    "SELECT source_flag FROM faostat.observation WHERE country_code='114' AND item_code='56' AND element_code='5412' AND year=2020"
                ).fetchone()[0]
                == original
            )
            connection.execute(
                "UPDATE public.faostat_s SET flag=%s WHERE area_code='114' AND item_code='56' AND element_code='5412' AND year='2020'",
                (original,),
            )
            connection.execute(
                "UPDATE faostat.item SET item_type='Product' WHERE item_code='125'"
            )
            with pytest.raises(ValueError, match="item classification"):
                normalizer.normalize(connection, registry)
