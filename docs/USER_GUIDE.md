# Agriculture Query User Guide

For graders and teammates. Application version 0.1.0; verified on November 29, 2026.

## 1. What the application does

Ask agricultural data questions in English, without writing SQL. The app uses an
LLM to select database tools and query the team's PostgreSQL database, then shows
an answer, the original result table, units, and the SQL evidence. Suitable
multi-year results also produce a line chart.

The default collection covers **Argentina, Brazil, Canada, China, India, and
Kenya**. The FAOSTAT snapshot spans **1961-2024**, but not every product has a
record for every country and year. Rankings are within these six countries.
The app does not provide forecasts, satellite imagery, or database editing.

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

Use the application source supplied for review, including `src/`, `frontend/`,
`scripts/`, and `uv.lock`. An older database-only revision is insufficient.
The verified host is macOS arm64. Have Python 3.11+, uv, Node.js/npm,
PostgreSQL 18 binaries, and an available compatible model endpoint.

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

3. Set the model options in `.env`. Preserve the database connection from step 2:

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

## 3. Ask a question

![Home screen with example buttons and the question input](images/app-home.jpg)

1. Check **Data collection** in the sidebar. On a narrow window, use the top-left
   sidebar arrow to expand it.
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

The last example intentionally omits the product, measurement, and year. Answer
the clarification with a complete request such as "Compare wheat production in
India and Brazil in 2020." This avoids guessing what you intended.

## 4. Read and reuse results

![Actual Kenya maize yield table and trend chart](images/app-trend.jpg)

This screenshot shows a real query, not a mockup. Kenya's maize yield in 2020 is
**1.7741 t/ha**. A separate verified example, Brazil's corn production in 2020,
returns **103,990,935 t**. These values refer to the supplied database snapshot.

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
| Port already in use | Use the URL of the existing instance or launch Streamlit explicitly with a free port. |

To choose a different UI port, for example:

```sh
uv run python -m streamlit run frontend/app.py --server.address=127.0.0.1 --server.port=8504 --browser.gatherUsageStats=false
```

The app is read-only. Do not expect INSERT, UPDATE, DELETE, data import, or
satellite retrieval from the chat. Units can differ across livestock measurements;
do not combine incompatible units. The broader `agricultural_data` configuration
includes geographic aggregates, so it is not a global country leaderboard.

## 6. Final-phase grading and submission mapping

The course's **Final-Report Phase is worth 10 points**. This table maps the
supplied rubric to the current implementation; it does **not** assign or promise
earned points. The course does not state separate subpoints for the features below.

| Official requirement | Points available | How this application addresses it | Current status or remaining work |
| --- | ---: | --- | --- |
| Final interface and functionality match the Phase 1 requirements and Phase 2 schema | **6** | Natural-language lookup, country comparison, ranking, and trends query the restored Phase 2 PostgreSQL database through four tools. Original rows, units, and SQL are displayed. | Core query functionality implemented. Alignment is partial: the app uses real FAOSTAT views and the `country` join rather than the old synthetic `observation`/`satellite_result` data. Six-country scope, no satellite retrieval or forecast; do not claim complete proposal coverage. |
| Intuitive and neat interface, judged by instructor and TA | **2** | Chat input, four example buttons, disabled controls/progress during execution, result tables, suitable charts, and expandable evidence. Real interface screenshots appear above. | Implemented; the instructor/TA determine the score. |
| Overall application quality | **2** | Original-row verification, explicit no-data/clarification/error paths, read-only access, query limits, reproducible setup, and 151 passing checks in the recorded local verification. | Implemented and tested on macOS arm64 with the specified local model. Other machines/providers still require validation. |
| Five-minute screen-capture demonstration, uploaded to YouTube, with its link in the report | No separate allocation stated | The feature examples above provide a demonstration path. | Video recording/upload and report link remain to be completed. |
| Final code and database dump; GitHub repository link preferred | No separate allocation stated | Application source and `database/agriculture_db.dump` are together in the team repository; application changes are on `feat/isolated-database-agent` for review. | Review and merge the application branch, then provide the final repository/revision link in the submission. |
| User manual with screenshots | No separate allocation stated | This guide covers startup, operation, features, outcomes, and actual screenshots. | Included with the application source; include or link this guide with its image files in the submission. |
| Section describing individual contributions | No separate allocation stated | Document each teammate's actual contribution in the final report. | Still required; otherwise the course assumes equal contributions. |
| Assigned Canvas peer reviews | No separate allocation stated | Each assigned review needs a 0-10 rating, at least one strength, one weakness, and one suggestion. | Complete in Canvas after assignment; the supplied instructions say due within a week. Check the actual course dates. |
