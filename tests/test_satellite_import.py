"""Check source integrity and land-cover semantics without model inference."""

import copy
import importlib.util
import json
import os
from decimal import Decimal
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "satellite_import", ROOT / "scripts" / "satellite_import.py"
)
satellite = importlib.util.module_from_spec(spec)
spec.loader.exec_module(satellite)


def test_bundled_snapshot_provenance_and_actual_reference_value():
    manifest = json.loads(satellite.MANIFEST.read_text())
    rows = satellite.validate_snapshot(satellite.SNAPSHOT.read_bytes(), manifest)
    kenya = next(row for row in rows if row["Area"] == "Kenya")
    assert Decimal(kenya["Value"]) * 1000 == Decimal(2641030)
    assert {row["Year"] for row in rows} == {"2021"}
    assert {row["Item"] for row in rows} == {"Herbaceous crops"}
    assert {row["Flag"] for row in rows} == {"E"}
    assert manifest["archive_data_rows"] == 213582


def test_changed_snapshot_rejected_before_parse_or_database():
    manifest = json.loads(satellite.MANIFEST.read_text())
    with pytest.raises(ValueError, match="checksum"):
        satellite.validate_snapshot(
            satellite.SNAPSHOT.read_bytes().replace(b"2641.030000", b"0"), manifest
        )


def test_original_archive_revision_must_be_reviewed():
    manifest = json.loads(satellite.MANIFEST.read_text())
    with pytest.raises(ValueError, match="archive changed"):
        satellite.verify_archive(b"unreviewed archive", [], manifest)


@pytest.mark.live
def test_live_satellite_import_is_idempotent_and_never_overwrites():
    dsn = os.environ.get("CODEX_DB_SATELLITE_TEST_ADMIN_DSN")
    if not dsn:
        pytest.skip(
            "Set CODEX_DB_SATELLITE_TEST_ADMIN_DSN to a disposable project database"
        )
    manifest = json.loads(satellite.MANIFEST.read_text())
    rows = satellite.validate_snapshot(satellite.SNAPSHOT.read_bytes(), manifest)
    # Roll back the outer transaction, including all DDL/data, on completion.
    with (
        psycopg.connect(dsn) as connection,
        connection.transaction(force_rollback=True),
    ):
        satellite.import_snapshot(connection, rows, manifest)
        assert satellite.import_snapshot(connection, rows, manifest) == 0
        actual = connection.execute(
            "SELECT value,unit FROM satellite_agricultural WHERE country='Kenya'"
        ).fetchone()
        assert actual == (Decimal(2641030), "ha")
        changed = copy.deepcopy(rows)
        changed[0]["Value"] = "1"
        with pytest.raises(ValueError, match="refusing to overwrite"):
            satellite.import_snapshot(connection, changed, manifest)
        assert (
            connection.execute(
                "SELECT count(*) FROM satellite_agricultural"
            ).fetchone()[0]
            == 8
        )
