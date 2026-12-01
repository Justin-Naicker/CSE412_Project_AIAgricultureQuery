# DeepSeek demo setup

This optional setup lets a teammate record the demonstration using the cloud
model API instead of running the large local Qwen model. The database still
runs on the teammate's machine. The same UI, official project-local Codex CLI,
four database tools, read-only permissions and result verification are used.

DeepSeek currently supports the Responses API used by this application. The
project selects `deepseek-flash` at `https://api.deepseek.com`, using a private
project API key. See [DeepSeek Responses compatibility](https://api-docs.deepseek.com/guides/responses_api/)
and [the official Codex integration guide](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/).
The configuration was tested on December 1, 2026, with this application's
official project-local Codex 0.172.0, PostgreSQL 18.7 and actual DeepSeek API calls.
No protocol bridge, additional model service or change to database permissions
was required. Native Windows end-to-end remains unverified.

## Recording teammate: first-time preparation

1. Use the reviewed application revision, install dependencies and the project's
   independent official CLI with `uv sync --extra dev` and
   `uv run python scripts/setup_engine.py`.
2. Complete [full database setup](DATABASE_UPGRADE.md). Keep its generated reader
   DSN and collection settings. A DeepSeek API key does not supply PostgreSQL or
   make `127.0.0.1` point at another teammate's database.
3. Obtain the temporary demo key directly from its owner through a private
   channel. Do not put it in GitHub, the group channel, a PR, this manual, or a
   screen recording. Do not share a DeepSeek account password.
4. In a terminal at this checkout, run:

   ```sh
   uv run python scripts/configure_deepseek.py
   ```

   Paste the key into the hidden prompt and press Enter. The command updates
   only this checkout's ignored `.env`, preserves database settings, and makes
   no network request. Explicit shell environment variables override `.env`;
   remove conflicting model settings from that terminal before launching.
5. Restart the interface with `uv run codex-db --ui`. On a configured machine,
   this needs no Ollama model service. Internet access to DeepSeek is required.

The equivalent private settings are:

```dotenv
CODEX_DB_MODEL_URL=https://api.deepseek.com
CODEX_DB_MODEL=deepseek-flash
CODEX_DB_MODEL_API_KEY=YOUR_PRIVATE_DEMO_KEY
```

Do not run DeepSeek's global Codex setup script for this project. It edits
`~/.codex`; this application creates independent request configuration under
`.runtime/`. The existing Codex desktop app and personal configuration are not
part of the recording setup.

## Validate before recording

The macOS verification covered these seven scenarios:

| Scenario | Actual result |
| --- | --- |
| Brazil maize production, 2020 | 103,990,935 t, original verified database row |
| Kenya maize yield, 2010-2022 | 13 rows matching independent raw-source SQL |
| Global wheat top ten, 2021 | 10 rows matching the reporting-area reference |
| India/Brazil sugar cane yield, latest 15 common years | 30 rows for 2010-2024, matching source SQL |
| Satellite Kenya herbaceous-crop area, 2021 | 2,641,030 ha, matching the pinned FAO LC extract |
| Satellite missing year, 2099 | Explicit no-data response; no forecast or replacement year |
| Ambiguous India/Brazil comparison | Clarification without invented result rows, passed after the parsing correction below |

The first ambiguous-comparison run returned explanation text before a final JSON
object and failed the existing format handling. The wrapper now accepts a
complete JSON object on the final line, discards preceding prose and applies
the same grounding/status checks. A live replay passed; the original failure
is retained in private evidence. A prior database-offline run also failed safely
before the project database was started. Do not describe this as a flawless
first run or Windows acceptance. Successful database scenarios took roughly
5-12 seconds on this host/network; speed on another machine is not guaranteed.

Start with one grounded lookup, inspect the result table and actual tool trace,
then test a ranking, trend, comparison and satellite query. Use the user guide's
explicit crop-share prompt if showing that feature. Also check a missing-year
question and ensure it returns no data rather than a forecast. Existing local
Qwen acceptance alone does not establish DeepSeek behavior; the API checks above
are separate evidence. Rehearse on the actual recording machine as well.

Prepare the private key before sharing your screen. Record the application UI,
not `.env`, configuration prompts or diagnostics. The API receives the question,
recent conversation, tool schemas, database metadata and query results needed
for the answer. The database connection password is supplied locally to the
Python tools, not included in the model prompt.

The app retains its request timeout, SQL timeout, row bounds and tool-call budget.
Those are execution limits, not a guaranteed monetary spending cap. A tool loop
can require multiple billable model requests for a single question. Check the
account balance and actual usage during a short rehearsal before recording.
[Current prices](https://api-docs.deepseek.com/quick_start/pricing/) can change;
do not estimate the whole video from the cost of one API call alone.

If authentication fails after the owner revokes the key, request a new demo key
or restore a locally available model. Do not paste raw provider errors that
could contain private details into the report. A revoked key should fail rather
than silently fall back to another paid account.

## After recording or to return to local Qwen

The key owner can delete/revoke the dedicated demo key on the DeepSeek platform.
Each teammate should remove the key from their private `.env`. This revokes
model access, not the local database or already recorded video. If retaining
the API option for graders, document that a new authorized key is required.

To restore the previous local configuration, preserve the database settings and
set:

```dotenv
CODEX_DB_MODEL_URL=http://127.0.0.1:11434/v1
CODEX_DB_MODEL=qwen3.6:35b-a3b-q8_0
```

Delete `CODEX_DB_MODEL_API_KEY` from `.env` and clear any explicit shell override,
then restart the app. The local model must be available on that machine. Windows
platform paths have automated coverage; native Windows end-to-end remains
unverified until an actual operator completes its checklist.
