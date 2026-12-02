"""9. Runs last: no API key or password was written into this folder's outputs."""

import os
from pathlib import Path

from conftest import settings

FOLDER = Path(__file__).resolve().parents[1]


def test_no_secrets_in_saved_files():
    config = settings()
    key = config.get("CODEX_DB_MODEL_API_KEY")
    password = config["CODEX_DB_DSN"].split("password=")[1].split()[0]
    needles = [n for n in (key, f"password={password}",
                           f"password={os.environ.get('WT_ADMIN_PASSWORD', '')}") if n and not n.endswith("=")]
    leaks = [str(p.relative_to(FOLDER)) for p in FOLDER.rglob("*")
             if p.is_file() and p.suffix not in {".py", ".jpg", ".pyc"}
             and any(n in p.read_text(encoding="utf-8", errors="ignore") for n in needles)]
    assert leaks == []
