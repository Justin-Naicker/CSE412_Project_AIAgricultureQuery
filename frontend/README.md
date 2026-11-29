# Thin Streamlit interface

After the root setup, run `uv run codex-db --ui` from the repository root.
The UI calls the shared Python agent API directly, with examples, bounded chat
history, submission locking, progress, results, suitable trend charts, and an
expandable actual SQL/tool trace. No fixture or mock backend is used by the app.

The default collection and all rankings cover the six supported countries.
Database availability varies by product, measurement and year. Do not present
missing observations as zero or as a forecast.
