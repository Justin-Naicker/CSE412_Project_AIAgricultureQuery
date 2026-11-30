"""Run independent raw-source references, optionally comparing the live agent.

This does not start services or modify the database. References deliberately use
faostat_s and need a separate authorized read connection with access to raw data;
the application's restricted reader must remain unable to read that table.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv
from evaluate import assess_result

ROOT = Path(__file__).resolve().parents[1]


def select_cases(
    cases: list[dict], requested: list[str] | None
) -> tuple[list[dict], list[dict]]:
    """Preserve historical cases, but do not run superseded contracts by default."""
    if requested:
        unknown = set(requested) - {case["id"] for case in cases}
        if unknown:
            raise ValueError(f"Unknown case IDs: {', '.join(sorted(unknown))}")
        return [case for case in cases if case["id"] in requested], []
    excluded = [
        {
            "id": case["id"],
            "superseded_by": case["superseded_by"],
            "reason": case.get("superseded_reason", "Superseded historical contract"),
        }
        for case in cases
        if case.get("superseded_by")
    ]
    return [case for case in cases if not case.get("superseded_by")], excluded


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--reference-only", action="store_true")
    mode.add_argument("--live", action="store_true")
    parser.add_argument(
        "--cases", type=Path, default=ROOT / "tests/next_stage_cases.json"
    )
    parser.add_argument("--case", action="append", dest="ids")
    parser.add_argument(
        "--output", type=Path, default=ROOT / "artifacts/next-stage.json"
    )
    args = parser.parse_args()
    load_dotenv(ROOT / ".env", override=False)
    dsn = os.environ.get("CODEX_DB_REFERENCE_DSN")
    if not dsn:
        parser.error(
            "Set CODEX_DB_REFERENCE_DSN to an authorized raw-source read connection"
        )
    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or not cases:
        parser.error("Cases must be a nonempty JSON list")
    ids = [case["id"] for case in cases]
    if len(ids) != len(set(ids)):
        parser.error("Case IDs must be unique")
    try:
        cases, excluded = select_cases(cases, args.ids)
    except ValueError as exc:
        parser.error(str(exc))
    if not cases:
        parser.error(
            "No active cases selected; explicitly name a historical case if needed"
        )
    for case in excluded:
        print(
            f"Excluded {case['id']}: {case['reason']} Replacement: {case['superseded_by']}",
            flush=True,
        )
    import psycopg
    from psycopg.rows import dict_row

    agents = {}
    if args.live:
        from codex_db.agent import DatabaseAgent
    records = []
    try:
        connection = psycopg.connect(dsn, row_factory=dict_row, autocommit=True)
    except psycopg.Error:
        parser.error("Reference connection failed; check its local configuration")
    with connection:
        for case in cases:
            started = time.monotonic()
            try:
                with connection.transaction():
                    connection.execute("SET TRANSACTION READ ONLY")
                    connection.execute("SET LOCAL statement_timeout = '30s'")
                    cursor = connection.execute(case["reference_sql"])
                    reference = cursor.fetchmany(201)
                    if len(reference) > 200:
                        raise ValueError("Reference exceeded 200 rows")
                record = {
                    "id": case["id"],
                    "view": case["view"],
                    "status": "reference_only",
                    "reference": reference,
                    "reference_row_count": len(reference),
                }
                if args.live:
                    if case["view"] not in agents:
                        agents[case["view"]] = DatabaseAgent.from_env(view=case["view"])
                    agent = agents[case["view"]]
                    result = agent.ask(case["question"], history=[])
                    failures = assess_result(case, result, reference)
                    record.update(
                        status="fail" if failures else "pass",
                        failures=failures,
                        result=result,
                    )
            except Exception as exc:  # noqa: BLE001 -- preserve safe per-case diagnostics
                record = {
                    "id": case["id"],
                    "status": "error",
                    "failures": [f"{type(exc).__name__}: case did not complete"],
                }
            record["seconds"] = round(time.monotonic() - started, 3)
            records.append(record)
            print(f"{record['id']}: {record['status']}", flush=True)
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(
                    {
                        "live_model": args.live,
                        "reference_only_is_not_agent_acceptance": True,
                        "requested_case_ids": args.ids or [],
                        "excluded_superseded_cases": excluded,
                        "counts": dict(Counter(r["status"] for r in records)),
                        "cases": records,
                    },
                    indent=2,
                    default=str,
                    allow_nan=False,
                )
                + "\n",
                encoding="utf-8",
            )
    return 1 if any(r["status"] in {"fail", "error"} for r in records) else 0


if __name__ == "__main__":
    sys.exit(main())
