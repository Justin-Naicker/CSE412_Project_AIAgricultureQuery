"""Browser-session model setup; credentials are never written to shared config."""

from __future__ import annotations

import os
from pathlib import Path
from urllib.parse import urlsplit

import streamlit as st

from codex_db.model_settings import (
    ModelSettings,
    load_model_settings,
    load_project_config,
    resolve_model_settings,
    validate_model_settings,
)

SESSION_SETTINGS = "model_setup_override"
TEST_PENDING = "model_setup_test_pending"
TEST_RESULT = "model_setup_test_result"
TEST_VIEW = "model_setup_test_view"
CLEAR_KEY_INPUT = "model_setup_clear_key_input"
PROVIDERS = {
    "DeepSeek API": "deepseek",
    "Local Ollama": "local",
    "Other Responses API": "custom",
}


def _reset_session() -> None:
    # Runs as a widget callback before the next render, so password widget state
    # can be removed without copying a secret into another visible field.
    for key in list(st.session_state):
        if str(key).startswith("model_setup_"):
            del st.session_state[key]
    st.session_state.turns = []
    st.session_state.pending_question = None
    st.session_state.busy = False


def _provider_label(settings: ModelSettings) -> str:
    host = urlsplit(settings.base_url).hostname
    if host == "api.deepseek.com":
        return "DeepSeek API"
    if host in {"127.0.0.1", "localhost", "::1"}:
        return "Local Ollama"
    return "Other Responses API"


def _verified_test(result: dict) -> bool:
    if result.get("status") != "ok" or not result.get("data"):
        return False
    discovery = set()
    latest = None
    verified = False
    for event in result.get("trace", []):
        name, evidence = event.get("tool"), event.get("result", {})
        if name in {"get_database_schema", "search_metadata"} and not evidence.get(
            "error"
        ):
            discovery.add(name)
        if name == "execute_sql":
            latest = (
                evidence
                if not evidence.get("error")
                and discovery == {"get_database_schema", "search_metadata"}
                else None
            )
            verified = False
        if (
            name == "verify_result"
            and latest is not None
            and evidence.get("result_id") == latest.get("result_id")
        ):
            verified = evidence.get("passed") is True and not evidence.get("error")
    return bool(
        discovery == {"get_database_schema", "search_metadata"}
        and latest
        and latest.get("result_id")
        and latest.get("rows") == result["data"]
        and not latest.get("truncated")
        and verified
    )


def _run_test(view: str, settings: ModelSettings) -> None:
    question = (
        "What was Kenya's Herbaceous crops area from WorldCover in 2021? "
        "Return country, product, measurement, year, value and unit."
        if view == "satellite_agricultural"
        else "What was Brazil's maize (corn) production in 2020? "
        "Return country, product, measurement, year, value and unit."
    )
    try:
        from codex_db.agent import DatabaseAgent

        validate_model_settings(settings)
        with st.status("Testing the model and database...", expanded=True) as progress:
            result = DatabaseAgent.from_env(view=view, model_settings=settings).ask(
                question, history=[], on_progress=progress.write
            )
            passed = _verified_test(result)
            progress.update(
                label="Connection test passed"
                if passed
                else "Connection test did not pass",
                state="complete" if passed else "error",
                expanded=False,
            )
        # Do not persist or display arbitrary provider responses at this setup
        # boundary. Real result evidence remains available in normal chat queries.
        st.session_state[TEST_RESULT] = (
            "success" if passed else "error",
            "The model completed a verified database query. You can ask questions below."
            if passed
            else "The test did not complete a verified query. Check the model settings, internet or local model service, database reader and project engine.",
        )
    except Exception:  # noqa: BLE001 -- never expose credentials from unexpected provider errors.
        st.session_state[TEST_RESULT] = (
            "error",
            "The connection test could not finish. Check the model settings, database setup and installed project engine; then retry.",
        )
    finally:
        st.session_state[TEST_PENDING] = False
        st.session_state.busy = False


def render_model_setup(selected_view: str) -> ModelSettings | None:
    """Draw opt-in setup and return only this browser session's model override."""
    if st.session_state.pop(CLEAR_KEY_INPUT, False):
        st.session_state["model_setup_api_key"] = ""
    if st.session_state.get(TEST_VIEW, selected_view) != selected_view:
        st.session_state.pop(TEST_RESULT, None)
    st.session_state[TEST_VIEW] = selected_view
    root = Path(os.environ.get("CODEX_DB_ROOT", Path.cwd())).expanduser().resolve()
    deployment_has_model = False
    try:
        deployment_has_model = bool(load_project_config(root).get("CODEX_DB_MODEL"))
        configured = load_model_settings(root)
        active = st.session_state.get(SESSION_SETTINGS, configured)
        validate_model_settings(active)
        safe_active = True
    except (OSError, ValueError):
        configured = ModelSettings(
            model="deepseek-flash", base_url="https://api.deepseek.com", api_key=None
        )
        active = st.session_state.get(SESSION_SETTINGS, configured)
        safe_active = False

    fresh_setup = SESSION_SETTINGS not in st.session_state and not deployment_has_model
    ready = (
        safe_active
        and not fresh_setup
        and not (
            urlsplit(active.base_url).hostname == "api.deepseek.com"
            and not active.api_key
        )
    )
    busy = st.session_state.get("busy", False)
    with st.expander("Model setup", expanded=not ready):
        st.markdown("**1. Prepare this computer**")
        st.caption(
            "Install the app's project engine and PostgreSQL database first. "
            "Follow docs/DATABASE_UPGRADE.md or docs/WINDOWS.md in the repository. "
            "A model API key does not create or share a database."
        )
        st.markdown("**2. Connect a model**")
        st.caption(
            "Choose DeepSeek for an API connection, or use an available local Ollama model. "
            "Other endpoints must support the Responses API and tool calls."
        )
        if safe_active and not fresh_setup:
            source = (
                "This browser session"
                if SESSION_SETTINGS in st.session_state
                else "Project configuration"
            )
            st.caption(f"Active model: {active.model} | {active.base_url} | {source}")
        else:
            st.info(
                "Choose a provider below to finish model setup. Existing database settings are retained."
            )

        label = st.selectbox(
            "Model provider",
            list(PROVIDERS),
            index=list(PROVIDERS).index(_provider_label(active))
            if safe_active and not fresh_setup
            else 0,
            key="model_setup_provider",
            disabled=busy,
        )
        provider = PROVIDERS[label]
        same_provider = safe_active and label == _provider_label(active)
        default_model = (
            active.model
            if same_provider
            else (
                "deepseek-flash"
                if provider == "deepseek"
                else "qwen3.6:35b-a3b-q8_0"
                if provider == "local"
                else ""
            )
        )
        default_url = (
            active.base_url
            if same_provider
            else (
                "http://127.0.0.1:11434/v1"
                if provider == "local"
                else "https://api.deepseek.com"
                if provider == "deepseek"
                else ""
            )
        )
        with st.form("model_setup_form", clear_on_submit=True):
            model = st.text_input(
                "Model name",
                value=default_model,
                key=f"model_setup_{provider}_model",
                disabled=busy,
            )
            base_url = st.text_input(
                "API base URL",
                value=default_url,
                key=f"model_setup_{provider}_url",
                disabled=busy or provider == "deepseek",
            )
            entered_key = st.text_input(
                "API key",
                type="password",
                key="model_setup_api_key",
                disabled=busy or provider == "local",
                help="Never prefilled. Leave blank to keep an existing key only for the same endpoint. Local Ollama does not receive an API key.",
            )
            st.caption(
                "Settings entered here stay in this browser session on the app server. "
                "They do not change .env or another user's session. Keep keys out of screenshots. "
                "Questions, conversation context, metadata and result rows are sent to the chosen model service."
            )
            submitted = st.form_submit_button("Apply session settings", disabled=busy)
        if submitted:
            try:
                updated = resolve_model_settings(
                    provider={
                        "deepseek": "DeepSeek",
                        "local": "Local Ollama",
                        "custom": "Other Responses API",
                    }[provider],
                    model=model,
                    base_url=base_url,
                    entered_key=entered_key,
                    previous=active,
                )
            except ValueError:
                st.error(
                    "Model settings were not applied. Check the model name, endpoint and required API key. Remote endpoints must use HTTPS; local HTTP is allowed only on loopback."
                )
            else:
                st.session_state[SESSION_SETTINGS] = updated
                st.session_state[CLEAR_KEY_INPUT] = True
                st.session_state.pop(TEST_RESULT, None)
                st.session_state.turns = []
                st.session_state.pending_question = None
                st.rerun()

        st.markdown("**3. Test, then ask questions**")
        st.caption(
            "Apply changed settings first. The test below runs one real database question "
            "using the active model and selected data collection. API usage may incur charges. "
            "It does not modify the database or run automatically."
        )
        if st.button(
            "Run model + database test",
            key="model_setup_test",
            disabled=busy or not ready,
        ):
            st.session_state[TEST_PENDING] = True
            st.session_state.busy = True
            st.rerun()
        if st.session_state.get(TEST_PENDING):
            _run_test(selected_view, active)
            st.rerun()
        feedback = st.session_state.get(TEST_RESULT)
        if feedback:
            getattr(st, feedback[0])(feedback[1])
        st.button(
            "Reset session settings",
            key="model_setup_reset",
            on_click=_reset_session,
            disabled=busy,
        )
        st.caption(
            "Reset clears the session key, setup inputs and conversation, then restores the "
            "project's existing configuration. It does not remove a key saved in .env. "
            "After a successful test, collapse Model setup before recording."
        )
    return st.session_state.get(SESSION_SETTINGS)
