# Real QCL relational data

The new `faostat` schema implements the Phase2 logical country, item, element,
observation, crop, livestock, region and country-region relations using actual
QCL records. The historical synthetic tables in `public` remain unchanged.
The app's new `public.normalized_agricultural` view reads the actual normalized
relations, not the synthetic seed records or the raw staging table directly.

For the complete installation, reader grants and collection configuration, use
[full database setup](DATABASE_UPGRADE.md). This document explains the QCL
migration's data model and integrity checks.

## Fresh database migration

Restore the trusted team dump into a **new project database**, such as
`agriculture_app`, using PostgreSQL 18. Keep the previous demo database and
original dump intact. Set `CODEX_DB_ADMIN_DSN` privately to the new database's
administrator connection, then run:

```sh
uv run python scripts/build_geography.py --check-only
uv run python scripts/normalize_faostat.py
```

The source is the restored `public.faostat_s` staging table. The reviewed
[`area_geography.csv`](../database/area_geography.csv) and its source manifest
must exactly cover the source area's codes, M49 codes and names. Normalization
verifies the registry checksum against that manifest and stores the full
geographic provenance in `faostat.import_manifest`.

The migration rejects known existing local demo/course database names,
inconsistent dimension labels or units, duplicate area/item/element/year keys,
and unsupported source values. It never truncates existing data. A repeated run
verifies source count, geography provenance and exact source/dimension/fact
parity, including product classifications, crop/livestock membership and single
country-region membership, then returns zero inserted records. Extra unused
dimension records also cause refusal. Changed input requires a reviewed
new migration rather than a silent overwrite.

Loading, constraints, source parity checks and manifest insertion occur in one
transaction. A failure rolls back the migration. Query indexes and statistics
are created for product/year rankings and country/product time series.

Grant only the application view to the existing restricted reader:

```sql
GRANT SELECT ON public.normalized_agricultural TO agricultural_agent;
```

Do not grant the app direct access to the raw table or `faostat` base tables.
Configure `CODEX_DB_VIEW=normalized_agricultural`, or include it in the app's
explicit `CODEX_DB_COLLECTIONS` list. An administrator DSN belongs only in the
local migration environment, never the app reader configuration or repository.

## Grain, units and classification

- All **4,209,110** source records are retained in `faostat.observation`, including
  **94,355** missing source values represented by SQL NULL. Original value text,
  year code, flag and note are preserved. NULL never becomes zero.
- The natural key is country code, item code, element code and year. A separate
  generated observation ID preserves the original logical schema's identifier.
- Dimensions contain **244** source areas, **301** products and **14** elements.
  Text labels are unrestricted in length, preserving names longer than the
  original 100-character demo columns.
- Only `Yield` with source unit `kg/ha` converts to `t/ha`, using exact PostgreSQL
  numeric arithmetic. All other units remain unchanged. Identical element names
  can have different source codes and units.
- CPC codes prefixed with F identify aggregate products in this snapshot.
  Individual products with crop-area or crop-yield elements are Crop; products
  with animal stocks, animal counts or animal-yield elements are Livestock.
  Remaining individual processed commodities are explicitly Product. This is
  a reproducible QCL classification, not a newly inferred biological taxonomy.
- The registry selects **202** current, non-overlapping statistical reporting
  areas. It excludes geographic/economic totals, historical composites and the
  composite China record, while keeping China, mainland and separately reported
  Hong Kong, Macao and Taiwan areas. This is not a sovereignty classification.
- Geographic regions are one UN M49 macroregion per area. Hemisphere classes
  follow the reviewed map-unit geometry and keep Both separate; national totals
  are never split into estimated north/south shares. See the geography source
  manifest for boundary simplification and classification limitations.

The new view has **2,952,061** observed numeric records after canonical-area and
nonmissing-value filtering. It exposes the six original app columns plus
`country_code`, `item_code`, `element_code`, `item_type`, `hemisphere`, `region`
and `source_flag`. Original six-country QCL views and real satellite tables
remain separate. The normalized QCL view still contains aggregate products;
queries for individual crops must filter `item_type='Crop'`.

These counts describe the bundled team snapshot and reviewed registry. They are
not promised counts for a different future FAOSTAT release.
