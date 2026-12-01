"""Credential isolation and endpoint binding for browser-session overrides."""

import os

import pytest

from codex_db.agent import DatabaseAgent
from codex_db.model_settings import (
    ModelSettings,
    load_model_settings,
    resolve_model_settings,
    validate_model_settings,
)


def test_private_defaults_do_not_export_key_or_expose_it_in_repr(monkeypatch, tmp_path):
    monkeypatch.delenv("CODEX_DB_MODEL_API_KEY", raising=False)
    monkeypatch.delenv("CODEX_DB_MODEL", raising=False)
    monkeypatch.delenv("CODEX_DB_MODEL_URL", raising=False)
    (tmp_path / ".env").write_text(
        "CODEX_DB_MODEL=deepseek-flash\nCODEX_DB_MODEL_URL=https://api.deepseek.com\nCODEX_DB_MODEL_API_KEY=fixture-secret\n"
    )
    settings = load_model_settings(tmp_path)
    assert settings.api_key == "fixture-secret"
    assert "fixture-secret" not in repr(settings)
    assert "CODEX_DB_MODEL_API_KEY" not in os.environ


def test_key_reuse_is_bound_to_exact_endpoint_and_local_always_drops_it():
    old = ModelSettings("old", "https://api.deepseek.com/", "private-fixture")
    assert (
        resolve_model_settings("DeepSeek", "deepseek-flash", "ignored", "", old).api_key
        == "private-fixture"
    )
    assert (
        resolve_model_settings(
            "Other Responses API", "other", "https://different.example/v1", "", old
        ).api_key
        is None
    )
    assert (
        resolve_model_settings(
            "Other Responses API", "other", "https://api.deepseek.com/v1", "", old
        ).api_key
        is None
    )
    assert (
        resolve_model_settings(
            "Local Ollama",
            "qwen",
            "http://localhost:11434/v1",
            "accidental-cloud-key",
            old,
        ).api_key
        is None
    )


@pytest.mark.parametrize(
    "url",
    [
        "http://outside.example",
        "https://user:secret@example.com",
        "https://example.com?key=secret",
        "file:///tmp/model",
        "https://example.com/#secret",
        "https://example.com:99999",
        "https://example.com\n",
    ],
)
def test_bad_endpoints_fail_without_echoing_private_values(url):
    with pytest.raises(ValueError) as caught:
        validate_model_settings(ModelSettings("demo", url))
    assert "secret" not in str(caught.value)


def test_per_session_overrides_never_replace_the_deployment_key(monkeypatch, tmp_path):
    monkeypatch.setenv("CODEX_DB_ROOT", str(tmp_path))
    monkeypatch.setenv("CODEX_DB_DSN", "dbname=fixture user=reader")
    monkeypatch.setenv("CODEX_DB_MODEL_API_KEY", "deployment-fixture")
    monkeypatch.setenv("CODEX_DB_MODEL_URL", "https://deployment.example")
    monkeypatch.setenv("CODEX_DB_MODEL", "deployment-model")
    first = DatabaseAgent.from_env(
        model_settings=ModelSettings(
            "first", "https://api.deepseek.com", "first-fixture"
        )
    )
    second = DatabaseAgent.from_env(
        model_settings=ModelSettings("second", "http://localhost:11434/v1")
    )
    default = DatabaseAgent.from_env()
    assert first.api_key == "first-fixture"
    assert second.api_key is None
    assert default.api_key == "deployment-fixture"
    assert default.model == "deployment-model"
    assert not (tmp_path / ".env").exists()
