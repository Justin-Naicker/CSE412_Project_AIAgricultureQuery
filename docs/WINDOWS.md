# Windows setup and validation

Use PowerShell in the team application repository, next to `pyproject.toml` and
`database/`. The application includes Windows-specific executable discovery,
environment handling and timeout cleanup. These branches have automated tests;
a complete installation and model-backed UI run on a physical Windows machine
still requires the checklist below. Do not describe simulated tests as a verified
Windows deployment.

## 1. Prerequisites

Install Git, Python 3.11+, [uv](https://docs.astral.sh/uv/getting-started/installation/),
[Node.js with npm](https://nodejs.org/en/download), and
[PostgreSQL 18](https://www.postgresql.org/download/windows/).
Open a new PowerShell after installation. The commands below assume a new,
dedicated PostgreSQL 18 server on loopback port 5432 and its `postgres` administrator.
Use your server's actual port if different. Do not replace an existing database
or reset a role used by another project.

You also need the configured model endpoint. The tested model is local Ollama
`qwen3.6:35b-a3b-q8_0`, with about 38.7 GB of weights and additional runtime memory.
The application does not download those weights. Professor acceptance of the
LLM component does not make this model fit a low-memory laptop. An endpoint on
another computer needs an explicitly configured, reachable address and its own
connectivity check: `127.0.0.1` always means the computer running this app.

## 2. Install the application and its independent engine

```powershell
git clone https://github.com/Justin-Naicker/CSE412_Project_AIAgricultureQuery.git
cd CSE412_Project_AIAgricultureQuery
uv sync --extra dev
uv run python scripts/setup_engine.py
```

The installer places unmodified official Codex 0.172.0 in this checkout's
`.runtime/engine`. It uses the installed `node.exe` and npm's `npm-cli.js`, avoiding
a command shell for `npm.cmd`. The app invokes the resulting project-local
`codex.exe` directly. It does not require the Codex desktop app, a global Codex
installation or personal Codex configuration.

The project does not provision Codex's elevated Windows sandbox or change Windows
accounts/firewall settings. In the pinned engine, the Windows sandbox feature
defaults are disabled and an unspecified Windows backend resolves to no native
sandbox. The configured `sandbox_mode = "read-only"` is therefore not evidence of
Windows filesystem isolation. The restricted database reader, SQL checks and
limited MCP tool surface enforce the application's database boundary. Verify the
actual CLI startup and offered tools during Windows acceptance; managed machine
policies can introduce additional requirements. Pinned source:
[feature defaults](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/features/src/lib.rs#L1607-L1629),
[Windows backend selection](https://github.com/openai/codex/blob/rust-v0.172.0/codex-rs/core/src/config/windows_sandbox_config.rs#L95-L120).

If npm cannot be found, verify `node --version` and `npm.cmd --version` in a new
PowerShell. A nonstandard npm layout without `npm-cli.js` next to `npm.cmd` or
`node.exe` produces an actionable error; use a Node.js installation containing npm.

## 3. Restore a fresh database

The commands in this section restore the **original six-country database**.
For Global reporting areas and Satellite land cover, follow
[full database setup](DATABASE_UPGRADE.md) instead, including normalization,
reader grants and the final reader connection's database name. If an earlier
global import hit the 180-second limit, use that guide's repair section; keep
the existing restored `agriculture_app` database.

Do not use `scripts/setup_database.py` on Windows; that helper manages Unix
sockets and services. Use PostgreSQL's native tools instead. Replace the binary
directory if your PostgreSQL installation differs:

```powershell
$pgBin = 'C:\Program Files\PostgreSQL\18\bin'
& "$pgBin\pg_restore.exe" --version
& "$pgBin\createdb.exe" -h 127.0.0.1 -p 5432 -U postgres -W agriculture_db
if ($LASTEXITCODE -ne 0) { throw 'Database creation failed; do not overwrite an existing database.' }
& "$pgBin\pg_restore.exe" -h 127.0.0.1 -p 5432 -U postgres -W --no-owner --no-privileges --exit-on-error --single-transaction -d agriculture_db database/agriculture_db.dump
if ($LASTEXITCODE -ne 0) { throw 'Restore failed; stop and inspect the error.' }
& "$pgBin\psql.exe" -h 127.0.0.1 -p 5432 -U postgres -W -d agriculture_db -v ON_ERROR_STOP=1 -f database/agent_permissions.sql
if ($LASTEXITCODE -ne 0) { throw 'Reader-role setup failed.' }
& "$pgBin\psql.exe" -h 127.0.0.1 -p 5432 -U postgres -W -d agriculture_db
```

At the final `psql` prompt, set a new private reader password interactively:

```text
\password agricultural_agent
\q
```

The supplied `agent_permissions.sql` names `agriculture_db` explicitly. If you
deliberately use a different fresh database name, update its `GRANT CONNECT ON
DATABASE` target before running it, and use that same name in all commands and
the connection configuration. The app must use the restricted reader, not
`postgres`.

## 4. Configure and start

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Set these values, retaining any other project settings:

```dotenv
CODEX_DB_DSN="host=127.0.0.1 port=5432 dbname=agriculture_db user=agricultural_agent password=YOUR_PRIVATE_PASSWORD"
CODEX_DB_MODEL=qwen3.6:35b-a3b-q8_0
CODEX_DB_MODEL_URL=http://127.0.0.1:11434/v1
CODEX_DB_VIEW=country_agricultural
CODEX_DB_REQUEST_TIMEOUT=240
```

Use the actual model URL if different. This connection-string example assumes
a password without spaces, quotes or backslashes; libpq connection strings need
escaping for those characters. Keep `.env` private and out of commits, screenshots
and messages. Keep the checkout in your private Windows user directory and use
Windows file permissions to restrict local access: Python's POSIX-style `chmod`
calls do not establish a user-only Windows ACL. Restart the interface after
changing configuration.

Check the reader and start the interface:

```powershell
& "$pgBin\psql.exe" -h 127.0.0.1 -p 5432 -U agricultural_agent -W -d agriculture_db -c 'SELECT count(*) FROM public.country_agricultural;'
uv run codex-db --ui
```

Open the printed local URL, usually <http://127.0.0.1:8501>. Leave PowerShell
running. Press Ctrl+C there to stop the interface. On Streamlit's optional first
email prompt, press Enter to leave it blank.

## 5. Windows operator acceptance checklist

Record the Windows version, CPU architecture, Python/uv/Node/PostgreSQL versions,
model endpoint and model name. Keep passwords and keys out of the evidence.

- Confirm setup reports official CLI 0.172.0 inside this checkout's `.runtime`.
- Restore into a new database and confirm the six-country view has 150,781 rows
  for the original supplied dump. Additional migrations may change this count;
  use the corresponding release's expected counts.
- As the reader, confirm `SELECT count(*) FROM public.faostat_s` is denied and
  `SHOW default_transaction_read_only` returns `on`.
- Ask: `What was Brazil's corn production in 2020? Include the unit.` Confirm
  the original snapshot returns 103,990,935 t and expand its SQL evidence.
- Click **Explore a trend** and confirm a multi-year table and line chart appear.
- Ask for Canada's wheat production in 2099 and confirm an explicit no-data
  result. Clear the conversation and ask `Compare India and Brazil.`; expect a
  clarification rather than guessed values.
- Exercise a deliberately short request timeout using a separate test session.
  Confirm its request-specific Codex/MCP processes terminate and a later request
  can run. Timeout cleanup uses Windows `taskkill /PID ... /T /F`, targeting the
  request PID and descendants. If that system utility fails or the parent has
  already exited, descendant cleanup is not guaranteed; inspect and report it.
- Verify any existing personal Codex application/configuration still works and
  was not modified by project setup.

The ordinary automated suite can be run with `uv run pytest`; database-dependent
checks require their documented test connections. Windows-branch tests on macOS
or Linux cover only those branches and cannot replace this checklist.

Command references: [PostgreSQL pg_restore](https://www.postgresql.org/docs/18/app-pgrestore.html),
[PostgreSQL psql](https://www.postgresql.org/docs/18/app-psql.html), and
[Microsoft taskkill](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/taskkill).
