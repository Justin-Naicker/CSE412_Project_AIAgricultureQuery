"""Protect the reviewed reporting-area and aggregation boundaries."""

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "build_geography", ROOT / "scripts" / "build_geography.py"
)
geography = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geography)


def registry():
    data = (ROOT / "database" / "area_geography.csv").read_bytes()
    manifest = json.loads(
        (ROOT / "database" / "area_geography_source.json").read_text()
    )
    assert hashlib.sha256(data).hexdigest() == manifest["registry_sha256"]
    return list(csv.DictReader(data.decode().splitlines()))


def test_registry_keeps_source_codes_and_excludes_overlap():
    rows = registry()
    geography.validate_rows(rows)
    areas = {row["area_code"]: row for row in rows}
    assert len(rows) == 244
    assert sum(row["canonical_reporting"] == "true" for row in rows) == 202
    assert areas["351"]["canonical_reporting"] == "false"
    assert areas["5000"]["canonical_reporting"] == "false"
    assert areas["228"]["canonical_reporting"] == "false"  # USSR historical area.
    assert all(
        areas[code]["canonical_reporting"] == "true"
        for code in ("41", "96", "128", "214")
    )


def test_geography_matches_original_proposal_grouping_examples():
    areas = {row["area_code"]: row for row in registry()}
    assert areas["21"]["hemisphere"] == "Both"  # Brazil, not duplicated in N/S.
    assert areas["114"]["hemisphere"] == "Both"  # Kenya.
    assert areas["44"]["hemisphere"] == "Both"  # Colombia.
    assert areas["9"]["hemisphere"] == "Southern"  # Argentina.
    assert all(
        areas[code]["hemisphere"] == "Northern" for code in ("33", "41", "100", "159")
    )
    assert areas["68"]["hemisphere"] == "Northern"  # Metropolitan France.
    assert areas["21"]["region_name"] == "Americas"
    assert areas["114"]["region_name"] == "Africa"


def test_constituent_map_units_use_all_parts_without_centroid_guessing():
    def feature(low, high):
        return {
            "properties": {"ISO_A3": "-99", "ISO_A3_EH": "TST", "UN_A3": "-099"},
            "geometry": {"coordinates": [[[1, low], [2, high], [1, low]]]},
        }

    hemisphere, low, high, iso = geography.geometry_bounds(
        [feature(-1, -0.2), feature(0.2, 2)], "TST", "999"
    )
    assert (hemisphere, low, high, iso) == ("Both", "-1.000000", "2.000000", "TST")
    assert geography.geometry_bounds([], "TST", "999")[0] == "Unknown"
