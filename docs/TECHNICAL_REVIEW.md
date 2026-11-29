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

The default collection is the real FAOSTAT six-country view. Satellite retrieval,
forecasting, unrestricted database writes, and a global country leaderboard are
outside the implemented scope. These limits matter when comparing the app with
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
```

The supplied snapshot was independently restored and checked:

| Object | Rows | Meaning |
| --- | ---: | --- |
| `public.faostat_s` | 4,209,110 | Raw FAOSTAT Crops and Livestock Products records. |
| `public.agricultural_data` | 4,114,755 | Four-digit years and numeric values accepted by the view filters. Includes geographic aggregates. |
| `public.country_agricultural` | 150,781 | Records matching Argentina, Brazil, Canada, China, India and Kenya in `country`. |

The app's six-column view contract is:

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

### Relationship to the Phase 2 schema

The database also retains the nine normalized tables: `country`, `country_region`,
`crop`, `element`, `item`, `livestock`, `observation`, `region`, and
`satellite_result`. Their DDL and foreign keys remain in
[`database/schema.sql`](https://github.com/Justin-Naicker/CSE412_Project_AIAgricultureQuery/blob/8a611114dc6b98d0ebdaf967ad9c9a751e4d4055/database/schema.sql). `crop` and `livestock` reference
`item`; observations reference country/item/element; country-region implements
membership; satellite results reference country/item.

The earlier seed contains synthetic observations and placeholder satellite data.
The running agent does **not** query those tables as a fallback for missing real
records. Its real-data path uses `faostat_s` and the views above, with the `country`
dimension defining the six-country subset. It does not demonstrate every relation
or original proposal feature merely because those tables exist in the dump.

The reader is granted SELECT on `agricultural_data`, `country_agricultural`, and
the duplicate `country_agricultural_data` view. The app's configured SQL allowlist
supports only `country_agricultural` or `agricultural_data`, and permits only the
selected view in each query. Richer `faostat_*observations` views and raw tables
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
unit labels, record counts and year bounds through the selected view. Grouping
sets make one initial catalogue scan; results are cached only in this
`DatabaseTools` instance. Since the server is request-local, this cache is not
shared across questions.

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

## 9. Setup and operations

Follow the [User Guide startup steps](USER_GUIDE.md#2-start-the-application).
[`setup_engine.py`](../scripts/setup_engine.py) uses project-scoped npm installation
with lifecycle scripts disabled. It installs no global command or desktop app.
The model service and weights remain separate prerequisites.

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

Environment values take precedence over this checkout's `.env` (`override=False`).
After editing configuration, restart the app; an already-set process environment
can otherwise retain an older value.

| Variable | Default / purpose |
| --- | --- |
| `CODEX_DB_DSN` | Required dedicated PostgreSQL reader connection. Never admin. |
| `CODEX_DB_ROOT` | Current working directory; location of `.env`, `.runtime/` and project engine. Launch from the repository root. |
| `CODEX_DB_VIEW` | `country_agricultural`; alternative `agricultural_data` includes aggregates. |
| `CODEX_DB_MODEL` | `qwen3.6:35b-a3b-q8_0`. |
| `CODEX_DB_MODEL_URL` | `http://127.0.0.1:11434/v1`; Responses-compatible endpoint base URL. |
| `CODEX_DB_MODEL_API_KEY` | Optional project-specific bearer key; no implicit personal credentials. |
| `CODEX_DB_REQUEST_TIMEOUT` | `240` seconds for the model subprocess. |
| `CODEX_DB_BINARY` | Optional explicit binary, still required to resolve inside this project's engine and match the pin. |
| `CODEX_DB_DIAGNOSTICS` | `1` writes local non-reasoning runtime events under `artifacts/`. |
| `CODEX_DB_TEST_DSN` | Opt-in live reader tests/reference query connection. |
| `CODEX_DB_TEST_ADMIN_DSN` | Opt-in isolated-admin rejection test; never model execution credentials. |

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

## 11. Review priorities and remaining limitations

Teammates should review the following boundaries before extending or deploying:

1. **Question meaning:** result ownership and units do not prove that generated
   SQL answers the intended question. Add independent references for new features,
   especially multi-series missing years, derived metrics and aggregate units.
2. **Data/proposal alignment:** six-country real-data views are implemented. Raw
   flags/notes, a normalized real observation import, satellite results, forecasting
   and globally filtered country rankings require separate work if promised.
3. **Performance:** request-local metadata is rescanned for each question; raw
   regex/cast views can be expensive. Measure before adding indexes, a shared cache
   or materialized views. The current UI is for a local demonstration, not a
   high-throughput multiuser service.
4. **Platform/provider portability:** actual validation is macOS arm64,
   PostgreSQL 18.7, Ollama 0.40.18, and the named Qwen model. The model is large.
   Linux, Windows, other physical machines and other providers are not verified.
   The engine resolver currently expects a Unix-style `bin/codex`; Windows may
   require resolver/launcher and sandbox changes, not just a different DSN.
5. **Answer language:** original tables are guarded; valid model JSON prose can
   still contain unsupported interpretation or misleading rounding. Review the
   answer against the table and source, especially for calculations not returned
   explicitly by SQL. Plain-prose fallback deliberately uses a program summary.
6. **Deployment/privacy:** adding public hosting, accounts, shared credentials or
   a remote model changes the security/data boundary. The current app binds to
   loopback and is not a production authorization layer.

Application source and the dump are together in the local team integration branch
`feat/isolated-database-agent`, prepared for teammate review before merging to
`main`. No dependency on another checkout's absolute path is needed.
Include the reviewed source, this guide's companion user manual, and image files
when preparing the final submission; final video/report/contribution/peer-review
deliverables remain separate team work. The final grading mapping is the last
section of the [User Guide](USER_GUIDE.md#6-final-phase-grading-and-submission-mapping).
