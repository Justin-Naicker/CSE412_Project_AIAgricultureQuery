"""Restore a trusted team dump into a NEW project-owned PostgreSQL 18 cluster.

This helper targets macOS/Linux. Other hosts can use an existing PostgreSQL 18
server and supply their own dedicated reader DSN in .env instead.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import shlex
import stat
import subprocess
from pathlib import Path

import psycopg
from dotenv import dotenv_values
from psycopg import sql
from psycopg.conninfo import make_conninfo


def database_name(value: str) -> str:
    if (
        not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", value)
        or value in {"postgres", "template0", "template1"}
        or value.startswith("pg_")
    ):
        raise argparse.ArgumentTypeError(
            "Use a project database name of 1-63 lowercase letters, digits or "
            "underscores, starting with a letter; system database names are excluded."
        )
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pg-bin",
        required=True,
        type=Path,
        help="directory containing PostgreSQL 18 executables",
    )
    parser.add_argument(
        "--dump", required=True, type=Path, help="trusted team agriculture_db.dump"
    )
    parser.add_argument("--port", type=int, default=55439)
    parser.add_argument(
        "--database",
        type=database_name,
        default="agriculture_db",
        help="project database to create/restore (default: agriculture_db)",
    )
    parser.add_argument(
        "--socket-dir",
        type=Path,
        help="optional short private Unix socket directory for long checkout paths",
    )
    args = parser.parse_args()
    if os.name == "nt":
        parser.error(
            "This cluster helper supports macOS/Linux. Configure a reader DSN for your server instead."
        )
    if not 1024 <= args.port <= 65535 or args.port == 5432:
        parser.error("Choose a distinct, non-default unprivileged port.")
    root = Path(__file__).resolve().parents[1]
    binaries, dump = (
        args.pg_bin.expanduser().resolve(),
        args.dump.expanduser().resolve(),
    )
    version = subprocess.run(
        [str(binaries / "postgres"), "--version"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    if "PostgreSQL) 18." not in version or not dump.is_file():
        parser.error("Use PostgreSQL 18 binaries and an existing trusted dump file.")
    runtime = root / ".runtime" / "postgres"
    runtime.mkdir(parents=True, exist_ok=True, mode=0o700)
    data = runtime / "data"
    socket = (
        args.socket_dir.expanduser().resolve()
        if args.socket_dir
        else runtime / "socket"
    )
    if len(os.fsencode(str(socket / f".s.PGSQL.{args.port}"))) >= 104:
        parser.error(
            "Unix socket path is too long. Pass --socket-dir with a short private directory."
        )
    socket.mkdir(exist_ok=True, mode=0o700)
    if args.socket_dir:
        info = socket.stat()
        if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077:
            parser.error(
                "--socket-dir must be owned by you with no group/other access (mode 700)."
            )
    else:
        socket.chmod(0o700)
    if not data.exists():
        subprocess.run(
            [
                str(binaries / "initdb"),
                "-D",
                str(data),
                "-U",
                "project_admin",
                "--auth-local=trust",
                "--auth-host=scram-sha-256",
                "--no-locale",
                "--encoding=UTF8",
            ],
            check=True,
        )
    elif (data / "PG_VERSION").read_text().strip() != "18":
        parser.error(
            "Existing project data has another version; refusing to overwrite."
        )
    status = subprocess.run(
        [str(binaries / "pg_ctl"), "-D", str(data), "status"],
        capture_output=True,
        check=False,
    )
    if status.returncode == 3:
        options = shlex.join(
            ["-p", str(args.port), "-h", "127.0.0.1", "-k", str(socket)]
        )
        subprocess.run(
            [
                str(binaries / "pg_ctl"),
                "-D",
                str(data),
                "-l",
                str(runtime / "server.log"),
                "-o",
                options,
                "start",
            ],
            check=True,
        )
    elif status.returncode != 0:
        parser.error("Could not inspect the project server; no changes made.")
    admin = {"host": str(socket), "port": args.port, "user": "project_admin"}
    with psycopg.connect(dbname="postgres", **admin, autocommit=True) as conn:
        actual = Path(conn.execute("SHOW data_directory").fetchone()[0]).resolve()
        if actual != data.resolve():
            parser.error("Connection does not target this project's data directory.")
        exists = conn.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (args.database,)
        ).fetchone()
        if not exists:
            conn.execute(
                sql.SQL("CREATE DATABASE {}").format(sql.Identifier(args.database))
            )
    with psycopg.connect(dbname=args.database, **admin) as conn:
        raw_exists = conn.execute("SELECT to_regclass('public.faostat_s')").fetchone()[
            0
        ]
        other = conn.execute(
            "SELECT count(*) FROM pg_tables WHERE schemaname='public'"
        ).fetchone()[0]
    if not raw_exists and other:
        parser.error("Existing database is not empty; refusing to restore over it.")
    if not raw_exists:
        subprocess.run(
            [
                str(binaries / "pg_restore"),
                "-h",
                str(socket),
                "-p",
                str(args.port),
                "-U",
                "project_admin",
                "-d",
                args.database,
                "--no-owner",
                "--no-privileges",
                "--exit-on-error",
                "--single-transaction",
                str(dump),
            ],
            check=True,
        )
    else:
        print(
            f"Existing project restore in {args.database!r} retained; no tables were replaced."
        )
    env_path = root / ".env"
    existing = dotenv_values(env_path) if env_path.exists() else {}
    # Never replace a teammate's existing connection configuration.
    if existing.get("CODEX_DB_DSN"):
        with psycopg.connect(existing["CODEX_DB_DSN"], connect_timeout=5) as conn:
            reader, reader_database = conn.execute(
                "SELECT current_user, current_database()"
            ).fetchone()
            if reader != "agricultural_agent":
                parser.error("Existing CODEX_DB_DSN must use agricultural_agent.")
        print(f"Existing reader configuration retained (database {reader_database!r}).")
        if reader_database != args.database:
            print(
                f"Requested database {args.database!r} was prepared, but .env still "
                f"targets {reader_database!r}. Configure its reader access and update "
                "the DSN deliberately to switch databases; no password was reset."
            )
    else:
        password = secrets.token_urlsafe(32)
        with psycopg.connect(dbname=args.database, **admin) as conn:
            if conn.execute(
                "SELECT 1 FROM pg_roles WHERE rolname='agricultural_agent'"
            ).fetchone():
                parser.error(
                    "agricultural_agent already exists in this project cluster. "
                    "Configure its existing reader DSN in .env; refusing to reset "
                    "a password that another project database may use."
                )
            conn.execute(
                sql.SQL("CREATE ROLE agricultural_agent LOGIN PASSWORD {}").format(
                    sql.Literal(password)
                )
            )
            conn.execute(
                sql.SQL("GRANT CONNECT ON DATABASE {} TO agricultural_agent").format(
                    sql.Identifier(args.database)
                )
            )
            conn.execute("GRANT USAGE ON SCHEMA public TO agricultural_agent")
            conn.execute(
                "GRANT SELECT ON public.country_agricultural, public.agricultural_data, public.country_agricultural_data TO agricultural_agent"
            )
            conn.execute(
                "ALTER ROLE agricultural_agent SET default_transaction_read_only=on"
            )
            conn.execute("ALTER ROLE agricultural_agent SET statement_timeout='10s'")
        dsn = make_conninfo(
            dbname=args.database,
            user="agricultural_agent",
            host="127.0.0.1",
            port=args.port,
            password=password,
        )
        needs_newline = (
            env_path.exists()
            and env_path.stat().st_size
            and not env_path.read_bytes().endswith(b"\n")
        )
        descriptor = os.open(env_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "a", encoding="utf-8") as stream:
            if needs_newline:
                stream.write("\n")
            stream.write("CODEX_DB_DSN=" + json.dumps(dsn) + "\n")
            if not existing.get("CODEX_DB_VIEW"):
                stream.write("CODEX_DB_VIEW=country_agricultural\n")
    with psycopg.connect(dbname=args.database, **admin) as conn:
        counts = {
            view: conn.execute(
                sql.SQL("SELECT count(*) FROM public.{}").format(sql.Identifier(view))
            ).fetchone()[0]
            for view in ("faostat_s", "agricultural_data", "country_agricultural")
        }
    print(
        json.dumps(
            {
                "postgres": version.strip(),
                "database": args.database,
                "port": args.port,
                "counts": counts,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
