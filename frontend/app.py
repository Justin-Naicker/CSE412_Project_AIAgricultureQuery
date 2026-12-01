"""Thin browser interface. Run: streamlit run frontend/app.py."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from codex_db.collections import COLLECTIONS, configured_views
from codex_db.model_settings import load_project_config
from codex_db.model_setup_ui import render_model_setup

MAX_TURNS = 8
SAMPLES = (
    ("Look up", "What was maize production in Brazil in 2022? Include the unit."),
    ("Compare", "Compare wheat production in India and China in 2022."),
    (
        "Explore a trend",
        "Show maize yield in Kenya from 2018 to 2022, with a value for each year.",
    ),
    (
        "Rank countries",
        "Rank the six supported countries by wheat production in 2022, highest first.",
    ),
)
TRACE_KEYS = (
    "tool",
    "name",
    "arguments",
    "sql",
    "result_id",
    "row_count",
    "truncated",
    "status",
    "error",
    "columns",
    "rows",
    "result",
    "verification",
    "duration_ms",
)


def _scope(view: str | None = None) -> tuple[str, str]:
    # Match DatabaseAgent.from_env before drawing the first screen. No model or
    # database connection is needed to identify the configured collection.
    root = Path(os.environ.get("CODEX_DB_ROOT", Path.cwd())).expanduser().resolve()
    values = load_project_config(root)
    selected = view or values.get("CODEX_DB_VIEW", "country_agricultural")
    profile = COLLECTIONS.get(selected)
    if profile is None:
        return "Unknown collection", "Check CODEX_DB_VIEW before querying."
    return profile["title"], profile["detail"]


def _safe_trace(trace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Display tool evidence only, never opaque model events or private reasoning."""
    return [
        {key: item[key] for key in TRACE_KEYS if key in item}
        for item in trace
        if isinstance(item, dict) and any(key in item for key in TRACE_KEYS)
    ]


def _chart(rows: list[dict[str, Any]]) -> None:
    """Plot only when the result has an unambiguous year/value grain and unit."""
    frame = pd.DataFrame(rows)
    if not {"year", "value", "unit"}.issubset(frame.columns):
        return
    if frame.empty or frame["unit"].isna().any() or frame["unit"].nunique() != 1:
        return
    if "measurement" in frame and frame["measurement"].nunique() != 1:
        return
    frame["year"] = pd.to_numeric(frame["year"], errors="coerce")
    frame["value"] = pd.to_numeric(frame["value"], errors="coerce")
    if frame[["year", "value"]].isna().any().any() or frame["year"].nunique() < 2:
        return
    groups = [key for key in ("country", "product") if key in frame]
    if groups:
        frame["series"] = frame[groups].astype(str).agg(" / ".join, axis=1)
    else:
        frame["series"] = "Value"
    if frame["series"].nunique() > 8 or frame.duplicated(["year", "series"]).any():
        return
    st.caption(f"Trend - {frame['unit'].iloc[0]}")
    st.line_chart(
        frame.pivot(index="year", columns="series", values="value").sort_index(),
        x_label="Year",
        y_label=str(frame["unit"].iloc[0]),
    )


def _render_result(result: dict[str, Any], view: str = "country_agricultural") -> None:
    status = result.get("status", "error")
    answer = str(result.get("answer") or "No answer was returned. Try again.")
    if status == "error":
        st.error(answer)
    elif status == "needs_clarification":
        st.info(answer)
    elif status == "no_data":
        st.info(answer)
        st.caption(
            "No matching records were found. Try another product, country, or year."
        )
    else:
        st.markdown(answer)
    for warning in result.get("warnings", []):
        st.warning(str(warning))
    rows = result.get("data", [])
    if rows:
        _chart(rows)
        st.dataframe(rows, hide_index=True, width="stretch")
        source = COLLECTIONS[view]["source"]
        for event in result.get("trace", []):
            if event.get("tool") == "execute_sql" and event.get("result", {}).get(
                "source"
            ):
                source = event["result"]["source"]
        st.caption(f"{len(rows):,} displayed rows | Source: {source}")
    evidence = _safe_trace(result.get("trace", []))
    if evidence:
        with st.expander("Query details and database evidence"):
            st.caption(
                "Actual tool calls and returned evidence. Expand to inspect the SQL and checks."
            )
            for item in evidence:
                sql = item.get("sql")
                if not sql and isinstance(item.get("result"), dict):
                    sql = item["result"].get("sql")
                if not sql and isinstance(item.get("arguments"), dict):
                    sql = item["arguments"].get("query")
                if sql:
                    st.code(str(sql), language="sql")
                st.json(item, expanded=False)


def main() -> None:
    st.set_page_config(page_title="Agriculture Query", page_icon="🌱", layout="wide")
    st.html(Path(__file__).with_name("notebook.html"))
    # Load this checkout's configuration before selecting a collection.
    root = Path(os.environ.get("CODEX_DB_ROOT", Path.cwd())).expanduser().resolve()
    configuration = load_project_config(root)
    default_view = configuration.get("CODEX_DB_VIEW", "country_agricultural")
    try:
        views = configured_views(
            default_view, configuration.get("CODEX_DB_COLLECTIONS")
        )
    except ValueError:
        st.error("Unknown data collection. Check CODEX_DB_COLLECTIONS.")
        return
    with st.sidebar:
        st.subheader("Data collection")
        selected_view = views[0]
        if len(views) > 1:
            selected_view = st.selectbox(
                "Choose a data source",
                views,
                index=views.index(default_view) if default_view in views else 0,
                format_func=lambda view: COLLECTIONS[view]["title"],
                disabled=st.session_state.get("busy", False),
            )
        scope_title, scope_detail = _scope(selected_view)
        st.markdown(f"**{scope_title}**")
        st.caption(scope_detail)
        st.caption(
            f"Source: {COLLECTIONS[selected_view]['source']}. Answers use database records; missing data is not filled in."
        )
        st.divider()
        st.caption(
            "For a precise answer, include a product, measurement, country, and year or year range."
        )
        reset = st.button(
            "Clear conversation", disabled=st.session_state.get("busy", False)
        )
        st.caption(
            f"The most recent {MAX_TURNS} exchanges are retained in this browser session."
        )

    changed_collection = (
        st.session_state.get("collection", selected_view) != selected_view
    )
    st.session_state.collection = selected_view
    if "turns" not in st.session_state or reset or changed_collection:
        st.session_state.turns = []
    if "busy" not in st.session_state:
        st.session_state.busy = False
    if "pending_question" not in st.session_state or changed_collection:
        st.session_state.pending_question = None

    model_settings = render_model_setup(selected_view)

    with st.container(key="notebook_intro"):
        st.title("Agriculture Query", anchor=False)
        st.write("Ask questions in natural language, compare reporting areas, and explore trends in real agricultural data.")
    if not st.session_state.turns:
        if selected_view != "normalized_agricultural":
            with st.container(key="notebook_metrics"):
                st.metric("Active collection", scope_title)
        st.subheader("What would you like to explore?", anchor=False)

    samples = SAMPLES
    if selected_view == "normalized_agricultural":
        samples = (
            (
                "Look up",
                "What was the percentage change in Brazil's maize production from 2020 to 2021? Return start_value, end_value, change_percent, and unit.",
            ),
            (
                "Compare",
                "Compare sugar cane yield in India and Brazil for the latest 15 calendar years ending at the latest common observed year. State the chosen range and return country, year, value, unit.",
            ),
            (
                "Explore a trend",
                "Show green coffee yield in Colombia from 2000 through the latest recorded year, ordered by year. Include year, value, and unit.",
            ),
            (
                "Rank countries",
                "Rank the top 10 country reporting areas by wheat production in 2021, largest first. Include country, value, unit.",
            ),
        )
    if selected_view == "satellite_agricultural":
        samples = (
            (
                "Look up",
                "What was the satellite-derived Herbaceous crops area in Kenya in 2021 from WorldCover? Include the unit.",
            ),
            (
                "Compare",
                "Compare Herbaceous crops area from WorldCover for India and Brazil in 2021.",
            ),
            (
                "Check coverage",
                "Which countries and years are available in the satellite land-cover collection?",
            ),
            (
                "Rank areas",
                "Rank the imported countries by Herbaceous crops area from WorldCover in 2021.",
            ),
        )
    sample_question = None
    with st.container(key="notebook_prompts"):
        for column, (label, question), icon in zip(
            st.columns(len(samples)), samples, ("⌕", "⇄", "↗", "≡"), strict=True
        ):
            with column:
                st.markdown(f"**{icon}**")
                if st.button(label, help=question, disabled=st.session_state.busy, width="stretch"):
                    sample_question = question
                st.caption(question)

    for turn in st.session_state.turns:
        with st.chat_message("user"):
            st.markdown(turn["question"])
        with st.chat_message("assistant"):
            _render_result(turn["result"], selected_view)

    typed = st.chat_input(
        "Ask about a crop, country, or year...", disabled=st.session_state.busy
    )
    question = st.session_state.pending_question
    if question is None:
        submitted = sample_question or typed
        if not submitted or not submitted.strip() or st.session_state.busy:
            return
        st.session_state.pending_question = submitted.strip()
        st.session_state.busy = True
        # Redraw disabled controls before starting the synchronous model request.
        st.rerun()
    history: list[dict[str, str]] = []
    for turn in st.session_state.turns[-MAX_TURNS:]:
        history.extend(
            [
                {"role": "user", "content": turn["question"]},
                {"role": "assistant", "content": str(turn["result"].get("answer", ""))},
            ]
        )
    with st.chat_message("user"):
        st.markdown(question)
    try:
        with st.chat_message("assistant"):
            with st.status("Checking the database...", expanded=True) as progress:
                try:
                    from codex_db.agent import DatabaseAgent

                    if model_settings is not None:
                        agent = DatabaseAgent.from_env(
                            view=selected_view, model_settings=model_settings
                        )
                    else:
                        agent = (
                            DatabaseAgent.from_env()
                            if selected_view == default_view
                            else DatabaseAgent.from_env(view=selected_view)
                        )
                    result = agent.ask(
                        question, history=history, on_progress=progress.write
                    )
                except Exception:  # noqa: BLE001 - UI boundary must redact unexpected provider errors.
                    # Keep connection strings, credentials, and provider errors out of the page.
                    logging.getLogger(__name__).error(
                        "Database agent request failed; inspect configured runtime health."
                    )
                    result = {
                        "status": "error",
                        "answer": "The database agent is unavailable. Check the local runtime configuration and try again.",
                        "data": [],
                        "warnings": [],
                        "trace": [],
                    }
                progress.update(
                    label="Request finished"
                    if result.get("status") != "error"
                    else "Request could not finish",
                    state="complete" if result.get("status") != "error" else "error",
                    expanded=False,
                )
            _render_result(result, selected_view)
        st.session_state.turns = (
            st.session_state.turns + [{"question": question, "result": result}]
        )[-MAX_TURNS:]
    finally:
        st.session_state.busy = False
        st.session_state.pending_question = None
    # Restore the inputs after completion and render the stored answer once.
    st.rerun()


if __name__ == "__main__":
    main()
