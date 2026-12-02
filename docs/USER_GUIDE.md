# Agriculture Query User Guide

For graders and teammates. Application version 0.1.0. Database/UI evidence dates
from November 29, 2026; separate DeepSeek API verification is dated December 1.

## 1. What the application does

Ask agricultural data questions in English, without writing SQL. The app uses an
LLM to select database tools and query the team's PostgreSQL database, then shows
an answer, the original result table, units, and the SQL evidence. Suitable
multi-year results also produce a line chart.

The original collection covers **Argentina, Brazil, Canada, China, India, and
Kenya**. The FAOSTAT snapshot spans **1961-2024**, but not every product has a
record for every country and year. Rankings are within these six countries.
The app does not provide forecasts, satellite imagery, or database editing.
An optional **Satellite land cover** collection adds WorldCover 2021 herbaceous-crop
areas for eight FAO reporting areas. It is a separate source and metric, not a
measurement of maize or other individual crops. See [satellite setup](SATELLITE.md).
The full setup opens **Global reporting areas**, covering 202 current reporting
countries and areas with actual normalized QCL facts, global rankings, crop-area
shares and region/hemisphere grouping. It excludes geographic totals and
overlapping China aggregates; use **China, mainland** in that collection.

## 2. Start the application

Setup commands target the team application checkout
`CSE412_Project_AIAgricultureQuery`, which contains both `pyproject.toml` and
`database/`. A mirrored copy of this guide may also appear in the agent component
repository; use the team checkout for the bundled-dump setup below.

### Already configured review machine

Open a terminal in the application repository root, containing `pyproject.toml`
and `frontend/app.py`. Ensure the project database and configured model endpoint
are running, then enter:

```sh
uv run codex-db --ui
```

Open the local URL printed in the terminal, normally
<http://127.0.0.1:8501>. A review machine using another port may show a different
URL. Keep the terminal open while using the app. Press **Ctrl+C** there to stop
the interface.

### First-time setup for a teammate

For the complete application, follow [full database setup](DATABASE_UPGRADE.md)
after installing dependencies and the engine. It includes normalization,
satellite import, reader grants and collection configuration. The steps below
also document the original six-country setup for existing review machines.

Use the application source supplied for review, including `src/`, `frontend/`,
`scripts/`, and `uv.lock`. An older database-only revision is insufficient.
The verified host is macOS arm64. Have Python 3.11+, uv, Node.js/npm,
PostgreSQL 18 binaries, and an available compatible model endpoint.
For native Windows commands and the required real-machine checks, follow
[Windows setup](WINDOWS.md). Windows-specific code has automated coverage;
a complete Windows deployment has not yet been verified.

1. Install dependencies and the separate official Codex CLI:

   ```sh
   uv sync --extra dev
   uv run python scripts/setup_engine.py
   ```

2. Choose **one** database setup route:

   - **New local project database on macOS/Linux:** with no `CODEX_DB_DSN`
     configured in `.env`, run the helper below. Replace only the PostgreSQL
     binary-directory placeholder. The team checkout includes the dump.

     ```sh
     uv run python scripts/setup_database.py --pg-bin /path/to/postgresql18/bin --dump database/agriculture_db.dump
     ```

     The helper starts a separate PostgreSQL 18 server on port 55439, restores
     the dump into `agriculture_db`, and writes a reader connection with a random
     password to private `.env`. **Do not replace that generated connection with
     the placeholder in `.env.example`.** Re-running the helper retains the
     existing project data and connection. For a long checkout path, use its
     `--socket-dir` option; see [technical setup details](TECHNICAL_REVIEW.md#9-setup-and-operations).

   - **Existing team database:** follow [database setup](https://github.com/Justin-Naicker/CSE412_Project_AIAgricultureQuery/blob/8a611114dc6b98d0ebdaf967ad9c9a751e4d4055/database/README.md),
     including `agent_permissions.sql`, then copy `.env.example` to `.env` and
     replace `CODEX_DB_DSN` with a working `agricultural_agent` reader connection.
     Use PostgreSQL 18 for the supplied dump. Do not use an administrator account
     for the app.

3. Choose how to configure the model, preserving the database connection from
   step 2. The **Model setup** panel in the running app supports session-only
   DeepSeek, local Ollama or another Responses-compatible endpoint. Use the
   page instructions below. For a persistent local-model configuration, these
   private `.env` settings remain available:

   ```dotenv
   CODEX_DB_MODEL=qwen3.6:35b-a3b-q8_0
   CODEX_DB_MODEL_URL=http://127.0.0.1:11434/v1
   CODEX_DB_VIEW=country_agricultural
   ```

   This is the validated local Ollama configuration. The model must already be
   available and the service running; setup does not download or start it. This
   large model needs substantial memory. A different Responses-compatible model
   endpoint requires its own compatibility check and authorized access. If that
   endpoint needs a key, use `CODEX_DB_MODEL_API_KEY` in private `.env`. Keep
   credentials out of Git, screenshots, and the submitted report.

4. Run `uv run codex-db --ui` and open its printed URL.

For recording without a large local model, follow [DeepSeek demo setup](DEEPSEEK_DEMO.md).
The actual DeepSeek Responses API was verified with the existing project engine
on macOS. The page's model setup and the optional hidden-input terminal setup
preserve the database reader configuration.
Each recording machine still needs the database and project dependencies;
sharing an API key does not share a database server.

### Connect a model in the application

![Model setup with empty password input and session-only configuration](images/app-model-setup.jpg)

1. Expand **Model setup** on the main page. Complete the listed prerequisites first: a running
   PostgreSQL database with a restricted reader and the project's installed
   official engine. This panel configures the model; it does not install or
   restore the database.
2. In **Model provider**, choose **DeepSeek API**, **Local Ollama**, or **Other
   Responses API**. The last option requires Responses support, not merely
   Chat Completions compatibility. For DeepSeek, use `deepseek-flash` and the preset
   `https://api.deepseek.com` URL. For Ollama, enter an available local model and
   its endpoint; the app does not download model weights.
3. Fill **Model name** and **API base URL** as needed. Paste any required key into
   **API key (masked)** and click **Apply session settings**.
   The active model and endpoint are displayed. Existing configured keys are
   never prefilled or shown. A blank key can retain a configured key only for
   the same endpoint. Local Ollama does not reuse a cloud API key.
4. Click **Run model + database test** before asking questions. The test
   makes a real request and may incur API charges; applying settings alone does
   not. Inspect its result and correct model access, database or engine setup
   before recording.
5. Collapse the panel before screen sharing and ask a question below. Settings
   are private to the current browser session and do not write `.env` or change
   another session's environment. Click **Reset session settings** to remove that
   session override and return to the deployment configuration; this also clears
   chat, key input and the test status.

Keep keys out of Git, group messages and video frames. Session keys remain in
the server's memory while used; the app is a local demonstration, not a public
multiuser credential-management service. Resetting the page does not revoke a
provider key or remove one previously saved in private `.env`.

To enable the optional satellite collection, first follow its
[snapshot import instructions](SATELLITE.md), then add this line to `.env` and
restart the interface:

```dotenv
CODEX_DB_COLLECTIONS=country_agricultural,satellite_agricultural
```

## 3. Ask a question

![Home screen with example buttons and the question input](images/app-home.jpg)

1. Check **Data collection** in the sidebar. On a narrow window, use the top-left
   sidebar arrow to expand it.
   When multiple installed collections are configured, select a data source there.
   Switching sources clears conversation history to avoid mixing their meanings.
2. Click **Look up**, **Compare**, **Explore a trend**, or **Rank countries** to run
   an example immediately. Alternatively, enter a question in the bottom input
   and press Enter or the send arrow.
3. Include a product, measurement, country or countries, and year or year range.
   Wait for completion; input controls are disabled while the request runs.
4. Read the answer and table together. Check the unit and any warning. Expand
   **Query details and database evidence** to inspect actual SQL and tool checks.

These are useful requests:

| Feature | Example to enter |
| --- | --- |
| Single observation | What was Brazil's corn production in 2020? Include the unit. |
| Country comparison | Compare wheat production in Canada and India in 2020. |
| Ranking | Among the six supported countries, show the top 3 by wheat production in 2020, highest first. |
| Trend | Show maize yield in Kenya from 2018 to 2022, with a value for each year. |
| Missing data | What was Canada's wheat production in 2099? Show recorded observations only, not a forecast. |
| Clarification | Compare India and Brazil. |
| Global ranking (select Global reporting areas) | Show the top 10 reporting areas by wheat production in 2021, largest first. Include country, year, value, and unit. |
| Crop share (Global reporting areas) | Which individual crop had the largest share of Nigeria's recorded harvested crop area in 2021? Return only the largest record with product, area_ha, recorded_total_ha, and share_percent. Exclude aggregate products and do not round the numeric table. |
| Hemisphere groups (Global reporting areas) | Compare total maize production in 2021 by hemisphere. Keep Both and Unknown separate; include hemisphere, year, value, and unit. |
| Satellite land cover (select that collection first) | What was the satellite-derived Herbaceous crops area in Kenya in 2021 from WorldCover? Include the unit. |

The **Clarification** example intentionally omits the product, measurement, and year. Answer
the clarification with a complete request such as "Compare wheat production in
India and Brazil in 2020." This avoids guessing what you intended.

## 4. Read and reuse results

![Actual Kenya maize yield table and trend chart](images/app-trend.jpg)

This screenshot shows a real query, not a mockup. Kenya's maize yield in 2020 is
**1.7741 t/ha**. A separate verified example, Brazil's corn production in 2020,
returns **103,990,935 t**. These values refer to the supplied database snapshot.

![Actual global wheat ranking with aggregates excluded](images/app-global.jpg)

If the six-country source works but Global does not, confirm that the
[full database setup](DATABASE_UPGRADE.md) completed and the reader connection
uses that upgraded database. The guide includes a repair for the earlier
180-second Windows import timeout; no fresh restore is needed.

If Global label searches repeatedly time out after import, the same guide's
metadata repair section builds and grants a small label catalogue without
reimporting observations. Keep the 10-second app query limit, restart the app,
and retry the question after the owner completes that step.

The normalized collection ranks current reporting areas. For wheat production
in 2021, China, mainland is first at **136,946,000 t**; the composite China total
and geographic aggregates are excluded.

![Actual WorldCover land-cover query and published-estimate notice](images/app-satellite.jpg)

The satellite example returns **2,641,030 ha** for Kenya's WorldCover 2021
herbaceous-crop land cover. The sidebar identifies this as a published estimate
and distinguishes the metric from harvested area, production and yield.

- **Table:** contains the database rows selected by the query. Use its toolbar
  to search, view full screen, or download CSV.
- **Chart:** appears automatically for suitable results with multiple years and
  compatible units. A single observation or an ambiguous data layout has no chart.
- **Evidence:** expand the SQL section to see the query and actual tool results.
  This is execution evidence, not the model's private reasoning.
- **Conversation:** recent exchanges provide short follow-up context. Use
  **Clear conversation** to start over. The UI retains at most eight exchanges;
  do not rely on it as a saved analysis archive.

## 5. Messages and common problems

| What you see | What to do |
| --- | --- |
| Clarification request | Supply the missing product, measurement, country, or year. |
| No matching records | Try a supported country/year/product. Missing data is not zero or a forecast. |
| Another request is running | Wait for the other request in this checkout to finish, then retry. |
| Timeout or incomplete verification | Narrow the date range or requested result size. The default limit is 200 returned rows. |
| Agent unavailable or connection error | Check `.env`, the dedicated database reader, the installed project CLI, and the configured model service. Restart the interface after changing configuration. |
| Model setup test fails | Check the active model/endpoint and its key or local service, then database/engine prerequisites. Applying settings is not a successful connection test. |
| Changed model settings appear to have no effect | Click **Reset session settings** to use `.env`/environment settings again. Restart after changing persistent configuration; explicit shell variables take precedence over `.env`. |
| Port already in use | Use the URL of the existing instance or launch Streamlit explicitly with a free port. |

To choose a different UI port, for example:

```sh
uv run python -m streamlit run frontend/app.py --server.address=127.0.0.1 --server.port=8504 --browser.gatherUsageStats=false
```

The app is read-only. Do not expect INSERT, UPDATE, DELETE, data import, or
satellite retrieval from the chat. Units can differ across livestock measurements;
do not combine incompatible units. The broader `agricultural_data` configuration
includes geographic aggregates, so it is not a global country leaderboard.
The satellite collection covers one year and one broad land-cover class. It is
not a global ranking or a source of named-crop yields. Its land-cover area cannot
be treated as FAOSTAT QCL harvested area; repeated harvests and class definitions
differ. No chart appears for a single-year result.
For normalized QCL, current reporting areas and simplified map-unit boundaries
define geographic groups. **Both** means the reporting area crosses the Equator;
its entire national observation is counted once in that group. This is a
comparison of groups of areas, not a measurement of production physically grown
in each half of the Earth. Crop shares use recorded harvested areas, not national
land area; missing source observations are excluded and never replaced with zero.

## 6. Final-phase grading and submission mapping

The course's **Final-Report Phase is worth 10 points**. This table maps the
supplied rubric to the current implementation; it does **not** assign or promise
earned points. The course does not state separate subpoints for the features below.

| Official requirement | Points available | How this application addresses it | Current status or remaining work |
| --- | ---: | --- | --- |
| Final interface and functionality match the Phase 1 requirements and Phase 2 schema | **6** | Four tools query actual normalized country/item/element/observation relations. The full setup covers 202 current reporting areas, rankings, crop shares, trends, comparisons and geographic grouping. A separate real satellite-derived collection has its own source and metric. | The normalized schema follows the Phase 2 logical relations while preserving the old synthetic tables. Geographic grouping is by whole reporting area; satellite coverage is eight areas, one broad class and one year. Forecasting and new image classification are not implemented. Source/reference checks and actual model validation are documented separately. |
| Intuitive and neat interface, judged by instructor and TA | **2** | Chat input, four example buttons, disabled controls/progress during execution, result tables, suitable charts, and expandable evidence. Real interface screenshots appear above. | Implemented; the instructor/TA determine the score. |
| Overall application quality, based on classmates' ranking | **2** | Original-row verification, explicit no-data/clarification/error paths, read-only access, query limits, reproducible setup, and recorded local verification. | The score depends on classmates' ranking. Actual runtime validation is on macOS arm64 with the specified local model; full Windows acceptance remains pending. |
| Five-minute screen-capture demonstration, uploaded to YouTube, with its link in the report | No separate allocation stated | The feature examples above provide a demonstration path. | Video recording/upload and report link remain to be completed. |
| Final code and database dump; GitHub repository link preferred | No separate allocation stated | The original app is merged into team main. The next-stage branch includes optional snapshot/import files alongside the original database dump. | Review and merge the next-stage changes, then submit the final repository/revision and matching setup instructions. |
| User manual with screenshots | No separate allocation stated | This guide covers startup, operation, features, outcomes, and actual screenshots. | Included with the application source; include or link this guide with its image files in the submission. |
| Section describing individual contributions | No separate allocation stated | Document each teammate's actual contribution in the final report. | Still required; otherwise the course assumes equal contributions. |
| Assigned Canvas peer reviews | No separate allocation stated | Each assigned review needs a 0-10 rating, at least one strength, one weakness, and one suggestion. | Complete in Canvas after assignment; the supplied instructions say due within a week. Check the actual course dates. |
