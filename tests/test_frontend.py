"""UI interaction checks with a test-only backend; live grounding is tested separately."""

import sys
from pathlib import Path
from types import ModuleType

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "frontend" / "app.py"


@pytest.fixture(autouse=True)
def isolated_ui_configuration(monkeypatch, tmp_path):
    """A developer's installed collections must not alter UI test assumptions."""
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    for name in (
        "CODEX_DB_DSN",
        "CODEX_DB_VIEW",
        "CODEX_DB_COLLECTIONS",
        "CODEX_DB_MODEL",
        "CODEX_DB_MODEL_URL",
        "CODEX_DB_MODEL_API_KEY",
    ):
        monkeypatch.delenv(name, raising=False)


def install_backend(monkeypatch, answer):
    calls = []

    class StubAgent:
        @classmethod
        def from_env(cls):
            return cls()

        def ask(self, question, history, on_progress):
            calls.append((question, history))
            on_progress("Reading database results")
            return answer

    module = ModuleType("codex_db.agent")
    module.DatabaseAgent = StubAgent
    monkeypatch.setitem(sys.modules, "codex_db.agent", module)
    return calls


def test_startup_and_whitespace_do_not_start_model(monkeypatch):
    calls = install_backend(monkeypatch, {})
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception
    assert app.title[0].value == "Agriculture Query"
    assert "Six-country collection" in app.sidebar.markdown[0].value
    app.chat_input[0].set_value("   ").run()
    assert not app.exception
    assert calls == []


def test_grounded_result_and_followup_history(monkeypatch):
    calls = install_backend(
        monkeypatch,
        {
            "status": "ok",
            "answer": "Returned one record from FAOSTAT.",
            "data": [{"country": "Brazil", "year": 2022, "value": 25, "unit": "t"}],
            "warnings": ["Only the six-country collection was searched."],
            "trace": [
                {
                    "tool": "execute_sql",
                    "arguments": {
                        "query": "SELECT year, value, unit FROM country_agricultural LIMIT 1"
                    },
                    "result": {"row_count": 1},
                    "duration_ms": 12,
                }
            ],
        },
    )
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.chat_input[0].set_value("Maize production in Brazil in 2022").run()
    assert not app.exception
    assert len(app.dataframe) == 1
    assert app.dataframe[0].value.iloc[0]["unit"] == "t"
    assert "six-country" in app.warning[0].value
    assert any(
        expander.label == "Query details and database evidence"
        for expander in app.expander
    )
    assert "SELECT year" in app.code[0].value
    app.chat_input[0].set_value("And in 2021?").run()
    assert calls[1][1][0] == {
        "role": "user",
        "content": "Maize production in Brazil in 2022",
    }
    assert calls[1][1][1]["role"] == "assistant"
    app.sidebar.button[0].click().run()
    assert not app.session_state["turns"]
    assert len(app.dataframe) == 0


def test_clarification_and_failure_release_busy_state(monkeypatch):
    install_backend(
        monkeypatch,
        {
            "status": "needs_clarification",
            "answer": "Which year should I use?",
            "data": [],
            "warnings": [],
            "trace": [],
        },
    )
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.chat_input[0].set_value("Compare maize").run()
    assert not app.exception
    assert any("Which year" in message.value for message in app.info)
    assert app.session_state["busy"] is False

    class BrokenAgent:
        @classmethod
        def from_env(cls):
            raise RuntimeError("postgresql://secret:password@private-host/db")

    module = ModuleType("codex_db.agent")
    module.DatabaseAgent = BrokenAgent
    monkeypatch.setitem(sys.modules, "codex_db.agent", module)
    app.chat_input[0].set_value("Try again").run()
    assert not app.exception
    assert "unavailable" in app.error[0].value
    assert "password" not in app.error[0].value
    assert app.session_state["busy"] is False


def test_no_data_is_explicit_and_global_scope_is_not_called_countries(monkeypatch):
    monkeypatch.setenv("CODEX_DB_VIEW", "agricultural_data")
    install_backend(
        monkeypatch,
        {
            "status": "no_data",
            "answer": "There are no matching observations.",
            "data": [],
            "warnings": [],
            "trace": [],
        },
    )
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert "All FAOSTAT areas" in app.sidebar.markdown[0].value
    assert any("geographic aggregates" in text.value for text in app.sidebar.caption)
    app.chat_input[0].set_value("Wheat production in 1900").run()
    assert not app.exception
    assert len(app.dataframe) == 0
    assert any("no matching" in message.value for message in app.info)


def test_first_screen_honors_dotenv_scope(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.delenv("CODEX_DB_VIEW", raising=False)
    (tmp_path / ".env").write_text("CODEX_DB_VIEW=agricultural_data\n")
    calls = install_backend(monkeypatch, {})
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception
    assert "All FAOSTAT areas" in app.sidebar.markdown[0].value
    assert calls == []


def test_real_factory_missing_credentials_is_safe(monkeypatch, tmp_path):
    # Exercise the actual factory without accessing .env from the developer's
    # checkout, existing credentials, a database, or the model endpoint.
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.delenv("CODEX_DB_DSN", raising=False)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.chat_input[0].set_value("Show wheat production in India in 2020").run()
    assert not app.exception
    assert "unavailable" in app.error[0].value
    assert app.session_state["busy"] is False


def test_real_factory_missing_engine_does_not_expose_connection(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.setenv(
        "CODEX_DB_DSN", "postgresql://reader:private-password@invalid/db"
    )
    monkeypatch.setenv("CODEX_DB_BINARY", str(tmp_path / "missing-engine"))
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.chat_input[0].set_value("Show wheat production in India in 2020").run()
    assert not app.exception
    assert len(app.error) == 1
    assert "private-password" not in app.error[0].value
    assert app.session_state["busy"] is False


def test_submission_redraws_disabled_input_then_runs_once(monkeypatch):
    rendered_disabled = []
    disabled_during_request = []
    original_chat_input = st.chat_input

    def tracking_chat_input(*args, **kwargs):
        rendered_disabled.append(kwargs.get("disabled", False))
        return original_chat_input(*args, **kwargs)

    monkeypatch.setattr(st, "chat_input", tracking_chat_input)

    class CheckingAgent:
        @classmethod
        def from_env(cls):
            return cls()

        def ask(self, question, history, on_progress):
            disabled_during_request.append(rendered_disabled[-1])
            assert st.session_state.busy is True
            return {
                "status": "needs_clarification",
                "answer": "Which unit?",
                "data": [],
                "warnings": [],
                "trace": [],
            }

    module = ModuleType("codex_db.agent")
    module.DatabaseAgent = CheckingAgent
    monkeypatch.setitem(sys.modules, "codex_db.agent", module)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    next(button for button in app.button if button.label == "Look up").click().run()
    assert not app.exception
    assert disabled_during_request == [True]
    assert app.chat_input[0].disabled is False
    assert app.session_state["pending_question"] is None
    assert len(app.session_state["turns"]) == 1


def test_collection_switch_clears_history_and_selects_isolated_backend(
    monkeypatch, tmp_path
):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.setenv("CODEX_DB_VIEW", "country_agricultural")
    monkeypatch.setenv(
        "CODEX_DB_COLLECTIONS", "country_agricultural,satellite_agricultural"
    )
    calls = []

    class CollectionAgent:
        def __init__(self, view):
            self.view = view

        @classmethod
        def from_env(cls, *, view=None):
            return cls(view or "country_agricultural")

        def ask(self, question, history, on_progress):
            calls.append((self.view, question, history))
            return {
                "status": "ok",
                "answer": "Recorded area from the selected collection.",
                "data": [{"country": "Kenya", "value": 2641030, "unit": "ha"}],
                "warnings": [],
                "trace": [],
            }

    module = ModuleType("codex_db.agent")
    module.DatabaseAgent = CollectionAgent
    monkeypatch.setitem(sys.modules, "codex_db.agent", module)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    app.chat_input[0].set_value("First collection question").run()
    assert len(app.session_state["turns"]) == 1
    assert calls[0][0] == "country_agricultural"

    app.sidebar.selectbox[0].select("satellite_agricultural").run()
    assert not app.exception
    assert app.session_state["turns"] == []
    assert len(app.dataframe) == 0
    assert "Satellite land cover" in app.sidebar.markdown[0].value
    assert any("not a named crop" in text.value for text in app.sidebar.caption)
    assert calls == [("country_agricultural", "First collection question", [])]

    next(button for button in app.button if button.label == "Look up").click().run()
    assert not app.exception
    assert calls[-1][0] == "satellite_agricultural"
    assert calls[-1][2] == []
    assert "WorldCover" in calls[-1][1]
    assert any("satellite-derived" in text.value for text in app.caption)

    app.sidebar.selectbox[0].select("country_agricultural").run()
    app.chat_input[0].set_value("Back to original source").run()
    assert calls[-1] == ("country_agricultural", "Back to original source", [])


def test_default_satellite_collection_uses_satellite_examples(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.setenv("CODEX_DB_VIEW", "satellite_agricultural")
    monkeypatch.delenv("CODEX_DB_COLLECTIONS", raising=False)
    calls = install_backend(monkeypatch, {})
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception
    assert len(app.sidebar.selectbox) == 0
    assert "Satellite land cover" in app.sidebar.markdown[0].value
    assert any("land-cover areas" in text.value for text in app.sidebar.caption)
    assert next(button for button in app.button if button.label == "Look up").help
    assert calls == []


def test_unknown_collection_configuration_stops_before_model(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.setenv("CODEX_DB_VIEW", "country_agricultural")
    monkeypatch.setenv("CODEX_DB_COLLECTIONS", "country_agricultural,pg_roles")
    calls = install_backend(monkeypatch, {})
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception
    assert "Unknown data collection" in app.error[0].value
    assert len(app.chat_input) == 0
    assert calls == []
