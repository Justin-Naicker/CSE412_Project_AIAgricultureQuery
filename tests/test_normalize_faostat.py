"""Reviewed registry validation and opt-in fresh-database migration checks."""

import importlib.util
import os
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "normalize_faostat", ROOT / "scripts/normalize_faostat.py"
)
normalizer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(normalizer)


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
