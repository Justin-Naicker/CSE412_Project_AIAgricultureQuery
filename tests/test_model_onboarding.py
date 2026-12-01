"""Session-only model onboarding with fake tools; never calls a model provider."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from types import ModuleType

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "frontend/app.py"


@pytest.fixture(autouse=True)
def private_test_configuration(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    for name in tuple(os.environ):
        if name.startswith("CODEX_DB_") and name != "CODEX_DB_ROOT":
            monkeypatch.delenv(name, raising=False)


def verified_result():
    rows = [{"country": "Brazil", "year": 2020, "value": 103990935, "unit": "t"}]
    return {
        "status": "ok",
        "answer": "Recorded database value.",
        "data": rows,
        "warnings": [],
        "trace": [
            {
                "tool": "get_database_schema",
                "arguments": {},
                "result": {"view": "public.country_agricultural"},
            },
            {
                "tool": "search_metadata",
                "arguments": {"keywords": "Brazil maize"},
                "result": {"matches": {}},
            },
            {
                "tool": "execute_sql",
                "arguments": {
                    "query": "SELECT country,year,value,unit FROM country_agricultural"
                },
                "result": {
                    "result_id": "test-result",
                    "rows": rows,
                    "truncated": False,
                },
            },
            {
                "tool": "verify_result",
                "arguments": {"result_id": "test-result"},
                "result": {"result_id": "test-result", "passed": True},
            },
        ],
    }


def install_backend(monkeypatch, *, fail=False, unverified=False):
    calls = []

    class Backend:
        @classmethod
        def from_env(cls, **kwargs):
            instance = cls()
            instance.settings = kwargs.get("model_settings")
            return instance

        def ask(self, question, history, on_progress):
            calls.append(
                {"settings": self.settings, "question": question, "history": history}
            )
            if fail:
                raise RuntimeError(
                    "fixture-secret-do-not-show postgresql://reader:fixture-password@private/db"
                )
            result = verified_result()
            if unverified:
                result["trace"] = []
            return result

    module = ModuleType("codex_db.agent")
    module.DatabaseAgent = Backend
    monkeypatch.setitem(sys.modules, "codex_db.agent", module)
    return calls


def button(app, label):
    return next(item for item in app.button if item.label == label)


def field(app, label):
    return next(item for item in app.text_input if item.label == label)


def choose(app, provider):
    next(item for item in app.selectbox if item.label == "Model provider").select(
        provider
    ).run()
    assert not app.exception


def visible_text(app):
    return "\n".join(
        str(item.value)
        for kind in ("markdown", "caption", "error", "success", "info", "code")
        for item in getattr(app, kind)
    )


def test_configured_key_is_never_prefilled_and_apply_keeps_private_file(
    monkeypatch, tmp_path
):
    env_file = tmp_path / ".env"
    original = "CODEX_DB_DSN='dbname=fixture user=reader'\nCODEX_DB_MODEL=deepseek-flash\nCODEX_DB_MODEL_URL=https://api.deepseek.com\nCODEX_DB_MODEL_API_KEY=fixture-deployment-key\n"
    env_file.write_text(original)
    calls = install_backend(monkeypatch)
    before_env = dict(os.environ)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert not app.exception and calls == []
    assert field(app, "API key").value == ""
    assert field(app, "API key").proto.type == 1
    assert "fixture-deployment-key" not in visible_text(app)
    button(app, "Apply session settings").click().run()
    assert not app.exception and calls == []
    assert field(app, "API key").value == ""
    app.chat_input[0].set_value("A test database question").run()
    assert not app.exception
    assert calls[-1]["settings"].api_key == "fixture-deployment-key"
    assert calls[-1]["settings"].base_url == "https://api.deepseek.com"
    assert env_file.read_text() == original
    assert dict(os.environ) == before_env
    assert "fixture-deployment-key" not in visible_text(app)


def test_session_key_is_not_shared_and_local_mode_drops_it(monkeypatch, tmp_path):
    calls = install_backend(monkeypatch)
    before_env = dict(os.environ)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    choose(app, "DeepSeek API")
    field(app, "API key").set_value("fixture-session-only-key")
    button(app, "Apply session settings").click().run()
    assert not app.exception
    assert field(app, "API key").value == ""
    app.chat_input[0].set_value("Question using session credentials").run()
    assert calls[-1]["settings"].api_key == "fixture-session-only-key"
    assert "fixture-session-only-key" not in visible_text(app)
    assert not (tmp_path / ".env").exists()
    assert dict(os.environ) == before_env

    second = AppTest.from_file(str(APP), default_timeout=15).run()
    assert "model_setup_override" not in second.session_state
    assert field(second, "API key").value == ""
    second.chat_input[0].set_value("Separate browser session").run()
    assert calls[-1]["settings"] is None

    choose(app, "Local Ollama")
    button(app, "Apply session settings").click().run()
    assert not app.exception
    assert app.session_state["turns"] == []
    app.chat_input[0].set_value("Question using local model").run()
    assert calls[-1]["settings"].api_key is None
    assert calls[-1]["settings"].base_url == "http://127.0.0.1:11434/v1"


def test_changing_endpoint_does_not_forward_the_deployment_key(monkeypatch, tmp_path):
    original = (
        "CODEX_DB_MODEL=deepseek-flash\n"
        "CODEX_DB_MODEL_URL=https://api.deepseek.com\n"
        "CODEX_DB_MODEL_API_KEY=fixture-provider-bound-key\n"
    )
    env_file = tmp_path / ".env"
    env_file.write_text(original)
    calls = install_backend(monkeypatch)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    choose(app, "Other Responses API")
    field(app, "Model name").set_value("fixture-other-model")
    field(app, "API base URL").set_value("https://other.example.invalid")
    assert field(app, "API key").value == ""
    button(app, "Apply session settings").click().run()
    assert not app.exception
    app.chat_input[0].set_value("Other endpoint question").run()
    assert calls[-1]["settings"].base_url == "https://other.example.invalid"
    assert calls[-1]["settings"].api_key is None
    assert env_file.read_text() == original
    assert "fixture-provider-bound-key" not in visible_text(app)


def test_changing_provider_clears_an_unapplied_password_input(monkeypatch):
    calls = install_backend(monkeypatch)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    choose(app, "DeepSeek API")
    password = field(app, "API key").set_value("fixture-key-for-deepseek-only")
    assert password.value == "fixture-key-for-deepseek-only"
    choose(app, "Other Responses API")
    assert field(app, "API key").value == ""
    assert calls == []


def test_reset_clears_session_credentials_history_and_uses_project_defaults(
    monkeypatch,
):
    calls = install_backend(monkeypatch)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    choose(app, "DeepSeek API")
    field(app, "API key").set_value("fixture-key-to-clear")
    button(app, "Apply session settings").click().run()
    app.chat_input[0].set_value("Before reset").run()
    assert len(app.session_state["turns"]) == 1
    button(app, "Reset session settings").click().run()
    assert not app.exception
    assert "model_setup_override" not in app.session_state
    assert app.session_state["turns"] == []
    assert field(app, "API key").value == ""
    app.chat_input[0].set_value("After reset").run()
    assert calls[-1]["settings"] is None
    assert calls[-1]["history"] == []


def test_connection_test_is_explicit_and_requires_verified_tool_evidence(monkeypatch):
    calls = install_backend(monkeypatch)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    assert calls == []
    assert "may incur charges" in visible_text(app)
    assert button(app, "Run model + database test").disabled
    choose(app, "Local Ollama")
    button(app, "Apply session settings").click().run()
    button(app, "Run model + database test").click().run()
    assert not app.exception and len(calls) == 1
    assert any("verified database query" in item.value for item in app.success)
    assert app.session_state["turns"] == []
    assert app.session_state["busy"] is False


def test_changing_collection_clears_previous_connection_test_feedback(monkeypatch):
    monkeypatch.setenv("CODEX_DB_MODEL", "fixture-local-model")
    monkeypatch.setenv("CODEX_DB_VIEW", "country_agricultural")
    monkeypatch.setenv(
        "CODEX_DB_COLLECTIONS", "country_agricultural,satellite_agricultural"
    )
    calls = install_backend(monkeypatch)
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    button(app, "Run model + database test").click().run()
    assert not app.exception
    assert len(calls) == 1 and len(app.success) == 1
    app.sidebar.selectbox[0].select("satellite_agricultural").run()
    assert not app.exception
    assert len(app.success) == 0 and len(calls) == 1


@pytest.mark.parametrize("failure_mode", ["exception", "unverified"])
def test_connection_failure_is_redacted_and_never_claims_verified_success(
    monkeypatch, failure_mode
):
    calls = install_backend(
        monkeypatch,
        fail=failure_mode == "exception",
        unverified=failure_mode == "unverified",
    )
    app = AppTest.from_file(str(APP), default_timeout=15).run()
    choose(app, "Local Ollama")
    button(app, "Apply session settings").click().run()
    button(app, "Run model + database test").click().run()
    assert not app.exception and len(calls) == 1
    assert len(app.error) == 1 and len(app.success) == 0
    assert "fixture-secret" not in visible_text(app)
    assert "fixture-password" not in visible_text(app)
    assert app.session_state["busy"] is False
