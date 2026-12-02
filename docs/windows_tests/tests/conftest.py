"""Shared setup. No passwords or keys are stored here:
- the read-only database connection comes from the private .env (CODEX_DB_DSN)
- the postgres admin password comes from $env:WT_ADMIN_PASSWORD
- the model API key stays in .env
"""

import json
import os
import re
import sys
from pathlib import Path

import pytest
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[3]
RESULTS = Path(__file__).resolve().parents[1] / "results"
RESULTS.mkdir(exist_ok=True)
sys.path.insert(0, str(ROOT / "src"))

# Request folders that already existed before this run.
OLD_REQUEST_DIRS = {p.name for p in (ROOT / ".runtime").glob("request-*")}


def pytest_configure(config):
    config.addinivalue_line("markers", "llm: makes real (paid) model API calls")


class SecretDsn(str):
    """Connection string that prints with the password hidden."""

    def __repr__(self):
        return repr(re.sub(r"password=\S+", "password=***", str(self)))


def settings() -> dict:
    values = {k: v for k, v in dotenv_values(ROOT / ".env").items() if v}
    values.update({k: v for k, v in os.environ.items() if k.startswith("CODEX_DB_")})
    return values


def dsn_with(dsn: str, **changes) -> SecretDsn:
    parts = dict(re.findall(r"(\w+)=(\S+)", dsn))
    parts.update(changes)
    return SecretDsn(" ".join(f"{k}={v}" for k, v in parts.items()))


@pytest.fixture(scope="session")
def reader_dsn():
    return SecretDsn(settings()["CODEX_DB_DSN"])


@pytest.fixture(scope="session")
def admin_dsn(reader_dsn):
    if not os.environ.get("WT_ADMIN_PASSWORD"):
        pytest.skip("set WT_ADMIN_PASSWORD")
    return dsn_with(reader_dsn, user="postgres", password=os.environ["WT_ADMIN_PASSWORD"])


def save(name: str, data) -> None:
    (RESULTS / f"{name}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
