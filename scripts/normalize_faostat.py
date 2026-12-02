"""Normalize the trusted QCL staging table in a NEW project database.

Preserves public Phase2 seed relations and satellite tables. All raw observations,
including missing values, retain source text, flags and notes. A repeated run
checks exact source parity and refuses changed input rather than overwriting it.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GEOGRAPHY = ROOT / "database/area_geography.csv"
DEFAULT_STATEMENT_TIMEOUT_SECONDS = 1800
PROTECTED_DATABASES = {
    "agriculture_db",
    "smterpro",
    "cse412_phase2_part2",
    "postgres",
    "template0",
    "template1",
}


def geography_rows(data: bytes) -> list[dict]:
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
    required = {
        "area_code",
        "area_m49",
        "area_name",
        "canonical_reporting",
        "region_code",
        "region_name",
        "hemisphere",
        "min_lat",
        "max_lat",
        "geometry_iso3",
        "classification_note",
    }
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Geography registry is missing required columns.")
    if len({row["area_code"] for row in rows}) != len(rows):
        raise ValueError("Geography registry has duplicate area codes.")
    for row in rows:
        if not row["area_code"].isdigit():
            raise ValueError("Geography area codes must be numeric source codes.")
        if row["hemisphere"] not in {"Northern", "Southern", "Both", "Unknown"}:
            raise ValueError("Unsupported hemisphere classification.")
        raw = row["canonical_reporting"].casefold()
        if raw not in {"true", "false", "1", "0"}:
            raise ValueError("Canonical reporting must be a boolean.")
        row["canonical_reporting"] = raw in {"true", "1"}
        if row["canonical_reporting"] and (
            int(row["area_code"]) >= 5000 or row["area_code"] == "351"
        ):
            raise ValueError(
                "Composite or geographic aggregate area cannot be canonical."
            )
        if bool(row["region_code"]) != bool(row["region_name"]):
            raise ValueError("A region code and label must be supplied together.")
    return rows


def validate_source(connection) -> int:
    count, invalid = connection.execute("""
        SELECT count(*), count(*) FILTER (WHERE
            area_code IS NULL OR item_code IS NULL OR element_code IS NULL OR year IS NULL
            OR area IS NULL OR item IS NULL OR element IS NULL OR unit IS NULL
            OR area_code_m49 IS NULL OR item_code_cpc IS NULL OR year_code IS NULL
            OR area_code !~ '^[0-9]+$' OR item_code !~ '^[0-9]+$'
            OR element_code !~ '^[0-9]+$' OR year !~ '^[0-9]{4}$'
            OR year <> year_code
            OR (value IS NOT NULL AND value !~ '^-?[0-9]+([.][0-9]+)?$'))
        FROM public.faostat_s
    """).fetchone()
    if not count or invalid:
        raise ValueError(
            "Source is empty or contains unsupported keys, labels, years or values."
        )
    if connection.execute("""
        SELECT 1 FROM public.faostat_s GROUP BY area_code,item_code,element_code,year
        HAVING count(*) > 1 LIMIT 1
    """).fetchone():
        raise ValueError("Source grain is not unique by area/item/element/year.")
    for key, fields in (
        ("area_code", ("area", "area_code_m49")),
        ("item_code", ("item", "item_code_cpc")),
        ("element_code", ("element", "unit")),
    ):
        # These identifiers are fixed literals above, not user-supplied SQL.
        if connection.execute(
            f"SELECT 1 FROM public.faostat_s GROUP BY {key} HAVING "
            + " OR ".join(f"count(DISTINCT {field}) <> 1" for field in fields)
            + " LIMIT 1"
        ).fetchone():
            raise ValueError(
                "Source dimension code maps to inconsistent labels or units."
            )
    return count


def load_geography(connection, rows: list[dict]) -> None:
    connection.execute("DROP TABLE IF EXISTS pg_temp.normalization_geography")
    connection.execute("""
        CREATE TEMP TABLE normalization_geography (
            area_code text PRIMARY KEY, area_m49 text, area_name text,
            canonical_reporting boolean, region_code text, region_name text,
            hemisphere text, min_lat numeric, max_lat numeric,
            geometry_iso3 text, classification_note text
        ) ON COMMIT DROP
    """)
    with connection.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO normalization_geography VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            [
                (
                    row["area_code"],
                    row["area_m49"].lstrip("'"),
                    row["area_name"],
                    row["canonical_reporting"],
                    row["region_code"] or None,
                    row["region_name"] or None,
                    row["hemisphere"],
                    row["min_lat"] or None,
                    row["max_lat"] or None,
                    row["geometry_iso3"] or None,
                    row["classification_note"],
                )
                for row in rows
            ],
        )
    if connection.execute("""
        WITH areas AS (SELECT DISTINCT area_code, ltrim(area_code_m49, chr(39)) AS m49, area FROM public.faostat_s)
        SELECT 1 FROM areas a FULL JOIN normalization_geography g ON a.area_code=g.area_code
        WHERE a.area_code IS NULL OR g.area_code IS NULL
           OR a.m49 IS DISTINCT FROM g.area_m49 OR a.area IS DISTINCT FROM g.area_name
        LIMIT 1
    """).fetchone():
        raise ValueError(
            "Reviewed geography registry does not exactly cover this source snapshot."
        )


def assert_parity(connection, expected_rows: int) -> dict:
    counts = dict(
        connection.execute("""
        SELECT 'observation', count(*) FROM faostat.observation
        UNION ALL SELECT 'country',count(*) FROM faostat.country
        UNION ALL SELECT 'item',count(*) FROM faostat.item
        UNION ALL SELECT 'element',count(*) FROM faostat.element
        UNION ALL SELECT 'crop',count(*) FROM faostat.crop
        UNION ALL SELECT 'livestock',count(*) FROM faostat.livestock
        UNION ALL SELECT 'normalized_agricultural',count(*) FROM public.normalized_agricultural
    """).fetchall()
    )
    if counts["observation"] != expected_rows:
        raise ValueError(
            "Normalized fact count differs from the source; refusing changed data."
        )
    if connection.execute("""
        WITH expected AS (
            SELECT item_code,min(item) AS item_name,min(item_code_cpc) AS item_code_cpc,
                   CASE WHEN bool_or(ltrim(item_code_cpc,chr(39)) LIKE 'F%') THEN 'Aggregate'
                        WHEN bool_or(element_code IN ('5312','5412')) THEN 'Crop'
                        WHEN bool_or(element_code IN ('5111','5112','5114','5313','5318','5320','5321','5413','5417','5424')) THEN 'Livestock'
                        ELSE 'Product' END AS item_type,
                   bool_or(ltrim(item_code_cpc,chr(39)) LIKE 'F%') AS is_aggregate
            FROM public.faostat_s GROUP BY item_code
        )
        SELECT 1 FROM expected s FULL JOIN faostat.item i ON i.item_code=s.item_code
        WHERE s.item_code IS NULL OR i.item_code IS NULL
           OR ROW(i.item_name,i.item_code_cpc,i.item_type,i.is_aggregate)
              IS DISTINCT FROM ROW(s.item_name,s.item_code_cpc,s.item_type,s.is_aggregate)
        LIMIT 1
    """).fetchone():
        raise ValueError(
            "Normalized item classification or membership differs from source-derived dimensions."
        )
    for relation, item_type in (("crop", "Crop"), ("livestock", "Livestock")):
        if connection.execute(
            f"SELECT 1 FROM faostat.item i FULL JOIN faostat.{relation} d ON d.item_code=i.item_code "
            "WHERE (i.item_type=%s) IS DISTINCT FROM (d.item_code IS NOT NULL) LIMIT 1",
            (item_type,),
        ).fetchone():
            raise ValueError(
                "Normalized crop/livestock membership differs from source-derived classification."
            )
    if connection.execute("""
        WITH expected AS (
            SELECT DISTINCT element_code,element AS element_name,unit AS source_unit,
                CASE WHEN element='Yield' AND unit='kg/ha' THEN 't/ha' ELSE unit END AS unit
            FROM public.faostat_s
        )
        SELECT 1 FROM expected s FULL JOIN faostat.element e ON e.element_code=s.element_code
        WHERE s.element_code IS NULL OR e.element_code IS NULL
           OR ROW(e.element_name,e.source_unit,e.unit) IS DISTINCT FROM ROW(s.element_name,s.source_unit,s.unit)
        LIMIT 1
    """).fetchone():
        raise ValueError(
            "Normalized element membership or units differ from the source."
        )
    if connection.execute("""
        SELECT 1 FROM public.faostat_s s
        LEFT JOIN faostat.observation o
          ON o.country_code=s.area_code AND o.item_code=s.item_code
         AND o.element_code=s.element_code AND o.year=s.year::integer
        LEFT JOIN faostat.country c ON c.country_code=s.area_code
        LEFT JOIN faostat.item i ON i.item_code=s.item_code
        LEFT JOIN faostat.element e ON e.element_code=s.element_code
        WHERE o.obs_id IS NULL
           OR ROW(c.country_name,c.area_m49,i.item_name,i.item_code_cpc,e.element_name,e.source_unit)
              IS DISTINCT FROM ROW(s.area,ltrim(s.area_code_m49,chr(39)),s.item,s.item_code_cpc,s.element,s.unit)
           OR ROW(o.source_value,o.source_year_code,o.source_flag,o.source_note,o.value,e.unit)
              IS DISTINCT FROM ROW(s.value,s.year_code,s.flag,s.note,
                  CASE WHEN s.element='Yield' AND s.unit='kg/ha' THEN s.value::numeric/1000 ELSE s.value::numeric END,
                  CASE WHEN s.element='Yield' AND s.unit='kg/ha' THEN 't/ha' ELSE s.unit END)
        LIMIT 1
    """).fetchone():
        raise ValueError(
            "Normalized dimensions/facts differ from the source; refusing changed data."
        )
    if connection.execute("""
        SELECT 1 FROM faostat.country c FULL JOIN normalization_geography g
          ON c.country_code=g.area_code
        LEFT JOIN faostat.region r ON r.region_code=c.region_code
        WHERE c.country_code IS NULL OR g.area_code IS NULL
           OR ROW(c.is_aggregate,c.canonical_reporting,c.hemisphere,c.region_code,r.region_name,
                  c.geometry_iso3,c.min_lat,c.max_lat,c.classification_note)
              IS DISTINCT FROM ROW(g.area_code::integer>=5000 OR g.area_code='351',g.canonical_reporting,g.hemisphere,g.region_code,g.region_name,
                  g.geometry_iso3,g.min_lat,g.max_lat,g.classification_note)
        LIMIT 1
    """).fetchone():
        raise ValueError("Normalized geography differs from the reviewed registry.")
    if connection.execute("""
        WITH expected AS (
            SELECT DISTINCT region_code,region_name FROM normalization_geography WHERE region_code IS NOT NULL
        )
        SELECT 1 FROM expected g FULL JOIN faostat.region r ON r.region_code=g.region_code
        WHERE g.region_code IS NULL OR r.region_code IS NULL OR r.region_name IS DISTINCT FROM g.region_name
        LIMIT 1
    """).fetchone():
        raise ValueError(
            "Normalized region membership differs from the reviewed registry."
        )
    if connection.execute("""
        WITH expected AS (
            SELECT area_code AS country_code,region_code FROM normalization_geography WHERE region_code IS NOT NULL
        )
        SELECT 1 FROM expected g FULL JOIN faostat.country_region r ON r.country_code=g.country_code
        WHERE g.country_code IS NULL OR r.country_code IS NULL OR r.region_code IS DISTINCT FROM g.region_code
        LIMIT 1
    """).fetchone():
        raise ValueError(
            "Normalized country-region membership differs from the reviewed registry."
        )
    return counts


def statement_timeout_seconds(value: str | int) -> int:
    try:
        seconds = int(value)
    except (ValueError, TypeError):
        raise ValueError("Import statement timeout must be 1-86400 seconds.") from None
    if str(seconds) != str(value) or not 1 <= seconds <= 86400:
        raise ValueError("Import statement timeout must be 1-86400 seconds.")
    return seconds


def normalize(
    connection,
    registry: bytes,
    *,
    timeout_seconds: int = DEFAULT_STATEMENT_TIMEOUT_SECONDS,
) -> dict:
    timeout_seconds = statement_timeout_seconds(timeout_seconds)
    rows = geography_rows(registry)
    registry_hash = hashlib.sha256(registry).hexdigest()
    provenance = json.loads(
        (ROOT / "database/area_geography_source.json").read_text(encoding="utf-8")
    )
    if registry_hash != provenance["registry_sha256"]:
        raise ValueError(
            "Geography registry checksum differs from its reviewed source manifest."
        )
    with connection.transaction():
        database = connection.execute("SELECT current_database()").fetchone()[0]
        if database in PROTECTED_DATABASES:
            raise ValueError(
                "Use a NEW project database; the existing demo/course databases are protected."
            )
        # Installation copies 4.2M rows; this is separate from the reader's 10s limit.
        # Transaction-local configuration restores the previous limit on commit/rollback.
        connection.execute(
            "SELECT set_config('statement_timeout', %s, true)",
            (f"{timeout_seconds}s",),
        )
        connection.execute("SET LOCAL lock_timeout = '5s'")
        connection.execute("SET LOCAL work_mem = '64MB'")
        connection.execute("SELECT pg_advisory_xact_lock(412, 20261129)")
        connection.execute("LOCK TABLE public.faostat_s IN SHARE MODE")
        source_rows = validate_source(connection)
        load_geography(connection, rows)
        if (
            connection.execute(
                "SELECT to_regclass('faostat.import_manifest')"
            ).fetchone()[0]
            is None
        ):
            connection.execute(
                (ROOT / "database/normalize_faostat.sql").read_text(encoding="utf-8")
            )
        connection.execute(
            "LOCK TABLE faostat.import_manifest, faostat.observation IN SHARE ROW EXCLUSIVE MODE"
        )
        previous = connection.execute(
            "SELECT source_rows,geography_sha256,geography_provenance FROM faostat.import_manifest WHERE dataset_id='team-qcl-snapshot'"
        ).fetchone()
        if previous:
            if previous != (source_rows, registry_hash, provenance):
                raise ValueError(
                    "Source count or reviewed geography changed; review a new migration instead."
                )
            counts = assert_parity(connection, source_rows)
            connection.execute(
                (ROOT / "database/normalized_metadata.sql").read_text(encoding="utf-8")
            )
            return {
                "inserted": 0,
                "source_rows": source_rows,
                "counts": counts,
                "geography_sha256": registry_hash,
            }
        existing = connection.execute("""
            SELECT EXISTS(SELECT 1 FROM faostat.country)
                OR EXISTS(SELECT 1 FROM faostat.item)
                OR EXISTS(SELECT 1 FROM faostat.element)
                OR EXISTS(SELECT 1 FROM faostat.observation)
        """).fetchone()[0]
        if existing:
            raise ValueError(
                "Unrecognized nonempty normalized schema; refusing to overwrite it."
            )
        connection.execute(
            "INSERT INTO faostat.region SELECT DISTINCT region_code,region_name FROM normalization_geography WHERE region_code IS NOT NULL"
        )
        connection.execute("""
            INSERT INTO faostat.country
            SELECT area_code,area_name,area_m49,area_code::integer>=5000 OR area_code='351',
                   canonical_reporting,hemisphere,region_code,geometry_iso3,min_lat,max_lat,classification_note
            FROM normalization_geography
        """)
        connection.execute(
            "INSERT INTO faostat.country_region SELECT country_code,region_code FROM faostat.country WHERE region_code IS NOT NULL"
        )
        connection.execute("""
            INSERT INTO faostat.item
            SELECT item_code,min(item),min(item_code_cpc),
                   CASE WHEN bool_or(ltrim(item_code_cpc,chr(39)) LIKE 'F%') THEN 'Aggregate'
                        WHEN bool_or(element_code IN ('5312','5412')) THEN 'Crop'
                        WHEN bool_or(element_code IN ('5111','5112','5114','5313','5318','5320','5321','5413','5417','5424')) THEN 'Livestock'
                        ELSE 'Product' END,
                   bool_or(ltrim(item_code_cpc,chr(39)) LIKE 'F%')
            FROM public.faostat_s GROUP BY item_code
        """)
        connection.execute(
            "INSERT INTO faostat.crop SELECT item_code,'Individual QCL crop with harvested-area or crop-yield observations' FROM faostat.item WHERE item_type='Crop'"
        )
        connection.execute(
            "INSERT INTO faostat.livestock SELECT item_code,'Individual QCL livestock or animal product with stock/animal/yield observations' FROM faostat.item WHERE item_type='Livestock'"
        )
        connection.execute("""
            INSERT INTO faostat.element
            SELECT DISTINCT element_code,element,unit,
                   CASE WHEN element='Yield' AND unit='kg/ha' THEN 't/ha' ELSE unit END
            FROM public.faostat_s
        """)
        connection.execute("""
            INSERT INTO faostat.observation
                (country_code,item_code,element_code,year,value,source_value,source_year_code,source_flag,source_note)
            SELECT area_code,item_code,element_code,year::integer,
                   CASE WHEN element='Yield' AND unit='kg/ha' THEN value::numeric/1000 ELSE value::numeric END,
                   value,year_code,flag,note FROM public.faostat_s
        """)
        for relation in (
            "country",
            "item",
            "element",
            "observation",
            "region",
            "country_region",
        ):
            connection.execute(f"ANALYZE faostat.{relation}")
        counts = assert_parity(connection, source_rows)
        connection.execute(
            (ROOT / "database/normalized_metadata.sql").read_text(encoding="utf-8")
        )
        connection.execute(
            "INSERT INTO faostat.import_manifest(dataset_id,source_rows,geography_sha256,geography_provenance) VALUES ('team-qcl-snapshot',%s,%s,%s)",
            (source_rows, registry_hash, Jsonb(provenance)),
        )
        return {
            "inserted": source_rows,
            "source_rows": source_rows,
            "counts": counts,
            "geography_sha256": registry_hash,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dsn-env", default="CODEX_DB_ADMIN_DSN")
    parser.add_argument("--geography", type=Path, default=DEFAULT_GEOGRAPHY)
    parser.add_argument(
        "--statement-timeout-seconds",
        type=statement_timeout_seconds,
        default=DEFAULT_STATEMENT_TIMEOUT_SECONDS,
        help="per-statement installation limit, 1-86400 seconds (default: 1800); not the app query limit",
    )
    args = parser.parse_args()
    dsn = os.environ.get(args.dsn_env)
    if not dsn:
        parser.error(
            f"Set {args.dsn_env} privately to the NEW project database administrator connection."
        )
    try:
        registry = args.geography.read_bytes()
        print(
            "Normalizing and checking 4.2M source records; this can take several minutes. "
            f"Import statement limit: {args.statement_timeout_seconds}s.",
            flush=True,
        )
        with psycopg.connect(dsn, connect_timeout=5) as connection:
            result = normalize(
                connection, registry, timeout_seconds=args.statement_timeout_seconds
            )
    except psycopg.errors.QueryCanceled:
        parser.error(
            "Normalization was canceled or exceeded the installation statement limit. "
            "This attempt was rolled back. Keep the restored database and rerun with "
            "--statement-timeout-seconds 3600 if the limit was reached. "
            "Do not recreate or restore over the database. The app query limit is unchanged."
        )
    except (OSError, ValueError, psycopg.Error) as exc:
        # Do not print DSNs or provider/connection diagnostics that could include credentials.
        if isinstance(exc, ValueError):
            parser.error(str(exc))
        parser.error(
            f"{type(exc).__name__}: normalization did not complete; inspect local database configuration."
        )
    print(json.dumps(result, indent=2))
    print("Original public Phase2 tables, QCL views and satellite data were preserved.")
    print(
        "Grant only SELECT on public.normalized_agricultural and "
        "public.normalized_agricultural_metadata to the app reader separately."
    )


if __name__ == "__main__":
    main()
