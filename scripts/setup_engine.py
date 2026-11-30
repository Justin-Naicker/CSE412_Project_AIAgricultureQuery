"""Install a pinned, unmodified official CLI inside this project only."""

import shutil
import subprocess
from pathlib import Path

from codex_db.runtime import (
    PINNED_CODEX_VERSION,
    find_binary,
    is_windows,
    verify_version,
)


def npm_command() -> list[str]:
    npm = shutil.which("npm.cmd" if is_windows() else "npm")
    if not npm:
        raise SystemExit("Install Node.js/npm, then re-run this script.")
    if not is_windows():
        return [npm]
    # Run the installed npm JavaScript through node.exe instead of asking a shell
    # to interpret npm.cmd and a checkout path that may contain spaces/metacharacters.
    npm_path = Path(npm).resolve()
    adjacent_node = npm_path.parent / "node.exe"
    node = str(adjacent_node) if adjacent_node.is_file() else shutil.which("node.exe")
    if not node:
        raise SystemExit("node.exe was not found. Install Node.js with npm included.")
    candidates = (
        npm_path.parent / "node_modules/npm/bin/npm-cli.js",
        Path(node).resolve().parent / "node_modules/npm/bin/npm-cli.js",
    )
    cli = next((path for path in candidates if path.is_file()), None)
    if cli is None:
        raise SystemExit(
            "Cannot locate npm-cli.js next to npm.cmd or node.exe. "
            "Use a Node.js installation that includes npm."
        )
    return [node, str(cli)]


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    npm = npm_command()
    runtime = root / ".runtime"
    runtime.mkdir(exist_ok=True, mode=0o700)
    subprocess.run(
        [
            *npm,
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
