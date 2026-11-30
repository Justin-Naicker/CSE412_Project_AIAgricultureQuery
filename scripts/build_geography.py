"""Rebuild/check the reviewed QCL reporting-area and geography registry.

Rebuilding requires the exact three provenance inputs listed in
database/area_geography_source.json. No database write or inference occurs.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "database" / "area_geography_source.json"
OUTPUT = ROOT / "database" / "area_geography.csv"
FIELDS = [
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
]
REGIONS = {
    "002": "Africa",
    "019": "Americas",
    "142": "Asia",
    "150": "Europe",
    "009": "Oceania",
}


class M49Table(HTMLParser):
    def __init__(self):
        super().__init__()
        self.active = False
        self.row = None
        self.cell = None
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "table" and dict(attrs).get("id") == "downloadTableEN":
            self.active = True
        if self.active and tag == "tr":
            self.row = []
        if self.active and tag in {"td", "th"}:
            self.cell = ""

    def handle_data(self, data):
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag):
        if self.active and tag in {"td", "th"} and self.cell is not None:
            self.row.append(" ".join(self.cell.split()))
            self.cell = None
        if self.active and tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        if tag == "table":
            self.active = False


def un_registry(html: str) -> dict[str, dict[str, str]]:
    parser = M49Table()
    parser.feed(html)
    if not parser.rows or "M49 Code" not in parser.rows[0]:
        raise ValueError("Official UN M49 English table was not found.")
    header = parser.rows[0]
    rows = [dict(zip(header, row, strict=True)) for row in parser.rows[1:]]
    result = {row["M49 Code"]: row for row in rows}
    if len(result) != len(rows) or len(rows) < 230:
        raise ValueError("Unexpected UN country/area registry shape.")
    return result


def latitudes(coordinates):
    if len(coordinates) >= 2 and isinstance(coordinates[0], (int, float)):
        yield coordinates[1]
    else:
        for part in coordinates:
            yield from latitudes(part)


def geometry_bounds(features: list[dict], iso3: str, m49: str) -> tuple:
    selected = [f for f in features if f["properties"]["ISO_A3"] == iso3]
    if not selected:
        selected = [f for f in features if f["properties"]["ISO_A3_EH"] == iso3]
    if not selected:
        selected = [f for f in features if f["properties"]["UN_A3"] == m49]
    if not selected:
        return "Unknown", "", "", ""
    values = [lat for f in selected for lat in latitudes(f["geometry"]["coordinates"])]
    low, high = min(values), max(values)
    hemisphere = "Both" if low < 0 < high else "Northern" if low >= 0 else "Southern"
    return hemisphere, f"{low:.6f}", f"{high:.6f}", iso3


def build_rows(areas: list[dict], un: dict, features: list[dict]) -> list[dict]:
    rows = []
    for area in sorted(areas, key=lambda row: int(row["area_code"])):
        code = area["area_code"]
        m49 = area["area_code_m49"].lstrip("'").zfill(3)
        row = dict.fromkeys(FIELDS, "")
        row.update(
            area_code=code,
            area_m49=m49,
            area_name=area["area"],
            canonical_reporting="false",
            hemisphere="Unknown",
        )
        country = un.get(m49) if int(code) < 5000 else None
        if country:
            region = country["Region Code"]
            row.update(
                canonical_reporting="true",
                region_code=region,
                region_name=REGIONS.get(region, ""),
                classification_note="Current UN M49 country/area matched by source M49 code; single macroregion.",
            )
            bounds = geometry_bounds(features, country["ISO-alpha3 Code"], m49)
        elif code == "214" and m49 == "158":
            # FAO reports this entity independently of mainland China and SARs.
            # UN M49 does not currently list it separately. No political claim.
            row.update(
                canonical_reporting="true",
                region_code="142",
                region_name="Asia",
                classification_note="Explicit FAOSTAT separate reporting-area exception 214/158; not a separate current UN M49 row. Asia from Natural Earth REGION_UN. Statistical use only.",
            )
            bounds = geometry_bounds(features, "TWN", "158")
        else:
            row["classification_note"] = (
                "Geographic/economic aggregate; excluded to prevent double counting."
                if int(code) >= 5000
                else "Composite, historical, or unmatched reporting area; excluded from canonical current-area comparisons."
            )
            bounds = "Unknown", "", "", ""
        row["hemisphere"], row["min_lat"], row["max_lat"], row["geometry_iso3"] = bounds
        if row["canonical_reporting"] == "true" and row["hemisphere"] == "Unknown":
            row["classification_note"] += (
                " No matching simplified map geometry; hemisphere Unknown."
            )
        if code == "41":
            row["classification_note"] += (
                " Uses FAOSTAT mainland entity 41; excludes overlapping combined China entity 351. Hong Kong, Macao and Taiwan remain distinct reporting areas."
            )
        if code == "68":
            row["classification_note"] += (
                " Natural Earth ISO_A3 FRA map unit is metropolitan France; overseas reporting areas remain separate."
            )
        rows.append(row)
    return rows


def validate_rows(rows: list[dict]) -> None:
    codes = [row["area_code"] for row in rows]
    if len(codes) != len(set(codes)):
        raise ValueError("Reporting area codes must be unique.")
    for row in rows:
        if row["canonical_reporting"] not in {"true", "false"}:
            raise ValueError("Invalid canonical-reporting flag.")
        if row["hemisphere"] not in {"Northern", "Southern", "Both", "Unknown"}:
            raise ValueError("Invalid hemisphere label.")
        if row["region_code"] and REGIONS.get(row["region_code"]) != row["region_name"]:
            raise ValueError("Only a single reviewed macroregion is allowed.")
        if row["canonical_reporting"] == "true" and int(row["area_code"]) >= 5000:
            raise ValueError("An aggregate cannot be canonical.")
        if row["min_lat"] and row["max_lat"]:
            low, high = float(row["min_lat"]), float(row["max_lat"])
            if not -90 <= low <= high <= 90:
                raise ValueError("Invalid latitude bounds.")
            expected = (
                "Both" if low < 0 < high else "Northern" if low >= 0 else "Southern"
            )
            if row["hemisphere"] != expected:
                raise ValueError(
                    "Hemisphere does not follow the published bounds rule."
                )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source-dir",
        type=Path,
        help="directory containing the three pinned source files",
    )
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    manifest = json.loads(MANIFEST.read_text())
    if args.check_only:
        data = OUTPUT.read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest["registry_sha256"]:
            raise ValueError("Geography registry checksum mismatch.")
        rows = list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
    else:
        if not args.source_dir:
            parser.error(
                "Supply --source-dir with reviewed provenance inputs, or use --check-only."
            )
        sources = {}
        for source in manifest["inputs"]:
            data = (args.source_dir / source["filename"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != source["sha256"]:
                raise ValueError(f"Input checksum mismatch: {source['filename']}")
            sources[source["filename"]] = data.decode("utf-8-sig")
        areas = list(csv.DictReader(io.StringIO(sources["qcl-areas.csv"])))
        un = un_registry(sources["un-m49.html"])
        features = json.loads(sources["natural-earth-map-units.geojson"])["features"]
        rows = build_rows(areas, un, features)
        validate_rows(rows)
        with OUTPUT.open("w", newline="", encoding="utf-8") as target:
            writer = csv.DictWriter(target, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    validate_rows(rows)
    canonical = [row for row in rows if row["canonical_reporting"] == "true"]
    print(
        json.dumps(
            {
                "rows": len(rows),
                "canonical_reporting_areas": len(canonical),
                "hemispheres": dict(Counter(row["hemisphere"] for row in canonical)),
                "sha256": hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
            }
        )
    )


if __name__ == "__main__":
    main()
