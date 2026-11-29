# Validation

From the configured repository root:

```sh
uv run pytest -q
uv run python scripts/evaluate.py --live --output artifacts/evaluation.json
```

Offline tests cover SQL guard evasions, result ownership, failed/stale verification,
state/environment isolation, safe error handling and Streamlit interactions.
Set `CODEX_DB_TEST_DSN` to a real dedicated reader to enable live database checks.
The optional `CODEX_DB_TEST_ADMIN_DSN` test verifies that the agent rejects an
administrator; it does not use that account to run model-generated queries.

The explicit live evaluator runs 20 project cases serially. It checks original
values/units/order against independent reference SQL and requires actual tool
evidence. It retains failures and writes evidence to ignored `artifacts/`.
These are project acceptance cases, not a supplied grader test suite.
