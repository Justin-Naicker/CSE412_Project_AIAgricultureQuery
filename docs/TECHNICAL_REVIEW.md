# Agriculture Query Technical Review

Application version 0.1.0. Review baseline: November 29, 2026. This document is
for teammates reviewing the implementation, data contract, integration boundaries,
and evidence. End-user instructions are in the [User Guide](USER_GUIDE.md).

## 1. Scope and design decisions

The application translates an English agricultural question into model-selected
database tool calls. PostgreSQL supplies the facts; Python controls execution and
attaches original rows to the returned result. A Streamlit interface calls the
same Python API used by the terminal client.

The implementation deliberately uses one Python application, one unmodified
official Codex CLI, and a local STDIO MCP server. It does not require a separate
HTTP application server, a custom Codex fork, a vector database, or a frontend
build toolchain. This keeps installation and interface integration small while
preserving an inspectable SQL path.

The original collection is the real FAOSTAT six-country view. Full setup adds
actual normalized QCL relations and a reviewed 202-reporting-area collection,
including global rankings, crop shares and geographic grouping. An optional separate
collection exposes actual satellite-derived WorldCover 2021 herbaceous-crop
land-cover statistics for eight FAO reporting areas; see [source and import details](SATELLITE.md).
It does not classify new images or measure named-crop production/yield/harvested
area. Forecasting and unrestricted database writes remain outside the implemented
scope. The global leaderboard uses reviewed current reporting areas rather than
a sovereignty classification. These limits matter when comparing the app with
the original proposal and the final-phase 6-point alignment criterion.

## 2. Architecture and request lifecycle

```mermaid
sequenceDiagram
    participant U as User
    participant S as Streamlit or terminal
    participant A as Python DatabaseAgent
    participant C as Isolated official Codex CLI
    participant L as Configured model endpoint
    participant T as Python STDIO MCP tools
    participant P as PostgreSQL reader
    U->>S: Natural-language question
    S->>A: ask(question, history)
    A->>A: Validate input and acquire checkout lock
    A->>C: Explicit binary, temporary home, clean environment
    C->>L: Instructions, question, tool definitions
    L-->>C: Tool calls
    C->>T: Schema and metadata discovery
    T->>P: Read-only queries
    P-->>T: Actual labels, scope and rows
    C->>T: execute_sql then verify_result(result_id)
    T-->>C: Original result and verification
    C-->>A: JSONL events and final message
    A->>A: Match Python audit evidence and result ID
    A-->>S: Status, answer, original rows, warnings, trace
    S-->>U: Answer, table, suitable chart, SQL evidence
```

1. `ask()` accepts 1-4,000 characters and attempts a nonblocking file lock in this
   checkout. A concurrent request receives an error rather than starting another
   model run.
2. Python creates a private temporary request directory under `.runtime/`, with
   separate Codex home, workspace, instructions, configuration, and tool audit file.
3. The wrapper resolves an explicit project-local CLI binary and verifies
   `codex-cli 0.172.0`. It does not call a global `codex` command.
4. Up to 16 recent history messages are passed, each capped at 1,500 characters.
   The current question and history are identified as request data.
5. Codex starts the configured STDIO server. The model must discover schema and
   metadata before generated SQL can run; the MCP dispatcher enforces that gate.
6. Tool calls write Python-owned JSONL audit entries. SQL results also enter a
   private in-memory registry under a UUID result ID.
7. Python parses the CLI's final message and checks the audit. For data answers,
   only the latest SQL execution can supply the result, with a subsequent matching
   verification. Temporary request state is removed after completion.

The progress callback reports broad execution stages. It is not a stream of the
model's private reasoning or a separate query execution engine.

## 3. Source map

| Path | Responsibility |
| --- | --- |
| [`src/codex_db/agent.py`](../src/codex_db/agent.py) | Public API, prompt/history bounds, subprocess lifecycle, final-message handling, evidence checks. |
| [`src/codex_db/runtime.py`](../src/codex_db/runtime.py) | CLI version/path checks, environment allowlist, isolated TOML configuration, four-tool allowlist. |
| [`src/codex_db/mcp_server.py`](../src/codex_db/mcp_server.py) | STDIO tool registration, discovery gate, call budget, Python audit log. |
| [`src/codex_db/database.py`](../src/codex_db/database.py) | Reader connections, schema/metadata queries, bounded fetching, result registry and verification. |
| [`src/codex_db/sql_guard.py`](../src/codex_db/sql_guard.py) | PostgreSQL SQLGlot AST validation and physical source/function/type restrictions. |
| [`src/codex_db/contracts.py`](../src/codex_db/contracts.py) | `AskResult` shape and standard error result. |
| [`src/codex_db/cli.py`](../src/codex_db/cli.py) | `codex-db` question and UI entry points. |
| [`frontend/app.py`](../frontend/app.py) | Thin Streamlit chat, history, submission state, result rendering, chart conditions and evidence display. |
| [`scripts/`](../scripts/) | Pinned engine setup, isolated PostgreSQL restore, explicit live evaluation. |
| [`tests/`](../tests/) | SQL/DB, runtime, grounding, UI and evaluator checks; 20 golden cases. |
| [`database/`](https://github.com/Justin-Naicker/CSE412_Project_AIAgricultureQuery/tree/8a611114dc6b98d0ebdaf967ad9c9a751e4d4055/database) | Team schema, seed, permissions, view definitions and restorable dump. |

## 4. Database contract and provenance

### Real-data path

```text
faostat_s (14 raw text columns)
  -> agricultural_data (typed and filtered real observations)
      -> country_agricultural (join to country.country_name; six countries)
  -> faostat country/item/element/observation relations (all source records)
      -> normalized_agricultural (current canonical reporting areas, numeric values)
FAO LC pinned source extract
  -> satellite_dataset / satellite_observation
      -> satellite_agricultural (eight WorldCover 2021 estimates)
```

The supplied snapshot was independently restored and checked:

| Object | Rows | Meaning |
| --- | ---: | --- |
| `public.faostat_s` | 4,209,110 | Raw FAOSTAT Crops and Livestock Products records. |
| `public.agricultural_data` | 4,114,755 | Four-digit years and numeric values accepted by the view filters. Includes geographic aggregates. |
| `public.country_agricultural` | 150,781 | Records matching Argentina, Brazil, Canada, China, India and Kenya in `country`. |
| `faostat.observation` | 4,209,110 | All original records, including 94,355 NULL source values and original flags/notes/text. |
| `public.normalized_agricultural` | 2,952,061 | Observed numeric records for the 202 reviewed current reporting areas. |
| `public.satellite_agricultural` | 8 | Estimated herbaceous-crop land-cover area, WorldCover 2021, hectares. |

The app's shared six-column core contract is:

| Column | Application type | Meaning |
| --- | --- | --- |
| `country` | text | Source area label; in the default view, one of the six supported countries. |
| `product` | text | Exact FAOSTAT item label, for example `Maize (corn)`, `Wheat`, `Rice`, `Coffee, green`. |
| `measurement` | text | Element such as `Production`, `Area harvested`, `Yield`, or a livestock measure. |
| `year` | integer | Observation year. Snapshot-wide coverage is 1961-2024. |
| `value` | numeric | Parsed source quantity, with the view's yield normalization applied. |
| `unit` | text | Unit for this particular observation. |

The view accepts years matching `^[0-9]{4}$` and values matching
`^-?[0-9]+([.][0-9]+)?$`. This excludes blank, nonnumeric, and scientific-notation
strings; the row-count difference is not evidence of an importer losing rows.
For `Yield` with source unit `kg/ha`, the view divides the numeric value by 1,000
and exposes `t/ha`. Do not convert that yield a second time. Other units pass
through, including livestock units such as `An`, `1000 An`, and `No`.

The six-column views omit the raw FAOSTAT flag and note fields. Answers therefore
do not expose per-observation estimate/status flags or notes. Snapshot-wide or
per-label year ranges do not prove that every country/product combination has
every requested year.

The normalized view extends that core with `country_code`, `item_code`,
`element_code`, `item_type`, `hemisphere`, `region`, and `source_flag`. Facts retain
all raw notes/text and NULL values; the public query view filters missing numeric
values. The schema tool validates the selected view's full column order. See
[normalization](NORMALIZATION.md) for grain and unit checks, and
[geographic provenance](GEOGRAPHY.md) for canonical areas and grouping limits.

### Relationship to the Phase 2 schema

The database also retains the nine normalized tables: `country`, `country_region`,
`crop`, `element`, `item`, `livestock`, `observation`, `region`, and
`satellite_result`. Their DDL and foreign keys remain in
[`database/schema.sql`](https://github.com/Justin-Naicker/CSE412_Project_AIAgricultureQuery/blob/8a611114dc6b98d0ebdaf967ad9c9a751e4d4055/database/schema.sql). `crop` and `livestock` reference
`item`; observations reference country/item/element; country-region implements
membership; satellite results reference country/item.

The earlier seed contains synthetic observations and placeholder satellite data.
The running agent does **not** query those tables as a fallback for missing real
records. The original view uses the public `country` dimension for its six-country
subset. The full release instead populates analogous real relations under the
`faostat` schema; its query view joins actual country/item/element/fact records.
Crop/livestock subtypes and a single country-region membership are populated and
validated. Source satellite classes use separate provenance/observation tables
because their classifications and measurement meaning differ from QCL products.

The original reader grants cover `agricultural_data`, `country_agricultural`, and
the duplicate `country_agricultural_data` view. Full setup additionally grants
the normalized and satellite views plus read access to the small global metadata
catalogue. The reader cannot refresh it. The app's SQL allowlist recognizes
`country_agricultural`, `agricultural_data`, `normalized_agricultural`, and
`satellite_agricultural`, and permits only the selected view in each query.
Richer legacy `faostat_*observations` views and raw tables
are not part of the reader contract.

## 5. Public API and frontend integration

Install the project and configure `.env`, then call:

```python
from codex_db.agent import DatabaseAgent

agent = DatabaseAgent.from_env()
result = agent.ask(
    "What was Brazil's corn production in 2020? Include the unit.",
    history=[],
    on_progress=lambda stage: print(stage),
)
```

`history` is a list of `{"role": "user" | "assistant", "content": "..."}` messages.
The UI retains eight exchanges and passes a bounded history. There is no durable
conversation store, user account system, or shared multiuser memory.

The **Model setup** panel supplies an optional session-specific `ModelSettings`
override to `DatabaseAgent.from_env(..., model_settings=...)`. It keeps the same
`ask()` result and four-tool contract. **Model provider** offers **DeepSeek API**,
**Local Ollama** and **Other Responses API**. DeepSeek and Ollama have presets;
other Responses-compatible endpoints require explicit configuration and their
own compatibility validation. Applying settings changes only that Streamlit
session. It does not mutate `os.environ`, edit `.env`, replace the project engine
or alter the database reader connection. Model changes clear the conversation
so a different provider does not inherit an earlier session's analysis silently.

**Apply session settings** makes no API request. The panel's explicit
**Run model + database test** uses the real `ask()` path and can
incur provider charges. It is not an automatic background health poll or a loop
of requests. Applying a configuration alone makes no API request. The UI reports
safe status information instead of raw connection/provider exceptions.

The completed model-onboarding revision passed **218 automated checks with no
skips**, including the configured live database checks. Session tests cover
unchanged deployment files/environment, two isolated browser sessions, hidden
and cleared password input, exact-endpoint key retention, local key removal,
reset behavior, verified test evidence and redacted failures. A real browser
session applied DeepSeek settings and explicitly ran the model/database test;
the actual four-tool query passed. No key was typed into or captured in the
documentation screenshot: the password field remained empty while the existing
private deployment key was retained for its matching endpoint.

The return contract is:

```json
{
  "status": "ok",
  "answer": "Brazil's maize production in 2020 was 103,990,935 t.",
  "data": [
    {
      "country": "Brazil",
      "product": "Maize (corn)",
      "measurement": "Production",
      "year": 2020,
      "value": 103990935,
      "unit": "t"
    }
  ],
  "warnings": [],
  "trace": []
}
```

This is a shape illustration with a real verified value; `trace` is abbreviated
here. An actual successful data request includes the Python tool evidence.

| Status | Consumer behavior |
| --- | --- |
| `ok` | Show the answer, original rows, units, warnings and available evidence. |
| `no_data` | Show the absence of matching records; do not substitute zero or forecast values. A real empty SQL result must have been verified. |
| `needs_clarification` | Ask the user to refine the question. No factual result table is attached. |
| `error` | Show the safe error message and allow correction/retry; do not display an unverified data table. |

The UI disables controls before synchronous inference via a queued submission
and rerun, then restores them when the request completes. The checkout-wide
file lock provides a second concurrency boundary across UI/terminal callers.
There is no cross-checkout or model-server-wide scheduler.

A line chart is rendered only when rows contain usable `year`, `value`, and
`unit`, with multiple years, one unit, at most one measurement if present, at
most eight country/product series, and no duplicate year/series grain. Missing
or ambiguous chart layouts remain tables. The UI exposes table CSV download
and an expandable allowlisted tool trace, not raw model events.

## 6. Four tool contracts

### `get_database_schema()`

Reads the selected view with `LIMIT 0`, checks the exact six column names/order,
and returns column meanings, scope, source, row limit, timeout and unit guidance.
It does not enumerate arbitrary database objects. The code checks names, not a
full SQL type-OID contract; types are established by the supplied view DDL.

### `search_metadata(keywords: str)`

Accepts up to 1,000 characters. It discovers actual country/product/measurement/
unit labels, record counts and year bounds. Global reads the small
`public.normalized_agricultural_metadata` materialized catalogue, built with
grouping sets from the selected global view during normalization. Existing
installations can build it with `scripts/refresh_metadata.py` and grant SELECT
to the reader. This avoids aggregating 2.95 million joined rows on every request,
which exceeded the 10-second limit on a teammate's machine. Missing, unpopulated
or unreadable catalogues give an actionable setup error; the tool does not fall
back to that expensive scan or bypass metadata-first SQL gating.

Small and legacy collections still scan their selected view. All collections
cache metadata only in the request-local `DatabaseTools` instance. Administrative
data changes require a catalogue refresh before reopening the app; the fixed
snapshot is read-only through this application. The catalogue contains labels,
counts and year bounds, not raw observations. Model-generated SQL remains limited
to the selected data view and cannot read or refresh the metadata relation.

Matching is token/substring based, with small alias suggestions including
corn -> maize and cows -> cattle. Each returned dimension is capped at 30 labels;
the internal catalogue is bounded at 2,000 rows. This is not embedding search or
a general agricultural ontology. For example, `Maize (corn)` and
`Green corn (maize)` are distinct labels the model must distinguish.

### `execute_sql(query: str)`

Parses and validates one SELECT statement, runs it through a reader connection,
fetches at most the limit plus one row, and returns:

```text
result_id, columns, rows, row_count, truncated, sql, source, scope, warnings
```

The stored result is a deep copy keyed by a UUID, not a model-supplied table.
Duplicate column names are rejected. Each instance retains at most 50 results.
Errors return a safe `error` message and no result ID. Decimal values serialize
as integers when integral and otherwise as floats, so clients must not assume
arbitrary-precision decimal arithmetic in JSON.

### `verify_result(result_id: str, expectations: dict | None)`

Looks up original stored rows. Supported expectation keys are `nonempty`,
`unit`, `units`, `year`, `start_year`, `end_year`, and `expected_years`.
For example:

```python
checks = tools.verify_result(result_id, {
    "unit": "t/ha",
    "expected_years": [2018, 2019, 2020, 2021, 2022],
    "nonempty": True,
})
```

The return includes `passed`, `verified`, `checks`, units, years, missing years,
failures and warnings. Unknown IDs, truncation and unmet expectations fail.
Mixed units warn; they do not universally fail unless expectations require
otherwise. Year coverage is checked across returned rows, not separately for
every country/product series. With no expectations, passing establishes stored
result integrity/completeness, not all requested semantics. Independent reference
SQL remains necessary for correctness evaluation.

Each Python audit event has `{tool, arguments, result, duration_ms}`. Discovery
must succeed before SQL dispatch. Calls beyond 16 return a budget error; they
do not terminate the model process immediately, which remains subject to the
request timeout.

## 7. Evidence checks and local-model output handling

For `ok` and `no_data`, the wrapper requires all of the following:

1. Successful schema and metadata discovery before SQL.
2. A nonempty result ID referring to the latest actual execution, not an older
   query or an invented model ID.
3. A subsequent matching `verify_result` with `passed=true` and no error.
4. A list of original rows with no truncation.
5. A status consistent with row emptiness: `ok` has rows; `no_data` has none.

Every later SQL execution clears earlier verification eligibility. A later failed
verification for the same selected ID revokes an earlier passing check. Model-
provided `data` is never used as the authoritative table.

The tested local provider sometimes returns prose despite JSON instructions.
The wrapper handles this conservatively:

- Prose after a verified latest query becomes a Python-generated count/no-data
  summary and the original table. Unsupported numbers from that prose are discarded.
- Nonempty prose, or an invalid final object shape/status, after successful
  schema/metadata discovery with **no SQL execution** can become a generic
  clarification without factual rows. This is a conservative fallback, not a
  semantic classifier proving that every such question was ambiguous.
- Failed discovery, missing evidence, unverified/truncated data, or inconsistent
  status returns an error. Valid JSON `error`/`needs_clarification` responses do
  not require a data result ID.

Domain instructions are repeated in model input because local handling of the
Responses instructions field varied. An attempted `--output-schema` constraint
during the tool phase prevented tool calls on this provider and is not used.
The official engine remains unmodified.

## 8. Execution limits, security and privacy boundaries

| Control | Current default or rule |
| --- | --- |
| CLI | Official `@openai/codex` 0.172.0, exact version check and project-local binary resolution. |
| Configuration/state | Private temporary request home/workspace; separate Codex home/SQLite/file credential store; no personal CLI state copied. |
| Environment | Allowlist preserves HOME/USER/temp/locale/system-root values, sets project Codex homes and a minimal PATH. Personal provider keys, app sockets and routes are excluded. |
| Optional authentication | Only an explicitly configured `CODEX_DB_MODEL_API_KEY` is passed for model bearer authentication. |
| Model tools | Four named agriculture MCP tools plus read-only MCP resource discovery; no shell, editing, browser, apps or subagent tools exposed in the recorded request. |
| MCP approval | Only the configured local agriculture server is approved; its tools carry read-only annotations. These annotations are hints, not the SQL security boundary. |
| Database role | Dedicated reader grants; app rejects superuser and BYPASSRLS roles. |
| Database transaction | Explicit READ ONLY, local statement timeout, fixed `pg_catalog, public` search path, 5-second connection timeout. |
| SQL time / result bound | 10 seconds per statement, 200 returned rows by default. |
| Model request | 240-second subprocess timeout by default; 180-second provider stream-idle setting; no configured provider request/stream retries. |
| MCP timing / call budget | 30-second startup and per-tool settings; up to 16 dispatched calls. |
| SQL syntax bounds | At most 20,000 characters, 600 AST nodes, four joins, eight CTEs and nesting depth 50; cast size/precision at most 1,000. |

The SQL guard accepts single SELECT/set queries and safe nonrecursive SELECT CTEs.
It walks query scopes to identify physical sources, including shadowed CTE names.
Only the selected public view is allowed. Writes, data-modifying CTEs, SELECT INTO,
row locks, external/table-function sources, unsafe casts, schema-qualified function
calls, explicit PostgreSQL `OPERATOR(...)`, and string concatenation are rejected.
Functions and cast types must appear in the small static allowlists in
[`sql_guard.py`](../src/codex_db/sql_guard.py). A row limit alone does not make
an expensive query cheap; statement timeout and AST bounds provide other limits.

This is state/configuration isolation, **not an OS sandbox or a promise that other
processes under the same OS account cannot read local files**. The MCP process has
the reader DSN, and the temporary CLI configuration also contains it. Disabling
unnecessary model tools reduces the exposed surface; the project still trusts its
Python runtime, official engine, database server and configured model endpoint.

The model endpoint receives the question, bounded history and returned tool data.
An external endpoint therefore changes where those data are sent. Select and
authorize it deliberately. This project does not inherit a personal
`OPENAI_API_KEY` or personal Codex login. In-memory UI results and tool traces
persist for the current browser session; private `.env`, `.runtime/` and generated
`artifacts/` are excluded from Git. Optional diagnostics save non-reasoning CLI
events locally and can contain questions/results; keep them private.

Session model settings carry any API key in server-side Streamlit session memory.
The password widget starts blank rather than exposing the deployment's existing
key. Blank input can reuse a configured key only for the same endpoint; changing
endpoint does not forward that credential automatically. Local Ollama settings
drop cloud credentials. ModelSettings suppresses the key in its representation,
but this is not an OS secret vault or a multiuser authentication boundary.
Operators should configure keys before recording and collapse the panel.
**Reset session settings** drops the override, key input, test status and chat,
then returns to deployment settings; it does not delete an
existing `.env` key or revoke it at the provider.

## 9. Setup and operations

Follow the [User Guide startup steps](USER_GUIDE.md#2-start-the-application).
[`setup_engine.py`](../scripts/setup_engine.py) uses project-scoped npm installation
with lifecycle scripts disabled. It installs no global command or desktop app.
The model service and weights remain separate prerequisites.
On Windows the installer invokes `node.exe` with npm's `npm-cli.js` directly,
and the resolver selects the project-local `codex.exe`. Child processes receive
a system-only Windows PATH, not a personal Codex PATH. Timeout cleanup targets
the request PID and descendants using `taskkill /T /F`; failed utility execution
or an already-exited parent can prevent complete descendant cleanup. See the
[Windows operator checklist](WINDOWS.md). Tests of Windows branches on macOS do
not establish a complete Windows installation.

The [satellite import](SATELLITE.md) is optional and uses a small attributed
source snapshot. Its own tables retain original units, flags and provenance;
`satellite_agricultural` exposes the same six-column query contract with areas
converted from source 1000 ha to ha. It never reads the synthetic `satellite_result`.
Configure `CODEX_DB_COLLECTIONS` to expose installed collections in the sidebar.
Changing collection clears history and subsequent requests use only that view;
the SQL guard prevents cross-collection joins. Schema, metadata, result evidence
and UI captions all identify the selected source. One-year satellite results do
not produce a time-series chart.

[`setup_database.py`](../scripts/setup_database.py) requires supplied PostgreSQL
18 executables and a trusted dump. It initializes `.runtime/postgres/data`, uses
an owner-only Unix socket and loopback port 55439, checks the actual data directory,
and restores into an empty database with `--no-owner --no-privileges
--exit-on-error --single-transaction`. Existing project tables are retained rather
than replaced. It provisions a reader and a random password in `.env` mode 0600.
An existing configured reader connection is retained; inspect it deliberately
when switching between an existing server and the new project instance.

The helper is for macOS/Linux and refuses default port 5432. If the Unix socket
path would exceed the platform limit, pass a short private directory:

```sh
uv run python scripts/setup_database.py --pg-bin /path/to/postgresql18/bin --dump database/agriculture_db.dump --socket-dir /short/private/socket
```

The socket directory must be owned by the current user with no group/other access;
an unsafe existing directory is rejected rather than chmodded. Local socket admin
authentication is trust-based, so directory privacy matters. Loopback TCP uses
password authentication. Use only a dump from a trusted team source: this is a
restore helper, not a hostile-dump sanitizer.

Stop/restart only this project's server using the matching PostgreSQL binaries:

```sh
/path/to/postgresql18/bin/pg_ctl -D .runtime/postgres/data stop
uv run python scripts/setup_database.py --pg-bin /path/to/postgresql18/bin --dump database/agriculture_db.dump
```

If setup originally used `--socket-dir` or a different `--port`, supply the same
options when restarting. Stopping the Streamlit terminal does not stop PostgreSQL
or a separately managed model service.

### Configuration reference

Environment values take precedence over this checkout's `.env`. The agent
factory and page read these values without copying private deployment settings
into `os.environ`. An explicit shell value can still override an edited `.env`;
restart with the intended shell settings when changing persistent configuration.

Within the browser, an applied session model override takes precedence over
those model defaults until reset. Database and collection settings still come
from the deployment configuration. The alternative terminal command
`uv run python scripts/configure_deepseek.py` persists DeepSeek model settings
in ignored `.env` with hidden key entry; unlike the page panel, it deliberately
survives browser sessions. Neither path edits a personal `~/.codex` home or
requires DeepSeek's global Codex configuration script.

| Variable | Default / purpose |
| --- | --- |
| `CODEX_DB_DSN` | Required dedicated PostgreSQL reader connection. Never admin. |
| `CODEX_DB_ROOT` | Current working directory; location of `.env`, `.runtime/` and project engine. Launch from the repository root. |
| `CODEX_DB_VIEW` | `country_agricultural`; alternative `agricultural_data` includes aggregates; optional `satellite_agricultural` requires its snapshot import. |
| `CODEX_DB_COLLECTIONS` | Optional comma-separated installed view names exposed in the UI; defaults to `CODEX_DB_VIEW`. |
| `CODEX_DB_MODEL` | `qwen3.6:35b-a3b-q8_0`. |
| `CODEX_DB_MODEL_URL` | `http://127.0.0.1:11434/v1`; Responses-compatible endpoint base URL. |
| `CODEX_DB_MODEL_API_KEY` | Optional project-specific bearer key; no implicit personal credentials. |
| `CODEX_DB_REQUEST_TIMEOUT` | `240` seconds for the model subprocess. |
| `CODEX_DB_BINARY` | Optional explicit binary, still required to resolve inside this project's engine and match the pin. |
| `CODEX_DB_DIAGNOSTICS` | `1` writes local non-reasoning runtime events under `artifacts/`. |
| `CODEX_DB_TEST_DSN` | Opt-in live reader tests/reference query connection. |
| `CODEX_DB_TEST_ADMIN_DSN` | Opt-in isolated-admin rejection test; never model execution credentials. |
| `CODEX_DB_TEST_SATELLITE_DSN` | Opt-in reader tests against the real satellite snapshot. |
| `CODEX_DB_TEST_NORMALIZED_DSN` | Opt-in reader tests for the normalized collection and base-table denials. |
| `CODEX_DB_NORMALIZATION_TEST_DSN` | Disposable normalized-database administrator for rollback-based source/classification tampering tests. |
| `CODEX_DB_SATELLITE_TEST_ADMIN_DSN` | Disposable database administrator for transactional satellite import tests. |
| `CODEX_DB_REFERENCE_DSN` | Authorized read-only source-reference connection for the next-stage checker; never passed to model tools. |

## 10. Verification and reproduction evidence

### Repeat checks

```sh
uv sync --extra dev
uv run pytest -q
uv run ruff check src scripts frontend tests
uv run ruff format --check src scripts frontend tests
uv run python scripts/evaluate.py --live --output artifacts/evaluation.json
```

Without explicit test DSNs, live DB tests skip; a normal `pytest` invocation must
not be described as having run those skipped checks. Use a dedicated reader for
`CODEX_DB_TEST_DSN` and only an isolated project administrator for the rejection
test. The evaluator loads root `.env` and is opt-in because it performs real model
calls. Its reference queries use a separate read-only connection with a 15-second
timeout. Match the model and reference data scopes when evaluating.

The 20 project cases comprise five lookups, four rankings, four trends, four
comparisons, and three missing-data/clarification cases. They compare original
returned values, units and requested ordering against independent reference SQL
and check tool evidence; they do not compare exact natural-language wording.
Numeric comparison uses a small absolute/relative tolerance. Clarification checks
are less comprehensive semantically and still need human review. These cases
are project acceptance tests, not an instructor-supplied grader suite.

### Recorded results at this baseline

| Evidence | Observed result and interpretation |
| --- | --- |
| Full pytest with both project test DSNs | **151 passed, no skips**. Covers DB/SQL guard, UI, grounding, runtime isolation and evaluator behavior. |
| First complete 20-case live run | **19 passed, 1 failed**; ambiguous country comparison returned an invalid final format. Failure retained. |
| Repaired clarification | Actual replay passed. Final-code targeted replay of Brazil maize lookup and the ambiguous comparison both passed. This is split-run coverage, not a claimed pristine single-run 20/20. |
| Database adversarial checks | Reader writes/raw-table reads denied; admin rejected; an expensive cross join canceled at about 0.108 seconds with a 100 ms test limit and the connection recovered. |
| Live write request | Returned an error; six-country row count remained 150,781 before and after. |
| Unreachable model endpoint | Returned an error without a fabricated table. |
| Browser | Actual Kenya maize yield 2018-2022 table, t/ha chart, disabled controls and SQL evidence inspected. |
| Source-only fresh environment on the same host | Fresh dependencies, its own official CLI/state, separate PostgreSQL 18.7 cluster and reader; counts, DB tests, real India wheat query and clarification passed. Test cluster stopped afterward. |
| Optional bearer configuration | Fake local HTTP server confirmed the dedicated header and restricted tool inventory. No cloud-provider compatibility or account access established. |

Representative records are Brazil maize production 2020 = 103,990,935 t and India
wheat production 2020 = 107,860,510 t. Evidence generated by the evaluator belongs
under ignored `artifacts/`. The original development checkout holds the recorded
validation JSONs; a new clone must generate its own evidence rather than assuming
that ignored files ship with the source.

### Next-stage verification

The preceding evidence table records the initial release. Next-stage verification
on November 29, 2026 additionally established:

| Check | Actual result |
| --- | --- |
| Integrated team-checkout pytest with all six live-test connections | **194 passed, no skips**. UI tests use temporary configuration rather than a developer's `.env`. |
| Source normalization | All 4,209,110 facts, source text/flags/notes and unit transformations compared; 94,355 NULLs preserved; source and classification tampering rejected without overwriting. |
| Offline satellite snapshot | Actual FAO archive and exact eight-row extract matched; first import eight, repeat zero; reader cannot access base tables. |
| Full database export and clean restore | 89,766,865-byte PostgreSQL 18 custom dump restored to another empty database; raw/fact/view counts match and no unvalidated constraints. The generated dump stays in ignored local artifacts; the original submitted dump is unchanged. |
| Fresh database-helper workflow on the same host | `--database agriculture_app` created a new project cluster, restored the original dump, normalized and imported satellite data, and served reader queries. Test cluster stopped after validation. This is not Windows proof. |
| Actual next-stage model questions | Six of eight normalized cases passed initially; wheat passed replay. The original Nigeria prompt still fails its single-row contract, while a separately explicit single-row prompt passed with exact values and caveats. See [query evidence](QUERY_COVERAGE.md). |
| Satellite model questions | Lookup and comparison passed initially; missing-year no-data passed replay. Historical failure retained. |
| Integrated browser | Team checkout's own engine displayed the correct global top ten, source switching cleared history, and the satellite lookup displayed 2,641,030 ha with source/metric/estimate notices. |

These checks are separate from the initial twenty-question evaluation. They do
not establish a pristine single-run pass for every natural-language variant.

## 11. Review priorities and remaining limitations

DeepSeek demo verification on December 1, 2026 separately exercised the existing
Codex 0.172.0 Responses path with `deepseek-flash`: lookup, trend, ranking,
comparison, satellite lookup, missing data and clarification. No transport bridge
or tool/SQL permission change was necessary. One clarification format failure
was repaired by decoding a complete JSON object on the final message line;
preceding prose is discarded and the original grounding/status checks still
apply. The live replay passed. See [DeepSeek demo evidence and setup](DEEPSEEK_DEMO.md).

Teammates should review the following boundaries before extending or deploying:

1. **Question meaning:** result ownership and units do not prove that generated
   SQL answers the intended question. Add independent references for new features,
   especially multi-series missing years, derived metrics and aggregate units.
2. **Data/proposal alignment:** full setup uses real normalized QCL observations,
   current reporting-area rankings and explicit geographic groups. A separate
   satellite-derived land-cover snapshot has source and metric limitations;
   neither physical hemispheric production allocation nor forecasting is supplied. See
   [proposal query coverage](QUERY_COVERAGE.md); source-reference success alone
   does not demonstrate agent success.
3. **Performance:** global label lookup uses the installation-time materialized
   catalogue. Legacy regex/cast collections still scan their selected view and
   can be expensive on slow hosts. Administrative global-data changes require
   refreshing the catalogue. The UI is for a local demonstration, not a
   high-throughput multiuser service.
4. **Platform/provider portability:** actual validation is macOS arm64,
   PostgreSQL 18.7, Ollama 0.40.18, and the named Qwen model. The model is large.
   Linux, Windows and other physical machines are not verified. DeepSeek has the
   separate limited API verification above; other providers remain unverified.
   Windows-specific resolver/installer/environment/process-tree paths have
   automated coverage. Full Windows model-backed validation remains pending;
   native PostgreSQL TCP restore instructions avoid the Unix service helper.
5. **Answer language:** original tables are guarded; valid model JSON prose can
   still contain unsupported interpretation or misleading rounding. Review the
   answer against the table and source, especially for calculations not returned
   explicitly by SQL. Plain-prose fallback deliberately uses a program summary.
   Some broad crop-share questions can return a full ranking instead of one
   winner; request the desired row count explicitly. This limitation is preserved
   in the acceptance evidence rather than being reclassified as a pass.
6. **Deployment/privacy:** adding public hosting, accounts, shared credentials or
   a remote model changes the security/data boundary. The current app binds to
   loopback and is not a production authorization layer.

The initial application branch is merged into team `main`. Next-stage changes
are prepared on `feat/portable-satellite-integration` for review. The original dump
is preserved; satellite installation adds its attributed snapshot with the
documented import step. No dependency on another checkout's absolute path is needed.
Include the reviewed source, this guide's companion user manual, and image files
when preparing the final submission; final video/report/contribution/peer-review
deliverables remain separate team work. The final grading mapping is the last
section of the [User Guide](USER_GUIDE.md#6-final-phase-grading-and-submission-mapping).
