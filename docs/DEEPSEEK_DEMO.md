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

## Recording teammate or grader: first-time preparation

1. Use the reviewed application revision, install dependencies and the project's
   independent official CLI with `uv sync --extra dev` and
   `uv run python scripts/setup_engine.py`.
2. Complete [full database setup](DATABASE_UPGRADE.md). Keep its generated reader
   DSN and collection settings. A DeepSeek API key does not supply PostgreSQL or
   make `127.0.0.1` point at another teammate's database.
3. Obtain the temporary demo key directly from its owner through a private
   channel. Do not put it in GitHub, the group channel, a PR, this manual, or a
   screen recording. Do not share a DeepSeek account password.
4. Start the interface with `uv run codex-db --ui` and open its printed local URL.
   Expand **Model setup** in the application's main page. In **Model provider**,
   choose **DeepSeek API**, use model
   `deepseek-flash` and the preset `https://api.deepseek.com` endpoint, then paste
   the key into the password field. Click **Apply session settings**.
   Applying settings does not make an API request.
5. Click **Run model + database test** in that panel. This makes a real
   model request and may incur API charges. It checks the actual tool/database
   path, so a database or engine setup error must be fixed separately from an
   API credential error. A saved or applied setting alone is not proof that the
   connection works.
6. Confirm the active model and endpoint, collapse **Model setup**, and try the
   examples below. On a configured machine, this needs no Ollama model service.
   Internet access to DeepSeek is required. Prepare credentials before recording
   or sharing your screen.

The page's settings apply only to that browser session. They do not edit `.env`,
modify environment variables for other sessions, or change personal Codex
configuration. An existing configured key is never prefilled into the password
field. A blank key can retain an existing key only for the same endpoint;
changing the endpoint requires its own key when authentication is needed.
Switching to local Ollama drops the API key from the session's model settings.
**Reset session settings** clears the session override, test status, key input
and conversation and
returns to the deployment's `.env`/environment configuration. It does not revoke
or delete a key already saved in that deployment configuration.

The same panel also supports **Local Ollama** and **Other Responses API**. The
latter requires a Responses-compatible endpoint, not just a Chat Completions
endpoint advertised as OpenAI-compatible. Use a model and endpoint available on
the recording machine. The
application has limited real DeepSeek verification below; an arbitrary endpoint
still needs its own tool-protocol compatibility check.

## Optional persistent terminal setup

For a private review machine that should retain its DeepSeek configuration
between browser sessions, run this alternative in the checkout's terminal:

   ```sh
   uv run python scripts/configure_deepseek.py
   ```

Paste the key into the hidden prompt and press Enter. This command updates only
the checkout's ignored `.env`, preserves database settings, and makes no network
request. On POSIX systems it restricts the file to mode 0600. Explicit shell
environment variables override `.env`; remove conflicting model settings from
that terminal and restart the app after changing the persistent configuration.
An applied session override takes precedence for that session until reset.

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

Prepare the private key before sharing your screen. Record the application UI
with **Model setup** collapsed, not `.env`, configuration prompts or diagnostics.
The password field masks its contents; avoid recording credential entry anyway.
The API receives the question,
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
Each teammate should click **Reset session settings** and remove any persistently
saved demo key from private `.env`. Browser-session settings do not write the
key to disk, but they reside in the Streamlit server's session memory while in
use. This is not an account-based production authentication or multiuser secret
management system. Revocation disables
model access, not the local database or already recorded video. If retaining
the API option for graders, document that a new authorized key is required.

For a session-only return to a local model, choose **Local Ollama** in **Model
setup**, enter its model name and local URL, and click **Apply session settings**.
The local service and
weights must already be available. To restore the persistent local configuration,
preserve the database settings and set:

```dotenv
CODEX_DB_MODEL_URL=http://127.0.0.1:11434/v1
CODEX_DB_MODEL=qwen3.6:35b-a3b-q8_0
```

Delete `CODEX_DB_MODEL_API_KEY` from `.env` and clear any explicit shell override,
then restart the app. The local model must be available on that machine. Windows
platform paths have automated coverage; native Windows end-to-end remains
unverified until an actual operator completes its checklist.
