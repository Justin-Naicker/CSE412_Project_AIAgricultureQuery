"""Build/refresh the global label catalogue without reimporting observations.

Use the owner/admin connection for the already-normalized application database.
The application reader cannot refresh it and never gains raw-table access.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import psycopg
from normalize_faostat import (
    DEFAULT_STATEMENT_TIMEOUT_SECONDS,
    statement_timeout_seconds,
)

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dsn-env", default="CODEX_DB_ADMIN_DSN")
    parser.add_argument(
        "--statement-timeout-seconds",
        type=statement_timeout_seconds,
        default=DEFAULT_STATEMENT_TIMEOUT_SECONDS,
    )
    args = parser.parse_args()
    dsn = os.environ.get(args.dsn_env)
    if not dsn:
        parser.error(f"Set {args.dsn_env} privately to the application database owner.")
    print(
        "Building the global label catalogue; this can take several minutes.",
        flush=True,
    )
    try:
        with psycopg.connect(dsn, connect_timeout=5) as connection:
            connection.execute(
                "SELECT set_config('statement_timeout', %s, true)",
                (f"{args.statement_timeout_seconds}s",),
            )
            connection.execute("SET LOCAL lock_timeout = '5s'")
            # Serialize with normalization and other refreshes of this snapshot.
            connection.execute("SELECT pg_advisory_xact_lock(412, 20261129)")
            connection.execute(
                (ROOT / "database/normalized_metadata.sql").read_text(encoding="utf-8")
            )
            count = connection.execute(
                "SELECT count(*) FROM public.normalized_agricultural_metadata"
            ).fetchone()[0]
    except psycopg.errors.UndefinedTable:
        parser.error(
            "The global view is missing. Complete normalize_faostat.py in the correct "
            "application database first; no observations were changed."
        )
    except psycopg.errors.QueryCanceled:
        parser.error(
            "Catalogue refresh was canceled and rolled back. Retry with "
            "--statement-timeout-seconds 3600 if the installation limit was reached."
        )
    except (OSError, psycopg.Error) as exc:
        parser.error(
            f"{type(exc).__name__}: catalogue refresh failed; check the local admin "
            "connection and permissions. No observations were changed."
        )
    print(f"Global metadata catalogue ready: {count} rows.")
    print(
        "Grant SELECT on public.normalized_agricultural_metadata to the existing "
        "application reader, then restart the app. Keep its read-only query limit."
    )


if __name__ == "__main__":
    main()
