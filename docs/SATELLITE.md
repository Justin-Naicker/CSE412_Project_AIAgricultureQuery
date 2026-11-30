# Satellite-derived agricultural land cover

This collection contains eight real, precomputed national area estimates derived
from ESA WorldCover 2021. FAO published these records in its separate FAOSTAT Land
Cover (LC) domain. They are independent of the application's FAOSTAT Crops and
Livestock Products (QCL) statistics and the historical synthetic
`Satellite_Result` demo table.

The supported question is, for example: "What was Kenya's herbaceous-crop
land-cover area from WorldCover in 2021? Give hectares." Select the satellite
collection first. The expected source-backed result is **2,641,030 ha**. A table
comparison of the eight available reporting entities is also supported. This
single-year collection does not produce the app's time-series line chart.

## What these numbers mean

- Product: **Herbaceous crops**, FAOSTAT item 6971.
- Measurement: **Area from WorldCover**, FAOSTAT element 5013.
- Year: **2021** only, based on the WorldCover v200 classification.
- Extent: Argentina, Brazil, Canada, China, Colombia, India, Kenya, Nigeria.
- Original unit: **1000 ha**; the application multiplies by 1000 using exact
  decimal arithmetic and returns **ha**.
- Every selected source record carries **E (Estimated value)**. These are
  classified land-cover estimates, not ground-truth surveys.

This collection does not distinguish maize, wheat, or other individual crops.
Its herbaceous-crop land-cover area is not a crop's harvested area, total
cropland including woody crops, production, or yield. A field harvested more
than once can contribute differently to annual harvested-area statistics.
The application must not infer production or yield from these values or
substitute them for a missing QCL record.

"China" follows the original FAO combined reporting entity (area 351,
M49 `'159`); it is not "China, mainland". This eight-entity collection cannot
answer a global top-ten question. No national area is split into hemispheres.

We include one year deliberately. WorldCover 2020 v100 and 2021 v200 use
different algorithms, so changes between them cannot be attributed solely to
real land-cover change. The app does not offer satellite time trends from this
snapshot. Missing woody-crop estimates are not interpreted as zero.

## Source and reproducibility

[FAO's methodological note](https://files-faostat.fao.org/production/LC/LC_e.pdf)
describes national aggregation of global land-cover maps. Its WorldCover input
is the [ESA WorldCover 10 m 2021 v200 product](https://doi.org/10.5281/zenodo.7254221),
derived from Copernicus Sentinel-1 and Sentinel-2. FAO harmonizes land-cover
classes and publishes national estimates. Our app consumes those published
estimates; it does not download imagery or run a remote-sensing classifier.

The original archive URL is taken from the official
[FAOSTAT bulk catalog](https://bulks-faostat.fao.org/production/datasets_E.json),
LC release **2026-07-17**, accessed **2026-11-29**:

```text
https://bulks-faostat.fao.org/production/Environment_LandCover_E_All_Data_(Normalized).zip
```

The downloaded archive contains 213,582 data rows and is 1,559,466 bytes. Its
SHA-256 is:

```text
c0e248125939841b59bf97051a7caa835a9a4d96f72083e07eda1da4ee9182b9
```

The repository includes only the eight selected, unchanged CSV records in
[`satellite_snapshot.csv`](../database/satellite_snapshot.csv), plus a
[`source manifest`](../database/satellite_source.json). The manifest records
checksums, selection, original product codes, source and terms links, conversion,
attribution, and limitations. Offline loading verifies the snapshot checksum and
all eight entity/code/unit/year/class/flag combinations. Optional download
verification checks both the complete archive checksum and exact equality of
all eight selected rows. If FAO revises the archive, verification fails until a
maintainer explicitly reviews and updates the pinned snapshot and manifest.

## Loading into a fresh project database

Install project dependencies with `uv sync --extra dev`. Use a **new project
database**, preserving the current demo and original team dump. An application
reader must never receive this administrator DSN.

First verify the bundled snapshot without a database or network:

```sh
uv run python scripts/satellite_import.py --check-only
```

Optional: verify it against the public FAO archive:

```sh
uv run python scripts/satellite_import.py --verify-download --check-only
```

Alternatively, pass a previously downloaded original archive using
`--source-zip path/to/archive.zip --check-only`.

Set `CODEX_DB_ADMIN_DSN` privately in the terminal to a local administrator
connection for the fresh project database, then run:

```sh
uv run python scripts/satellite_import.py
```

PowerShell uses the same commands after setting
`$env:CODEX_DB_ADMIN_DSN` instead of an `export` command. No secret should be
committed or put into a screenshot.

The importer creates `satellite_dataset` (source/provenance),
`satellite_observation` (original records), and the read-only query view
`satellite_agricultural`. The latter preserves the six-column app contract:

```text
country | product | measurement | year | value | unit
```

Import and validation run in one transaction. A repeat import verifies the
existing records and reports zero new rows. Different pre-existing satellite
records cause an error instead of an overwrite. The importer does not replace
the historical `Satellite_Result` table or change any QCL table or view.

Grant only the view to the existing restricted app reader, using an
administrator connection in that same fresh database:

```sql
GRANT SELECT ON public.satellite_agricultural TO agricultural_agent;
```

Keep its existing read-only role settings. Do not grant the reader access to
the provenance tables or administrator privileges merely to enable this view.

To expose both QCL and satellite collections, first restore the team QCL data
into that fresh database and complete its restricted-reader setup as described
in the main user guide. In the application's private `.env`, point
`CODEX_DB_DSN` to the **reader connection for that same fresh database**, then set:

```dotenv
CODEX_DB_VIEW=country_agricultural
CODEX_DB_COLLECTIONS=country_agricultural,satellite_agricultural
```

Restart the app with `uv run codex-db --ui`, then choose **Satellite land cover**
in the sidebar. Restarting applies the changed database and collection settings;
changing the selector clears conversation history so follow-up questions do not
silently cross data sources. Keep `CODEX_DB_ADMIN_DSN` separate from the app.

A deployment using only the satellite view can instead set both
`CODEX_DB_VIEW=satellite_agricultural` and
`CODEX_DB_COLLECTIONS=satellite_agricultural` in its private `.env`.

An administrator can independently check both conversion and provenance:

```sql
SELECT country, source_value, source_unit, source_flag,
       source_value * 1000 AS expected_ha
FROM satellite_observation
WHERE country = 'Kenya';

SELECT * FROM satellite_agricultural WHERE country = 'Kenya';
SELECT count(*) FROM satellite_agricultural; -- 8
```

## Attribution and use

FAO. FAOSTAT Land Cover (LC), release 2026-07-17, accessed 2026-11-29.
The eight-row extract and hectare conversion are this project's adaptation.
Data are available under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), complemented by
[FAO's Statistical Database Terms of Use](https://www.fao.org/contact-us/terms/db-terms-of-use/en).
No FAO or ESA endorsement is implied.

Underlying product: Zanaga et al. (2022), *ESA WorldCover 10 m 2021 v200*,
[DOI 10.5281/zenodo.7254221](https://doi.org/10.5281/zenodo.7254221).

Copyright ESA WorldCover project 2021 / Contains modified Copernicus Sentinel
data (2021) processed by ESA WorldCover consortium. See
[ESA's data-access and license information](https://esa-worldcover.org/en/data-access).
