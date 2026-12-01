# AI Agriculture Query

Documentation: [User Guide and grading mapping](docs/USER_GUIDE.md) |
[Technical Review](docs/TECHNICAL_REVIEW.md).

For recording on a teammate's computer without a large local model, see
[DeepSeek demo setup](docs/DEEPSEEK_DEMO.md). Actual API/tool queries were verified
on macOS; the database still needs to be installed on the recording machine.
The app's **Model setup** panel guides teammates and graders through provider
selection, session-only masked key entry and an explicit model/database test.
Local Ollama remains available; no key is committed or automatically saved by
the page. Complete the database and engine prerequisites before using the panel.

Ask natural-language questions about the team's real FAOSTAT database. The
Streamlit interface displays answers, original result tables, units, trends when
appropriate, and actual SQL/tool evidence. Full setup provides three collections:

- **Global reporting areas:** real normalized QCL facts for 202 reviewed current
  reporting areas, global rankings, crop shares, trends, regional and hemisphere groups.
- **Satellite land cover:** eight actual WorldCover 2021 herbaceous-crop area
  estimates from FAO Land Cover. This is not named-crop yield or harvested area.
- **Six-country collection:** the original Argentina, Brazil, Canada, China,
  India and Kenya demonstration, retained separately.

The QCL snapshot spans 1961-2024, with availability varying by product and area.
Global rankings exclude geographic totals, historical composites and overlapping
China aggregates. Whole-country totals are never split into invented hemispheric
production. See [geographic policy](docs/GEOGRAPHY.md).

## Setup

Requires Python 3.11+, uv, Node.js/npm, PostgreSQL 18 and a compatible Responses
model endpoint. The validated local model is `qwen3.6:35b-a3b-q8_0` through Ollama;
other endpoints need a compatibility check and independently authorized access.
No personal Codex state or credentials are needed.
An authenticated compatible endpoint can use `CODEX_DB_MODEL_API_KEY` in private
`.env`, with separately authorized access. Personal `OPENAI_API_KEY` and Codex
login credentials are never inherited. Remote provider compatibility and costs
must be checked before use.

```sh
uv sync --extra dev
uv run python scripts/setup_engine.py
```

The second command installs official, unmodified Codex CLI 0.172.0 only into this
checkout's ignored `.runtime/engine`. It does not replace any global CLI or app.

Continue with [full database setup](docs/DATABASE_UPGRADE.md) for a fresh restore,
real normalized relations, the attributed offline satellite snapshot, restricted
reader grants and collection configuration. The original dump is preserved.
For native PowerShell commands and the actual-machine checklist, see
[Windows setup](docs/WINDOWS.md). Full Windows model-backed acceptance is pending.

### Original six-country setup

The following minimal route retains the earlier demonstration only. Use the
full setup above to enable global reporting areas and satellite land cover.

Restore the database and create a reader using [database setup](database/README.md),
then copy `.env.example` to `.env` and configure the reader connection. Do not use
an administrator account for the agent. Alternatively, on macOS/Linux the helper
can create a separate project-owned server on port 55439:

```sh
uv run python scripts/setup_database.py --pg-bin /path/to/postgresql18/bin --dump database/agriculture_db.dump
```

This helper creates a random reader password in private `.env`, refuses to replace
existing tables, and installs no system service. Long checkout paths may require
`--socket-dir /short/private/directory` with owner-only access. To stop the project
server, use the same PostgreSQL binaries with `pg_ctl -D .runtime/postgres/data stop`.
Re-running the setup helper restarts it while retaining data and reader credentials.

Start the app from this repository root:

```sh
uv run codex-db --ui
uv run codex-db "What was Brazil's corn production in 2020? Include the unit."
```

## Integration and checks

See [agent API](agent/README.md), [frontend](frontend/README.md) and
[tests](tests/README.md). Each request has an isolated temporary Codex home,
controlled workspace and clean environment. The model can call only the configured
database tools and read-only MCP resource discovery; it has no shell, file editing
or web access. Original rows are attached by Python after matching verification.

The database role, read-only transaction, SQL AST allowlist, 10-second SQL timeout,
200-row result limit, 16-call budget and request timeout bound execution. Verification
checks row ownership, units, years and truncation; independent reference SQL tests
check question interpretation. This is state/configuration isolation, not a separate
OS or compute sandbox. Requests in this checkout are serialized.

The real-data application does not substitute the old synthetic normalized seed
tables. The full release populates actual logical relations under `faostat` while
preserving the old public tables. It queries a separate satellite-derived source
with explicit metric and provenance. New image classification and forecasting
are unsupported. Raw `agricultural_data` still includes geographic aggregates;
use `normalized_agricultural` for current reporting-area rankings.

macOS arm64 is verified. Windows-specific executable, installer, environment and
process-tree paths have automated tests; a full Windows deployment, other model
providers and another physical machine are not yet verified. The cluster helper
specifically targets macOS/Linux, with `--database agriculture_app` available
for the fresh normalized release.
Credentials, local plans, generated evidence, engine binaries and runtime state
are ignored by Git. The English user guide and technical review are under `docs/`;
formal report and video work remain separate from this implementation.
