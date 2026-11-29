"""Opt-in, serial evaluation against independent live PostgreSQL reference queries.

This runner never starts or reconfigures a database/model service. It does not
count mocked answers as live evidence. Run from a configured project checkout:
    python scripts/evaluate.py --live --output artifacts/evaluation.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CASES = ROOT / "tests" / "golden_cases.json"
ALIASES = {
    "country": {"country", "country_name", "area", "area_name", "nation"},
    "product": {"product", "item", "crop", "crop_name", "item_name"},
    "measurement": {"measurement", "element", "measure", "metric"},
    "year": {"year", "observation_year"},
    "value": {
        "value",
        "amount",
        "production",
        "production_value",
        "yield",
        "yield_value",
        "area_harvested",
        "total",
        "total_production",
    },
    "unit": {"unit", "units"},
}
TOOL_NAMES = {"get_database_schema", "search_metadata", "execute_sql", "verify_result"}


def load_cases(path: Path = DEFAULT_CASES) -> list[dict[str, Any]]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cases, list) or len(cases) != 20:
        raise ValueError("Expected exactly 20 golden cases")
    ids = [case["id"] for case in cases]
    if len(set(ids)) != len(ids):
        raise ValueError("Case IDs must be unique")
    return cases


def _column_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _canonical_row(
    row: dict[str, Any], fields: list[str], aliases: dict[str, list[str]]
) -> dict[str, Any]:
    normalized = {_column_name(str(key)): value for key, value in row.items()}
    result = {}
    for field in fields:
        allowed = {_column_name(name) for name in aliases.get(field, [])} | ALIASES.get(
            field, {field}
        )
        found = [(key, value) for key, value in normalized.items() if key in allowed]
        if len(found) != 1:
            raise ValueError(
                f"Expected one unambiguous '{field}' column; found {[key for key, _ in found]}"
            )
        result[field] = found[0][1]
    return result


def _equal(left: Any, right: Any) -> bool:
    if left is None or right is None:
        return left is right
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right
    try:
        a, b = Decimal(str(left)), Decimal(str(right))
        if not a.is_finite() or not b.is_finite():
            return False
        return abs(a - b) <= max(Decimal("0.00000001"), abs(b) * Decimal("0.00000001"))
    except (InvalidOperation, ValueError):
        return str(left).strip().casefold() == str(right).strip().casefold()


def compare_rows(
    actual: list[dict[str, Any]], reference: list[dict[str, Any]], case: dict[str, Any]
) -> list[str]:
    """Compare named values, including units; extra display columns are harmless."""
    fields = case.get("fields", [])
    aliases = case.get("column_aliases", {})
    if len(actual) != len(reference):
        return [f"row count: got {len(actual)}, expected {len(reference)}"]
    try:
        actual_rows = [_canonical_row(row, fields, aliases) for row in actual]
        reference_rows = [_canonical_row(row, fields, aliases) for row in reference]
    except (ValueError, AttributeError) as exc:
        return [str(exc)]
    failures = []
    remaining = list(reference_rows)
    for position, row in enumerate(actual_rows):
        candidates = (
            [remaining[0]] if case.get("ordered", False) and remaining else remaining
        )
        match = next(
            (
                expected
                for expected in candidates
                if all(_equal(row[field], expected[field]) for field in fields)
            ),
            None,
        )
        if match is None:
            failures.append(
                f"row {position + 1} does not match the independent reference: {row}"
            )
            break
        remaining.remove(match)
    return failures


def _tool_events(trace: list[dict[str, Any]]) -> list[tuple[str, dict[str, Any]]]:
    """Accept common MCP prefixes without interpreting model reasoning text."""
    events = []
    for event in trace:
        if not isinstance(event, dict):
            continue
        raw_name = event.get("tool", event.get("name", event.get("tool_name", "")))
        name = str(raw_name).split(".")[-1].split("__")[-1]
        if name in TOOL_NAMES:
            events.append((name, event))
    return events


def validate_trace(result: dict[str, Any], expected_status: str) -> list[str]:
    if expected_status == "needs_clarification":
        return []
    events = _tool_events(result.get("trace", []))
    names = [name for name, _ in events]
    failures = []
    for name in TOOL_NAMES:
        if name not in names:
            failures.append(f"missing actual {name} trace event")
    required_order = ("search_metadata", "execute_sql", "verify_result")
    if all(name in names for name in required_order) and not (
        names.index("search_metadata")
        < names.index("execute_sql")
        < max(i for i, name in enumerate(names) if name == "verify_result")
    ):
        failures.append(
            "tool order must include metadata before SQL and verification after SQL"
        )
    successful_results = {
        event.get("result", {}).get("result_id")
        for name, event in events
        if name == "execute_sql"
        and isinstance(event.get("result"), dict)
        and not event["result"].get("error")
        and event["result"].get("result_id")
    }
    checked_results = {
        event.get("result", {}).get("result_id")
        for name, event in events
        if name == "verify_result"
        and isinstance(event.get("result"), dict)
        and event["result"].get("passed") is True
        and not event["result"].get("error")
    }
    if not successful_results.intersection(checked_results):
        failures.append(
            "no successful SQL result ID has a passing verification in the actual trace"
        )
    # Runtime owns evidence authenticity and request/result-ID validation. This
    # evaluator also compares the returned data against a separate SQL query.
    return failures


def assess_result(
    case: dict[str, Any], result: dict[str, Any], reference: list[dict[str, Any]]
) -> list[str]:
    failures = []
    expected_status = case["expected_status"]
    if result.get("status") != expected_status:
        failures.append(
            f"status: got {result.get('status')!r}, expected {expected_status!r}"
        )
    for key in ("answer", "data", "warnings", "trace"):
        if key not in result:
            failures.append(f"missing result field: {key}")
    if (
        not isinstance(result.get("answer"), str)
        or not result.get("answer", "").strip()
    ):
        failures.append("answer must be nonempty text")
    if expected_status == "ok":
        failures.extend(compare_rows(result.get("data", []), reference, case))
    elif expected_status == "no_data":
        if reference:
            failures.append("no_data case reference unexpectedly has rows")
        if result.get("data"):
            failures.append("no_data response must not invent result rows")
    elif expected_status == "needs_clarification" and result.get("data"):
        failures.append("clarification must not invent result rows")
    failures.extend(validate_trace(result, expected_status))
    return failures


def _safe_failure(exc: BaseException) -> str:
    # No raw exception text: connection errors may contain a credentialed DSN.
    return f"{type(exc).__name__}: case did not complete; inspect local runtime diagnostics"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        help="explicitly run the configured real model and database",
    )
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument(
        "--case", action="append", dest="case_ids", help="run only selected case ID(s)"
    )
    parser.add_argument(
        "--output", type=Path, default=ROOT / "artifacts" / "evaluation.json"
    )
    args = parser.parse_args(argv)
    if not args.live:
        parser.error(
            "Live evaluation is opt-in; pass --live after configuring the real runtime"
        )
    from dotenv import load_dotenv

    # Only this checkout's explicit file, never dotenv's ancestor discovery.
    load_dotenv(ROOT / ".env", override=False)
    dsn = os.environ.get("CODEX_DB_TEST_DSN") or os.environ.get("CODEX_DB_DSN")
    if not dsn:
        parser.error(
            "Set CODEX_DB_TEST_DSN or CODEX_DB_DSN to the isolated reader connection"
        )
    cases = load_cases(args.cases)
    if args.case_ids:
        unknown = set(args.case_ids) - {case["id"] for case in cases}
        if unknown:
            parser.error(f"Unknown case IDs: {', '.join(sorted(unknown))}")
        cases = [case for case in cases if case["id"] in args.case_ids]
    import psycopg
    from psycopg.rows import dict_row

    from codex_db.agent import DatabaseAgent

    agent = DatabaseAgent.from_env()
    records = []
    with psycopg.connect(dsn, row_factory=dict_row, autocommit=True) as connection:
        for case in cases:
            with connection.transaction():
                connection.execute("SET TRANSACTION READ ONLY")
                connection.execute("SET LOCAL statement_timeout = '15s'")
                started = time.monotonic()
                reference = []
                try:
                    if case.get("reference_sql"):
                        reference = connection.execute(case["reference_sql"]).fetchall()
                    result = agent.ask(case["question"], history=[])
                    failures = assess_result(case, result, reference)
                    record = {
                        "id": case["id"],
                        "status": "pass" if not failures else "fail",
                        "failures": failures,
                        "result_status": result.get("status"),
                        "reference_row_count": len(reference),
                        "answer": result.get("answer"),
                        "data": result.get("data"),
                        "warnings": result.get("warnings"),
                        "trace": result.get("trace"),
                    }
                except Exception as exc:  # noqa: BLE001 -- preserve failures and proceed to the next independent case
                    record = {
                        "id": case["id"],
                        "status": "error",
                        "failures": [_safe_failure(exc)],
                    }
                record["seconds"] = round(time.monotonic() - started, 3)
                records.append(record)
                print(
                    f"{record['id']}: {record['status']} ({record['seconds']}s)",
                    flush=True,
                )
                # Persist after each case so interruption does not erase evidence.
                args.output.parent.mkdir(parents=True, exist_ok=True)
                report = {
                    "live": True,
                    "scope": "country_agricultural",
                    "counts": dict(Counter(r["status"] for r in records)),
                    "cases": records,
                }
                args.output.write_text(
                    json.dumps(report, indent=2, default=str, allow_nan=False) + "\n",
                    encoding="utf-8",
                )
    return 0 if all(record["status"] == "pass" for record in records) else 1


if __name__ == "__main__":
    sys.exit(main())
