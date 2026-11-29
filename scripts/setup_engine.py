"""Install a pinned, unmodified official CLI inside this project only."""

import shutil
import subprocess
from pathlib import Path

from codex_db.runtime import PINNED_CODEX_VERSION, find_binary, verify_version


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    npm = shutil.which("npm")
    if not npm:
        raise SystemExit("Install Node.js/npm, then re-run this script.")
    runtime = root / ".runtime"
    runtime.mkdir(exist_ok=True, mode=0o700)
    subprocess.run(
        [
            npm,
            "install",
            "--prefix",
            str(runtime / "engine"),
            "--no-audit",
            "--no-fund",
            "--ignore-scripts",
            f"@openai/codex@{PINNED_CODEX_VERSION}",
        ],
        check=True,
    )
    home = runtime / "codex-home"
    home.mkdir(exist_ok=True, mode=0o700)
    binary = find_binary(runtime)
    verify_version(binary, home)
    print(f"Official CLI {PINNED_CODEX_VERSION}: {binary}")
    print("No global Codex command or personal configuration was changed.")


if __name__ == "__main__":
    main()
