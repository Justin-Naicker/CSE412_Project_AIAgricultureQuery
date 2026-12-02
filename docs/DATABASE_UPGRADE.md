# Full database setup: normalized QCL and satellite land cover

Use this path for the full application. It restores the original team dump,
normalizes its actual QCL records, and adds the small real satellite snapshot.
The earlier six-country demonstration remains available as a separate collection.
No network or GIS library is needed for either data import.

Work in the team checkout containing `database/agriculture_db.dump`. Install
dependencies and the independent official engine first:

```sh
uv sync --extra dev
uv run python scripts/setup_engine.py
```

The model service must be available separately. These steps do not install or
reconfigure a personal Codex app, the model service, or a system database.

## 1. Restore into a fresh database

Use PostgreSQL 18 and a new database named `agriculture_app`. Keep the original
demo, staging data and dump. Do not load over an existing application database.

### macOS/Linux project server

With installed PostgreSQL 18 binaries:

```sh
uv run python scripts/setup_database.py --pg-bin /path/to/postgresql18/bin --dump database/agriculture_db.dump --database agriculture_app
```

The helper uses a project-local server on port 55439 and a private Unix socket.
A fresh installation writes a restricted reader connection to ignored `.env`.
An existing `.env` is retained. If its connection still names an older database,
change only its `dbname` after this new database passes validation, retaining the
private reader password. The helper refuses to reset a pre-existing reader role
when no matching local connection configuration is available.

Set an administrator connection for the two import commands below. For the
default private socket, in a POSIX shell:

```sh
export CODEX_DB_ADMIN_DSN="host='$(pwd)/.runtime/postgres/socket' port=55439 dbname=agriculture_app user=project_admin"
```

If setup used `--socket-dir` or `--port`, use those actual values instead.
Administrator access is for installation only; never put this connection in
`CODEX_DB_DSN` or screenshots.

### Windows or an existing PostgreSQL 18 server

Follow the native tools and password steps in [Windows setup](WINDOWS.md), using
`agriculture_app` in place of `agriculture_db` in `createdb`, `pg_restore`, `psql`
and connection settings. If using the original `agent_permissions.sql`, change
its database-specific `GRANT CONNECT` target to `agriculture_app` before running
it. Preserve its restricted reader role settings.

Set `CODEX_DB_ADMIN_DSN` privately in the terminal to this fresh database's
administrator connection. In PowerShell, environment assignments use
`$env:CODEX_DB_ADMIN_DSN = '...'`. Do not save the administrator connection as the
application reader. The same Python import commands work on all platforms.

## 2. Import the reviewed data

```sh
uv run python scripts/build_geography.py --check-only
uv run python scripts/normalize_faostat.py
uv run python scripts/satellite_import.py
```

Normalization copies and verifies 4.2 million records and can take several
minutes. Its installation-only statement timeout defaults to **1800 seconds
(30 minutes per SQL statement)**, rather than the old 180-second limit that
canceled the import on a tested Windows PC. This does not change the app's
10-second read-query limit. On slower machines, use:

```sh
uv run python scripts/normalize_faostat.py --statement-timeout-seconds 3600
```

Stop if any import command fails; do not grant a missing view or switch the app
to an incomplete database. A failed normalization transaction rolls back. Keep
the restored database and rerun the normalizer; do not recreate it or restore
the original dump over it. An identical completed import is also safe to rerun.

The normalizer protects known existing demonstration/course database names. It
uses a new `faostat` schema with country, region, country-region, item, crop,
livestock, element and observation relations. The historical synthetic `public`
tables and old views remain intact. It verifies source grain, dimension mappings,
units, all source/fact values, original flags/notes and the reviewed geography
checksum. Changes to a previously imported source are rejected for review.

The two importers are repeatable: an identical repeat reports zero inserted
facts rather than duplicating records. They refuse conflicting existing data.
Source flags and missing QCL values remain preserved; query views omit missing
numeric values instead of turning them into zero.

Normalization also builds `public.normalized_agricultural_metadata`, a small
materialized label catalogue with exact counts and year bounds from the global
view. The app reads this catalogue instead of aggregating 2.95 million rows on
each question. Catalogue construction uses the installation timeout; model
queries retain their 10-second limit. It is refreshed on repeated normalization.

Expected counts for this pinned snapshot:

| Relation or registry | Rows |
| --- | ---: |
| `public.faostat_s` | 4,209,110 |
| `faostat.observation` | 4,209,110 |
| Missing numeric observations preserved in `faostat.observation` | 94,355 |
| `faostat.country` (all source areas, including excluded records) | 244 |
| Canonical current reporting areas | 202 |
| `faostat.item` | 301 |
| `faostat.element` | 14 |
| `public.normalized_agricultural` | 2,952,061 |
| `public.country_agricultural` (original six-country collection) | 150,781 |
| `public.satellite_agricultural` | 8 |

See [geographic policy](GEOGRAPHY.md) for current reporting areas, one macroregion
per area and whole-area Northern/Southern/Both grouping. See
[satellite provenance](SATELLITE.md) for the distinct WorldCover metric. Neither
view uses synthetic values as a fallback.

## 3. Grant the views and select collections

Using an administrator in the same fresh database, grant only the required
read views to the existing restricted application reader:

```sql
GRANT CONNECT ON DATABASE agriculture_app TO agricultural_agent;
GRANT USAGE ON SCHEMA public TO agricultural_agent;
GRANT SELECT ON public.normalized_agricultural,
                public.normalized_agricultural_metadata,
                public.satellite_agricultural,
                public.country_agricultural TO agricultural_agent;
```

Keep the reader's `default_transaction_read_only=on` and 10-second statement
timeout. Do not grant access to `faostat` base tables or `faostat_s`. The view
owner supplies the base-table access needed for the read views.

In private `.env`, retain the reader password and model settings, set its reader
connection's `dbname=agriculture_app`, then configure:

```dotenv
CODEX_DB_VIEW=normalized_agricultural
CODEX_DB_COLLECTIONS=normalized_agricultural,satellite_agricultural,country_agricultural
```

Unset the temporary administrator environment value after installation. Restart
the interface:

```sh
uv run codex-db --ui
```

The sidebar opens on **Global reporting areas**. Switching sources clears the
conversation. The original collection retains composite China; the normalized
collection uses mainland and separate reporting areas. The satellite collection
follows its own original FAO reporting definitions. Always name the collection
when comparing results.

### Repair an earlier Windows 180-second import failure

If `agriculture_app` already contains the restored dump (and possibly satellite
data), keep it. Update to the code containing the timeout fix. In PowerShell,
set `CODEX_DB_ADMIN_DSN` privately to the administrator connection for
**agriculture_app**, as in step 1. Then run:

```powershell
uv run python scripts/normalize_faostat.py --statement-timeout-seconds 3600
if ($LASTEXITCODE -ne 0) { throw 'Normalization failed; stop here.' }
Remove-Item Env:CODEX_DB_ADMIN_DSN
$pgBin = 'C:\Program Files\PostgreSQL\18\bin'
& "$pgBin\psql.exe" -h 127.0.0.1 -p 5432 -U postgres -W -d agriculture_app -v ON_ERROR_STOP=1 -c 'GRANT CONNECT ON DATABASE agriculture_app TO agricultural_agent; GRANT USAGE ON SCHEMA public TO agricultural_agent; GRANT SELECT ON public.normalized_agricultural, public.normalized_agricultural_metadata, public.country_agricultural TO agricultural_agent;'
if ($LASTEXITCODE -ne 0) { throw 'Reader grants failed; stop here.' }
& "$pgBin\psql.exe" -h 127.0.0.1 -p 5432 -U agricultural_agent -W -d agriculture_app -v ON_ERROR_STOP=1 -c 'SELECT count(*) AS global_rows, count(DISTINCT country) AS reporting_areas FROM public.normalized_agricultural;'
if ($LASTEXITCODE -ne 0) { throw 'Reader verification failed; stop here.' }
```

Expected: **2,952,061 rows and 202 reporting areas**. Use the actual PostgreSQL
path, port and role names if different. Grant/test the satellite view separately
as above if it has not already been installed. In private `.env`, keep the
reader password and model settings, change only the reader connection's database
to `agriculture_app`, and set the collection variables shown above. Restart the
app, select **Global reporting areas**, and try the top-ten wheat example.
Leaving the reader connection on `agriculture_db` will still query the original
six-country-only database even after the new import succeeds.

### Repair Global search_metadata timeouts after a successful import

If Global is installed but every label search times out, update the application
code and build its small catalogue. Keep the current database and observations;
this repair does not repeat the 4.2-million-row import. Set `CODEX_DB_ADMIN_DSN`
privately to the owner/admin connection for the **same database used by the app**
(normally `agriculture_app`), then run in PowerShell:

```powershell
uv run python scripts/refresh_metadata.py --statement-timeout-seconds 3600
if ($LASTEXITCODE -ne 0) { throw 'Catalogue refresh failed; stop here.' }
Remove-Item Env:CODEX_DB_ADMIN_DSN
$pgBin = 'C:\Program Files\PostgreSQL\18\bin'
& "$pgBin\psql.exe" -h 127.0.0.1 -p 5432 -U postgres -W -d agriculture_app -v ON_ERROR_STOP=1 -c 'GRANT SELECT ON public.normalized_agricultural_metadata TO agricultural_agent;'
if ($LASTEXITCODE -ne 0) { throw 'Catalogue grant failed; stop here.' }
& "$pgBin\psql.exe" -h 127.0.0.1 -p 5432 -U agricultural_agent -W -d agriculture_app -v ON_ERROR_STOP=1 -c 'SELECT records, first_year, last_year FROM public.normalized_agricultural_metadata WHERE grouping = 15;'
if ($LASTEXITCODE -ne 0) { throw 'Reader verification failed; stop here.' }
```

Expected summary: **2,952,061 records, 1961-2024**. Use the actual port/database/
reader role and PostgreSQL path if different. Restart the app and retry
`Show maize yield in Kenya from 2018 through 2022, with year, value and unit.`
Missing/unreadable catalogues now report this setup step instead of retrying a
full scan. The metadata-first SQL gate remains enforced. The model cannot
refresh the catalogue or access raw tables.

The application uses a fixed, read-only snapshot. If an administrator later
changes the global observations or labels, rerun the catalogue refresh before
reopening the app. Refresh is transactional; on failure the previous catalogue
is preserved. The same script works in a POSIX shell with its environment syntax.

## 4. Verify and package

Try global wheat production top ten in 2021, Nigeria's recorded crop harvested-area
share, Colombia's coffee yield, a regional/hemisphere production grouping, and
the satellite Kenya example. Inspect units, selected years and actual SQL.
[Query coverage](QUERY_COVERAGE.md) describes independent source references and
the semantic limitations that a numerical comparison alone cannot establish.

Run `uv run pytest -q` for automated checks. Real database tests require their
documented test connections; a skipped live test is not an acceptance pass.
The raw-reference evaluator uses a separate authorized connection and never
passes that access to the model. A full Windows run still needs the actual-machine
checklist in the Windows guide.

For submission, the original dump plus these pinned offline CSV/JSON/SQL/import
files reconstruct the full database. Alternatively export the verified fresh
database as a separate PostgreSQL 18 custom-format dump, then test restoring it
to another empty database with `--no-owner --no-privileges --exit-on-error`.
Keep the original dump and private credentials out of accidental replacements;
dump exports do not include role passwords. Include the matching code revision
and these instructions with whichever database artifact is submitted.
