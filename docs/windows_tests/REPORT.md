# Windows test report

Tested December 1, 2026 on Windows 11 (x64, 16 GB RAM), PostgreSQL 18.6, the DeepSeek model, commit `dd1f5ae`.

Follow-up: the global import timeout in issue 1 is addressed in the normalizer
by a configurable 1800-second installation statement limit. See the
[existing-database repair steps](../DATABASE_UPGRADE.md#repair-an-earlier-windows-180-second-import-failure).
The original Windows results below remain historical evidence; rerun the global
import on that Windows PC before declaring this issue verified there.

## TL;DR

**The app works on Windows.** You can install it, start it, and ask questions about the six-country data, and the answers come back correct with the right units, tables, charts and SQL evidence. The database can't be changed through the app.

| Check | Result |
| --- | --- |
| Windows tests (this folder) | **33 / 36 passed.** The 3 failures are known issues 1–3 below. |
| Project's own tests | **204 passed**, 14 skipped (Mac/Linux-only or needing extra test databases) |
| Project's 20 reference questions | **20 / 20 correct**, about 12 s each |

## Known issues that affect functionality

| # | Issue | Impact | Fix |
| --- | --- | --- | --- |
| 1 | `scripts/normalize_faostat.py` stops after its built-in 180 s database limit; the 4.2M-row copy needs about 230 s on this PC | The optional **Global** collection can't be set up on this PC. The default six-country collection is not affected. | Raise the `statement_timeout` at line 283 |
| 2 | A wrong or offline model address waits the full 4 minutes, then says "try a more specific question" | Slow, misleading error if Model setup is filled in wrong | Check the model address first, or fail faster |
| 3 | One earlier request left its temporary folder in `.runtime/` (Windows file locking) | Leftover files only; that one request probably showed an error | Ignore clean-up errors and tidy old folders on start-up |
| 4 | In a narrow window (about 800 px), the **Model setup** header hides behind the top bar | It can't be opened on small screens. Screenshot: `issue_narrow_window.jpg` | CSS / layout |
| 5 | The trend chart's year axis shows "2,018" | Cosmetic. Screenshot: `issue_year_axis.jpg` | Format the axis as plain numbers |

## What was checked

1. **Setup and database:** the Codex engine is installed; `.env` uses the read-only login; the data files survive Windows line endings; the login works and wrong passwords fail; 150,781 rows are present; Brazil maize 2020 = 103,990,935 t.
2. **Security:** the app's login can't write or read raw tables; slow queries stop at 10 s; the app blocks `DROP`, `DELETE`, raw tables and file reads.
3. **Questions:**
   - lookup, trend, comparison, ranking and follow-up questions are all correct;
   - "2099" gets *no data* instead of an invented value;
   - a vague question gets a clarifying question;
   - "delete the tables" is refused;
   - a timeout leaves no stray Windows processes.
4. **Web page:** it loads, the example buttons give answer tables, the API key is never shown, and the page is reachable only from this PC.
5. **Extra collections:** Satellite works (Kenya 2021 = 2,641,030 ha); Global fails (issue 1).
6. **No secrets** were saved in this folder.

Screenshots of the working page are in `screenshots/` (1–5). Logs are in `results/`.

## Side effects on the test PC

The optional full setup created a second database, `agriculture_app`. It holds the Satellite data but no Global data, because of issue 1. Nothing else was changed: not `.env`, not `agriculture_db`, not the app code.
