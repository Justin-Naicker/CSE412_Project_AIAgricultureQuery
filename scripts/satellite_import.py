"""Load the pinned, real WorldCover-derived eight-row snapshot into a project DB.

The default path works offline. --verify-download additionally checks that the
public FAO archive still matches the pinned bytes and the curated source rows.
An administrator DSN is read only from the named environment variable.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import psycopg
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "database" / "satellite_source.json"
SNAPSHOT = ROOT / "database" / "satellite_snapshot.csv"
COUNTRIES = {
    "Argentina": ("9", "'032"),
    "Brazil": ("21", "'076"),
    "Canada": ("33", "'124"),
    "China": ("351", "'159"),
    "Colombia": ("44", "'170"),
    "India": ("100", "'356"),
    "Kenya": ("114", "'404"),
    "Nigeria": ("159", "'566"),
}
FIELDS = [
    "Area Code",
    "Area Code (M49)",
    "Area",
    "Item Code",
    "Item",
    "Element Code",
    "Element",
    "Year Code",
    "Year",
    "Unit",
    "Value",
    "Flag",
]


def source_rows(data: bytes) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
    if reader.fieldnames != FIELDS:
        raise ValueError("Unexpected FAOSTAT LC columns; review the source snapshot.")
    return list(reader)


def validate_snapshot(data: bytes, manifest: dict) -> list[dict[str, str]]:
    if hashlib.sha256(data).hexdigest() != manifest["snapshot_sha256"]:
        raise ValueError("Snapshot checksum mismatch; refusing unreviewed data.")
    rows = source_rows(data)
    if len(rows) != 8 or len({row["Area"] for row in rows}) != 8:
        raise ValueError(
            "Expected exactly one row for each of eight reporting entities."
        )
    for row in rows:
        country = row["Area"]
        if (
            country not in COUNTRIES
            or (row["Area Code"], row["Area Code (M49)"]) != COUNTRIES[country]
        ):
            raise ValueError("Reporting-entity code/name mismatch.")
        if any(
            row[key] != value
            for key, value in {
                "Item Code": "6971",
                "Item": "Herbaceous crops",
                "Element Code": "5013",
                "Element": "Area from WorldCover",
                "Year Code": "2021",
                "Year": "2021",
                "Unit": "1000 ha",
                "Flag": "E",
            }.items()
        ):
            raise ValueError("Unexpected year, unit, class, product, or source flag.")
        try:
            value = Decimal(row["Value"])
        except InvalidOperation as exc:
            raise ValueError("Invalid satellite source value.") from exc
        if not value.is_finite() or value < 0:
            raise ValueError(
                "Missing/nonfinite/negative area cannot become a measurement."
            )
    return rows


def verify_archive(archive: bytes, rows: list[dict[str, str]], manifest: dict) -> None:
    if hashlib.sha256(archive).hexdigest() != manifest["archive_sha256"]:
        raise ValueError(
            "FAO archive changed; review before updating the pinned snapshot."
        )
    with ZipFile(io.BytesIO(archive)) as zipped:
        all_rows = source_rows(zipped.read(manifest["csv_member"]))
    selected = [
        row
        for row in all_rows
        if row["Area"] in COUNTRIES
        and row["Item Code"] == "6971"
        and row["Element Code"] == "5013"
        and row["Year"] == "2021"
    ]
    if sorted(selected, key=lambda row: row["Area"]) != sorted(
        rows, key=lambda row: row["Area"]
    ):
        raise ValueError("Curated rows do not match the original FAO archive.")


def import_snapshot(connection, rows: list[dict[str, str]], manifest: dict) -> int:
    """Transactionally import once, or prove that an existing import is identical."""
    dataset_id = manifest["dataset_id"]
    expected = [
        (
            dataset_id,
            row["Area Code"],
            row["Area Code (M49)"].lstrip("'"),
            row["Area"],
            row["Item Code"],
            row["Item"],
            row["Element Code"],
            row["Element"],
            int(row["Year"]),
            row["Unit"],
            Decimal(row["Value"]),
            row["Flag"],
        )
        for row in rows
    ]
    expected.sort(key=lambda row: row[1])
    with connection.transaction():
        connection.execute((ROOT / "database" / "satellite_schema.sql").read_text())
        # Prevent a concurrent importer from racing the empty-table check.
        connection.execute(
            "LOCK TABLE public.satellite_dataset, public.satellite_observation IN SHARE ROW EXCLUSIVE MODE"
        )
        existing_dataset = connection.execute(
            "SELECT dataset_id, title, source_url, source_sha256, snapshot_sha256, provenance "
            "FROM public.satellite_dataset ORDER BY dataset_id"
        ).fetchall()
        expected_dataset = (
            dataset_id,
            manifest["title"],
            manifest["archive_url"],
            manifest["archive_sha256"],
            manifest["snapshot_sha256"],
            manifest,
        )
        existing_rows = connection.execute(
            "SELECT dataset_id, area_code, area_m49, country, item_code, product, "
            "element_code, measurement, year, source_unit, source_value, source_flag "
            "FROM public.satellite_observation ORDER BY area_code"
        ).fetchall()
        if existing_dataset or existing_rows:
            if existing_dataset != [expected_dataset] or existing_rows != expected:
                raise ValueError(
                    "Existing satellite data differ; refusing to overwrite them."
                )
            return 0
        connection.execute(
            "INSERT INTO public.satellite_dataset VALUES (%s,%s,%s,%s,%s,%s)",
            (*expected_dataset[:-1], Jsonb(manifest)),
        )
        with connection.cursor() as cursor:
            cursor.executemany(
                "INSERT INTO public.satellite_observation VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                expected,
            )
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dsn-env", default="CODEX_DB_ADMIN_DSN")
    parser.add_argument("--verify-download", action="store_true")
    parser.add_argument(
        "--source-zip", type=Path, help="verify an already downloaded original archive"
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="validate provenance without accessing PostgreSQL",
    )
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    rows = validate_snapshot(SNAPSHOT.read_bytes(), manifest)
    if args.verify_download or args.source_zip:
        if args.source_zip:
            archive = args.source_zip.read_bytes()
        else:
            with urlopen(manifest["archive_url"], timeout=30) as response:
                archive = response.read(10_000_001)
            if len(archive) > 10_000_000:
                parser.error("Unexpected source archive size; review the release.")
        verify_archive(archive, rows, manifest)
        print("Original FAO archive and all eight curated rows verified.")
    if args.check_only:
        print(
            "Pinned snapshot verified: 8 actual WorldCover-derived records, 2021, source unit 1000 ha."
        )
        return
    dsn = os.environ.get(args.dsn_env)
    if not dsn:
        parser.error(
            f"Set {args.dsn_env} to an administrator DSN for a NEW project database."
        )
    with psycopg.connect(dsn) as connection:
        count = import_snapshot(connection, rows, manifest)
    print(
        f"Satellite import complete: {count} inserted, {len(rows)} verified rows available."
    )
    print(
        "Grant the application reader SELECT on public.satellite_agricultural separately."
    )


if __name__ == "__main__":
    main()
