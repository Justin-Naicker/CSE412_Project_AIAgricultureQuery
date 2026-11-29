# AI Agriculture Query

Documentation: [User Guide and grading mapping](docs/USER_GUIDE.md) |
[Technical Review](docs/TECHNICAL_REVIEW.md).

Ask natural-language questions about the team's real FAOSTAT database. The
Streamlit interface displays answers, original result tables, units, trends when
appropriate, and the actual SQL/tool evidence. The default view covers Argentina,
Brazil, Canada, China, India and Kenya; rankings refer to these six countries.
The snapshot spans 1961-2024 with availability varying by product and country.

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
tables. Satellite imagery and forecasts are unsupported. Global area mode includes
geographic aggregates and must not be described as a global country ranking.

macOS arm64 is verified; Windows, other model providers and another physical
machine are not yet verified. The cluster helper specifically targets macOS/Linux.
Credentials, local plans, generated evidence, engine binaries and runtime state
are ignored by Git. The English user guide and technical review are under `docs/`;
formal report and video work remain separate from this implementation.
