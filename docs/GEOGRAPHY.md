# Reporting areas, regions and hemispheres

The normalized QCL collection uses a reviewed registry of **202 current reporting
countries and areas**. This means statistical reporting areas, not sovereign
states only. The registry covers every one of the original snapshot's 244 area
codes, including the excluded records, so the loader does not silently assign
unknown records to a country or region.

[`area_geography.csv`](../database/area_geography.csv) contains one row per source
FAO area code. Its
[`source manifest`](../database/area_geography_source.json) records input URLs,
checksums, decisions, limitations, and the generated CSV checksum. The database
loader uses this reviewed file; no geocoding service or network call is needed
when loading or querying the app.

## Which areas can appear in country comparisons?

An area is canonical when its original FAO area code is below 5000 and its M49
code matches the current
[UN Statistics Division country/area registry](https://unstats.un.org/unsd/methodology/m49/overview/).
An explicit exception retains FAOSTAT's separately reported Taiwan series
(area 214 / M49 158), which is not a separate row in the current UN M49 table.
This is a statistical reporting convention, not a sovereignty claim.

The 42 excluded source areas consist of:

- 34 geographic or economic aggregates, including World, Africa, South America,
  and the European Union. Adding these to member-country totals would double
  count the same observations.
- Eight historical or composite reporting areas: Belgium-Luxembourg,
  Czechoslovakia, Ethiopia PDR, Serbia and Montenegro, Sudan (former), USSR,
  Yugoslav SFR, and combined China.

For China, the normalized collection keeps the mainland series (FAO area 41 /
M49 156), and the separate Hong Kong, Macao and Taiwan reporting areas. It
excludes the overlapping combined China series (area 351 / M49 159). The older
six-country QCL view and the separate satellite snapshot retain their original
combined China definition; a comparison must name the collection being used.
The raw observations remain preserved. Exclusion affects the canonical query
collection, not the historical source archive.

A "global top ten" therefore means the top ten among the reviewed current
reporting areas with available records in the requested year. It does not
include World, regional totals, duplicate China aggregates, or historical
states. Missing country/year observations remain absent rather than zero.

## Region grouping

Each canonical reporting area has exactly one UN M49 **macroregion**:

| Code | Region |
| --- | --- |
| 002 | Africa |
| 019 | Americas |
| 142 | Asia |
| 150 | Europe |
| 009 | Oceania |

The Taiwan exception uses the Natural Earth `REGION_UN=Asia` classification.
The app uses one macroregion at a time, rather than adding overlapping continent
and subregion memberships. For example, Brazil belongs to Americas in this
contract, not separate Americas and South America rows. Region labels are
present-day statistical groupings, including when a query covers older years;
this is not a reconstruction of historical political boundaries.

## Hemisphere grouping

Hemisphere is derived uniformly from the full latitude extent of the matching
polygon(s) in **Natural Earth v5.1.0, 1:50 million, Admin-0 map units**:

- `min_lat < 0 < max_lat` -> **Both**.
- Otherwise `min_lat >= 0` -> **Northern**.
- Otherwise -> **Southern**.
- No matching geometry -> **Unknown**, without guessing from a capital or
  centroid.

The final canonical registry contains 152 Northern, 39 Southern and 11 Both
areas. No canonical area lacks a match in the reviewed source, but the contract
and query layer retain the Unknown category for future data changes. Brazil,
Kenya and Colombia are Both; Argentina is Southern; Canada, India and mainland
China are Northern.

**Both is a separate group.** A country's total production is counted once in
that group. The app does not place its whole total into both Northern and
Southern, and does not divide it in half. Country totals cannot reveal how much
was produced on either side of the Equator. A requested two-group comparison
must disclose that it excludes Both and Unknown, or return those extra groups.

This is a useful comparison of groups of reporting areas, not an estimate of
the physical production occurring in each geographic half of the Earth.

Natural Earth's geometries are simplified and follow its
[de facto boundary policy](https://www.naturalearthdata.com/about/disputed-boundaries-policy/).
Small islands can be omitted and reporting boundaries may differ from mapped
boundaries. Latitude numbers are stored to six decimal places for reproducible
classification, not as a claim of that much positional accuracy.

Map units are matched first by `ISO_A3`, then `ISO_A3_EH` for constituent units
such as the UK or Palestine, and finally `UN_A3`. All matched parts are considered
when obtaining minimum and maximum latitude. Metropolitan France uses the
`FRA` map unit; French Guiana and other separately reported overseas areas are
not merged into it. The pinned layer contains 265 map-unit features; using
sovereignty-wide geometry instead would incorrectly mix some separate FAO
reporting areas.

## Verification and rebuilding

Check the bundled CSV without a database or network:

```sh
uv run python scripts/build_geography.py --check-only
```

Expected summary: 244 registry rows, 202 canonical reporting areas, and the
152/39/11 hemisphere split above. The check validates the checksum, unique FAO
codes, permitted labels, macroregion names/codes and latitude classification
rules. The normalized loader also checks source-code coverage before applying
the registry.

Rebuilding is a maintainer operation. Place the following exact inputs under
`artifacts/geography/`, preserving the source hashes in the manifest:

1. `qcl-areas.csv`: the original database's distinct `area_code`,
   `area_code_m49`, `area`, ordered by `area_code`, exported as UTF-8 CSV with a
   header and LF line endings. The source SQL and original dump checksum are in
   the manifest.
2. `un-m49.html`: the official UN M49 overview page, containing the English
   `downloadTableEN` table.
3. `natural-earth-map-units.geojson`: the immutable Natural Earth repository
   URL pinned in the manifest, commit
   `117488dc884bad03366ff727eca013e434615127`.

Then run:

```sh
uv run python scripts/build_geography.py --source-dir artifacts/geography
uv run python scripts/build_geography.py --check-only
```

The second command verifies that the regenerated CSV still matches the reviewed
manifest. If an upstream page or dataset changes, the first command rejects its
checksum instead of silently changing classifications. Review the differences
and update the manifest deliberately when adopting a new source release.

## Sources and attribution

- FAO FAOSTAT QCL, original team snapshot. Source reporting codes and labels are
  used under [FAO's statistical database terms](https://www.fao.org/contact-us/terms/db-terms-of-use/en),
  CC BY 4.0 with the additional FAO terms. The registry is a project adaptation;
  no FAO endorsement is implied.
- United Nations Statistics Division,
  [Standard country or area codes for statistical use (M49)](https://unstats.un.org/unsd/methodology/m49/overview/),
  accessed 2026-11-29. Numerical codes and geographic classifications are used
  for statistical grouping without political or territorial claims.
- Made with Natural Earth. The map data are
  [public domain](https://www.naturalearthdata.com/about/terms-of-use/).

All source documents and exact hashes are recorded in the manifest. Original
downloaded geometry and HTML remain local artifacts; the app ships only the
small derived registry and requires no GIS library.
