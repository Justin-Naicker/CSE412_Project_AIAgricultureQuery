# Windows tests

These tests check that the app installs and works on Windows. **Results are in [REPORT.md](REPORT.md).**

| File | Checks |
| --- | --- |
| `tests/test_1_setup_and_database.py` | Install, database contents, read-only security, SQL blocking (no model calls) |
| `tests/test_2_questions.py` | Real questions through the AI: lookup, trend, compare, rank, follow-up, no data, clarification, safety, timeout clean-up |
| `tests/test_3_web_page.py` | The web page loads, shows answers, hides the API key, and is only reachable from this PC |
| `tests/test_4_extra_collections.py` | Optional Satellite and Global data in `agriculture_app` |
| `tests/test_9_no_secrets.py` | No key or password ended up in saved results |

## Run

From the repository root, in PowerShell, after the normal setup (`uv sync --extra dev`, `scripts/setup_engine.py`, restored database, `.env`):

```powershell
.\docs\windows_tests\run_windows_tests.ps1            # everything (about 15 paid model calls)
.\docs\windows_tests\run_windows_tests.ps1 -SkipLLM   # free, no model calls
```

The script asks for the `postgres` password. If it's blocked, run
`powershell -ExecutionPolicy Bypass -File docs\windows_tests\run_windows_tests.ps1`.

Results are written to `results/`. `screenshots/` holds pictures of the real web page.
