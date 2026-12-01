"""Configure this checkout's private DeepSeek demo settings using hidden input.

No network calls, model charges, global Codex changes, or database changes.
Run in a terminal: uv run python scripts/configure_deepseek.py
"""

from __future__ import annotations

import getpass
import os
import sys
from pathlib import Path

from dotenv import set_key

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = {
    "CODEX_DB_MODEL_URL": "https://api.deepseek.com",
    "CODEX_DB_MODEL": "deepseek-flash",
}


def configure(root: Path, key: str) -> None:
    if not key or key != key.strip() or any(character.isspace() for character in key):
        raise ValueError("Enter a nonempty API key without whitespace.")
    env_file = root / ".env"
    if env_file.is_symlink() or (env_file.exists() and not env_file.is_file()):
        raise ValueError("Use a regular project-local .env file, not an alias.")
    # Set permissions before reading/writing any existing private configuration.
    if not env_file.exists():
        descriptor = os.open(env_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        os.close(descriptor)
    env_file.chmod(0o600)
    for name, value in {**SETTINGS, "CODEX_DB_MODEL_API_KEY": key}.items():
        set_key(str(env_file), name, value, quote_mode="always", encoding="utf-8")
    env_file.chmod(0o600)


def main() -> None:
    if not sys.stdin.isatty():
        raise SystemExit(
            "Run this command in an interactive terminal for hidden key input."
        )
    print(
        "Configure DeepSeek for this checkout only. Existing database settings are retained."
    )
    key = getpass.getpass("DeepSeek demo API key (hidden): ")
    try:
        configure(ROOT, key)
    except (OSError, ValueError):
        raise SystemExit(
            "Configuration was not completed. Check the key and private .env file."
        ) from None
    print("Saved private .env settings for deepseek-flash. No API request was made.")
    print(
        "Restart the app. Explicit shell environment settings take precedence over .env."
    )
    print(
        "Keep .env out of Git/screenshots. Native Windows end-to-end remains unverified."
    )


if __name__ == "__main__":
    main()
