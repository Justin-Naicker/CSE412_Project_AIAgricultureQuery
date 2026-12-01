"""Explicit per-session model overrides; never modify shared process settings."""

from __future__ import annotations

import ipaddress
import os
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import dotenv_values

DEEPSEEK_URL = "https://api.deepseek.com"
LOCAL_URL = "http://127.0.0.1:11434/v1"
LOCAL_MODEL = "qwen3.6:35b-a3b-q8_0"


@dataclass(frozen=True)
class ModelSettings:
    model: str
    base_url: str
    api_key: str | None = field(default=None, repr=False)


def load_project_config(root: Path) -> dict[str, str | None]:
    """Read deployment values without exporting private configuration to globals."""
    return {**dotenv_values(root / ".env"), **os.environ}


def load_model_settings(root: Path) -> ModelSettings:
    """Read the deployment configuration without exporting secrets to os.environ."""
    values = load_project_config(root)
    return ModelSettings(
        model=values.get("CODEX_DB_MODEL") or LOCAL_MODEL,
        base_url=values.get("CODEX_DB_MODEL_URL") or LOCAL_URL,
        api_key=values.get("CODEX_DB_MODEL_API_KEY") or None,
    )


def validate_model_settings(settings: ModelSettings) -> ModelSettings:
    if (
        not isinstance(settings.model, str)
        or not settings.model.strip()
        or len(settings.model) > 200
    ):
        raise ValueError("Enter a model name of 1-200 characters.")
    if any(character.isspace() for character in settings.model):
        raise ValueError("The model name must not contain whitespace.")
    if (
        not isinstance(settings.base_url, str)
        or not settings.base_url
        or len(settings.base_url) > 2048
    ):
        raise ValueError("Enter the provider's API base URL.")
    if any(character.isspace() for character in settings.base_url):
        raise ValueError("The API base URL must not contain whitespace.")
    try:
        url = urlsplit(settings.base_url)
        port = url.port
        if url.scheme not in {"https", "http"} or not url.hostname or port == 0:
            raise ValueError
        if (
            url.username is not None
            or url.password is not None
            or url.query
            or url.fragment
        ):
            raise ValueError
        loopback = url.hostname.lower() == "localhost"
        try:
            loopback = loopback or ipaddress.ip_address(url.hostname).is_loopback
        except ValueError:
            pass
        if url.scheme == "http" and not loopback:
            raise ValueError
    except ValueError:
        raise ValueError(
            "Use an HTTPS base URL, or HTTP on localhost. Do not put credentials, query parameters or fragments in the URL."
        ) from None
    if settings.api_key is not None and (
        not isinstance(settings.api_key, str)
        or len(settings.api_key) > 4096
        or not settings.api_key
        or any(character.isspace() for character in settings.api_key)
    ):
        raise ValueError("Enter a nonempty API key without whitespace.")
    return ModelSettings(
        settings.model, settings.base_url.rstrip("/"), settings.api_key
    )


def resolve_model_settings(
    provider: str,
    model: str,
    base_url: str,
    entered_key: str,
    previous: ModelSettings,
) -> ModelSettings:
    """Reuse an existing key only for the exact same validated API base URL."""
    if provider == "DeepSeek":
        target_url = DEEPSEEK_URL
    elif provider in {"Local Ollama", "Other Responses API"}:
        target_url = base_url
    else:
        raise ValueError("Choose a supported model provider.")
    candidate = validate_model_settings(ModelSettings(model, target_url))
    # Local mode never carries a retained cloud key to a local server.
    key = None if provider == "Local Ollama" else (entered_key or None)
    if not key and provider != "Local Ollama" and previous.api_key:
        try:
            old = validate_model_settings(previous)
        except ValueError:
            old = None
        if old is not None and old.base_url == candidate.base_url:
            key = previous.api_key
    if provider == "DeepSeek" and not key:
        raise ValueError("Enter a DeepSeek API key for this browser session.")
    return validate_model_settings(ModelSettings(model, candidate.base_url, key))
