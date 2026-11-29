"""Terminal entry point for one grounded question or the thin browser UI."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from .agent import DatabaseAgent


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ask the agricultural database in plain language."
    )
    parser.add_argument("question", nargs="?")
    parser.add_argument(
        "--ui", action="store_true", help="start the Streamlit browser interface"
    )
    args = parser.parse_args()
    if args.ui:
        app = Path.cwd() / "frontend" / "app.py"
        if not app.is_file():
            parser.error(
                "Run this command from the project root containing frontend/app.py."
            )
        raise SystemExit(
            subprocess.call(
                [
                    sys.executable,
                    "-m",
                    "streamlit",
                    "run",
                    str(app),
                    "--server.address=127.0.0.1",
                    "--browser.gatherUsageStats=false",
                ]
            )
        )
    if not args.question:
        parser.error("Provide a question or --ui.")
    try:
        result = DatabaseAgent.from_env().ask(args.question)
    except (ValueError, OSError):
        parser.error(
            "Configure the reader connection in .env and install the project runtime first."
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(1 if result["status"] == "error" else 0)


if __name__ == "__main__":
    main()
