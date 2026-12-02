"""Four data tools with view-only SQL, real result ownership, and DB defenses."""

from __future__ import annotations

import copy
import datetime as dt
import decimal
import math
import re
import uuid
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.rows import dict_row

from .collections import COLLECTIONS, FAOSTAT_SOURCE
from .sql_guard import ALLOWED_VIEWS, UnsafeSQL, validate_sql

SOURCE = FAOSTAT_SOURCE
COLUMNS = {
    "country": "text",
    "product": "text",
    "measurement": "text",
    "year": "integer",
    "value": "numeric",
    "unit": "text",
}


class MetadataSetupRequired(ValueError):
    """Safe, actionable setup diagnostics without private connection details."""


def _json_value(value: Any) -> Any:
    if isinstance(value, decimal.Decimal):
        if not value.is_finite():
            return None
        return int(value) if value == value.to_integral_value() else float(value)
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(k): _json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(v) for v in value]
    return value


class DatabaseTools:
    def __init__(
        self,
        dsn: str,
        view: str = "country_agricultural",
        row_limit: int = 200,
        timeout_ms: int = 10000,
    ):
        if view not in ALLOWED_VIEWS:
            raise ValueError("Unsupported data view.")
        if not 1 <= row_limit <= 1000 or not 100 <= timeout_ms <= 30000:
            raise ValueError("Invalid row limit or timeout.")
        self._dsn = dsn
        self.view = view
        self.row_limit = row_limit
        self.timeout_ms = timeout_ms
        self._results: dict[str, dict] = {}
        self._latest_result_id: str | None = None
        self._metadata: dict | None = None

    @contextmanager
    def _connection(self):
        # Explicit transaction protection is independent of role defaults.
        with psycopg.connect(
            self._dsn, connect_timeout=5, row_factory=dict_row
        ) as conn:
            conn.execute("SET TRANSACTION READ ONLY")
            conn.execute(f"SET LOCAL statement_timeout = {self.timeout_ms}")
            conn.execute("SET LOCAL search_path = pg_catalog, public")
            role = conn.execute(
                "SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user"
            ).fetchone()
            if role is None or role["rolsuper"] or role["rolbypassrls"]:
                raise PermissionError(
                    "Configure a non-superuser database reader without BYPASSRLS."
                )
            yield conn

    @staticmethod
    def _error(exc: Exception) -> str:
        if isinstance(exc, (UnsafeSQL, PermissionError, MetadataSetupRequired)):
            return str(exc)
        if isinstance(exc, psycopg.errors.QueryCanceled):
            return "Database query exceeded its time limit. Narrow the requested data."
        if isinstance(exc, psycopg.errors.InsufficientPrivilege):
            return "The database reader lacks permission for this operation."
        if isinstance(exc, psycopg.OperationalError):
            return "Database connection failed. Check the configured reader connection."
        return "Database operation failed. Check the view schema and query."

    def get_database_schema(self) -> dict:
        try:
            expected_columns = {**COLUMNS, **COLLECTIONS[self.view].get("columns", {})}
            with self._connection() as conn:
                cursor = conn.execute(f"SELECT * FROM public.{self.view} LIMIT 0")
                columns = [column.name for column in cursor.description]
                if columns != list(expected_columns):
                    raise ValueError("Unexpected view columns.")
            return {
                "view": f"public.{self.view}",
                "columns": expected_columns,
                "source": COLLECTIONS[self.view]["source"],
                "scope": self._scope(),
                "row_limit": self.row_limit,
                "timeout_ms": self.timeout_ms,
                "notes": [
                    "Resolve exact country, product, measurement, unit and years with search_metadata before querying.",
                    "Value is numeric; preserve the source measurement and unit.",
                    "Do not add values with different units or measurements.",
                    "An exact query with no rows is a valid no_data outcome. Verify that same result_id with expectations={} and return no_data. Do not remove the requested year/country/product filters just to obtain a nonempty answer.",
                    "Year coverage expectations require year in the SELECT output. Include year and unit when verifying those fields. For a computed aggregate with no year column, verify only fields actually returned; SQL/reference review checks the filter. Verification always applies to the latest execute_sql result_id; rerun the intended query if you inspected another result afterwards.",
                    "Return requested calculated fields in SQL rows, not only answer text. For percentage change, a SQL pattern is WITH p AS (SELECT MAX(CASE WHEN year=START_YEAR THEN value END) AS start_value, MAX(CASE WHEN year=END_YEAR THEN value END) AS end_value FROM SELECTED_VIEW WHERE exact_series_filters) SELECT start_value,end_value,100*(end_value-start_value)/NULLIF(start_value,0) AS change_percent FROM p. Replace placeholders and preserve the exact series unit.",
                    *COLLECTIONS[self.view]["notes"],
                ],
            }
        except (psycopg.Error, ValueError, PermissionError) as exc:
            return {"error": self._error(exc)}

    def _scope(self) -> str:
        return COLLECTIONS[self.view]["scope"]

    def _load_metadata(self) -> dict:
        if self._metadata is not None:
            return self._metadata
        # The global catalogue is built during installation, avoiding a 2.95M-row
        # join/aggregation on every request. Small/legacy collections keep their
        # selected-view scan. Each dimension remains capped before the model.
        query = f"""
            SELECT country, product, measurement, unit, MIN(year) AS first_year,
                   MAX(year) AS last_year, COUNT(*) AS records,
                   GROUPING(country, product, measurement, unit) AS grouping
            FROM public.{self.view}
            GROUP BY GROUPING SETS ((country), (product), (measurement), (unit), ())
        """
        if self.view == "normalized_agricultural":
            query = """
                SELECT country, product, measurement, unit, first_year, last_year,
                       records, grouping
                FROM public.normalized_agricultural_metadata
                LIMIT 2001
            """
        try:
            with self._connection() as conn, conn.cursor(name="metadata") as cursor:
                cursor.execute(query)
                rows = cursor.fetchmany(2001)
                if len(rows) > 2000:
                    raise ValueError("Metadata exceeds the supported catalogue size.")
        except (
            psycopg.errors.UndefinedTable,
            psycopg.errors.InsufficientPrivilege,
            psycopg.errors.ObjectNotInPrerequisiteState,
        ) as exc:
            if self.view != "normalized_agricultural":
                raise
            raise MetadataSetupRequired(
                "Global metadata catalogue is missing, unpopulated or not readable. "
                "Ask the database owner to run uv run python scripts/refresh_metadata.py "
                "against this application database and grant SELECT on "
                "public.normalized_agricultural_metadata to the existing app reader, "
                "then restart the app. See docs/DATABASE_UPGRADE.md."
            ) from exc
        metadata: dict[str, Any] = {
            "countries": [],
            "products": [],
            "measurements": [],
            "units": [],
        }
        grouping_fields = {
            7: ("country", "countries"),
            11: ("product", "products"),
            13: ("measurement", "measurements"),
            14: ("unit", "units"),
        }
        for row in rows:
            if row["grouping"] == 15:
                metadata.update(
                    {
                        "first_year": row["first_year"],
                        "last_year": row["last_year"],
                        "records": row["records"],
                    }
                )
            elif row["grouping"] in grouping_fields:
                field, target = grouping_fields[row["grouping"]]
                if row[field] is not None:
                    metadata[target].append(
                        {
                            "name": row[field],
                            "first_year": row["first_year"],
                            "last_year": row["last_year"],
                            "records": row["records"],
                        }
                    )
        for field in grouping_fields.values():
            metadata[field[1]].sort(key=lambda item: item["name"])
        self._metadata = _json_value(metadata)
        return self._metadata

    def search_metadata(self, keywords: str) -> dict:
        if not isinstance(keywords, str) or len(keywords) > 1000:
            return {
                "error": "Metadata keywords must be text of at most 1,000 characters."
            }
        try:
            metadata = self._load_metadata()
            # Synonyms are suggestions for exact metadata names, never invented data.
            aliases = {
                "corn": "maize",
                "cow": "cattle",
                "cows": "cattle",
                "usa": "united states",
                "harvest": "area harvested",
            }
            terms = set(re.findall(r"[\w]+", keywords.casefold()))
            terms.update(aliases[t] for t in list(terms) if t in aliases)
            result = {
                "view": f"public.{self.view}",
                "source": COLLECTIONS[self.view]["source"],
                "scope": self._scope(),
                "year_range": [metadata.get("first_year"), metadata.get("last_year")],
                "records": metadata.get("records"),
                "matches": {},
                "warnings": [],
            }
            for field in ("countries", "products", "measurements", "units"):
                entries = metadata[field]
                matches = [
                    item
                    for item in entries
                    if not terms
                    or any(term in item["name"].casefold() for term in terms)
                ]
                # Countries/measurements/units are small and useful for clarification
                # even when the search phrase names only a product.
                if not matches and field != "products":
                    matches = entries
                result["matches"][field] = matches[:30]
                if len(matches) > 30:
                    result["warnings"].append(
                        f"{field} catalogue truncated to 30; refine keywords."
                    )
            result["notes"] = [
                "Year ranges describe each metadata label, not every country/product combination.",
                "Check requested combinations using SQL; an item may have missing years.",
                *COLLECTIONS[self.view]["notes"],
            ]
            return result
        except (psycopg.Error, ValueError, PermissionError) as exc:
            return {"error": self._error(exc)}

    def execute_sql(self, query: str) -> dict:
        self._latest_result_id = None
        try:
            safe_sql = validate_sql(query, self.view)
            with self._connection() as conn, conn.cursor(name="agent_result") as cursor:
                cursor.execute(safe_sql)
                fetched = cursor.fetchmany(self.row_limit + 1)
                columns = [column.name for column in cursor.description]
                if len(set(columns)) != len(columns):
                    raise UnsafeSQL(
                        "Result columns must have unique names; add SQL aliases."
                    )
            truncated = len(fetched) > self.row_limit
            rows = _json_value(fetched[: self.row_limit])
            result = {
                "result_id": uuid.uuid4().hex,
                "columns": columns,
                "rows": rows,
                "row_count": len(rows),
                "truncated": truncated,
                "sql": safe_sql,
                "source": COLLECTIONS[self.view]["source"],
                "scope": self._scope(),
                "warnings": [
                    f"Result truncated to {self.row_limit} rows; refine the query."
                ]
                if truncated
                else [],
            }
            self._results[result["result_id"]] = copy.deepcopy(result)
            self._latest_result_id = result["result_id"]
            if len(self._results) > 50:
                del self._results[next(iter(self._results))]
            return result
        except (psycopg.Error, ValueError, PermissionError) as exc:
            return {
                "error": self._error(exc),
                "rows": [],
                "columns": [],
                "row_count": 0,
                "truncated": False,
                "warnings": [],
            }

    def verify_result(self, result_id: str, expectations: dict | None = None) -> dict:
        if not isinstance(result_id, str):
            return {
                "error": "Unknown result_id for this request session.",
                "verified": False,
                "passed": False,
            }
        result = self._results.get(result_id)
        if result is None:
            return {
                "error": "Unknown result_id for this request session.",
                "verified": False,
                "passed": False,
            }
        if result_id != self._latest_result_id:
            return {
                "error": "Only the latest SQL execution can be verified. Rerun the complete intended query, then verify its new result_id; do not select an earlier result after another SQL execution.",
                "verified": False,
                "passed": False,
            }
        expectations = {} if expectations is None else expectations
        allowed = {
            "nonempty",
            "unit",
            "units",
            "year",
            "start_year",
            "end_year",
            "expected_years",
        }
        if not isinstance(expectations, dict) or set(expectations) - allowed:
            return {
                "error": "Unsupported expectations. Use nonempty, unit(s), year or year ranges.",
                "verified": False,
                "passed": False,
            }
        if "nonempty" in expectations and not isinstance(
            expectations["nonempty"], bool
        ):
            return {
                "error": "nonempty must be a boolean.",
                "verified": False,
                "passed": False,
            }
        failures: list[str] = []
        warnings = list(result["warnings"])
        rows = result["rows"]
        checks = {"owned_result": True, "not_truncated": not result["truncated"]}
        if result["truncated"]:
            failures.append("The result is truncated; cannot verify a complete answer.")
        if expectations.get("nonempty", False) and not rows:
            failures.append("Expected data, but no rows were returned.")
        units = sorted(
            {str(row["unit"]) for row in rows if row.get("unit") is not None}
        )
        if "unit" in expectations or "units" in expectations:
            expected_units = expectations.get("units", [expectations.get("unit")])
            if isinstance(expected_units, str):
                expected_units = [expected_units]
            if (
                not isinstance(expected_units, list)
                or not all(isinstance(unit, str) for unit in expected_units)
                or set(units) != set(expected_units)
            ):
                failures.append(
                    "Returned units do not match the expected units (include unit in SELECT)."
                )
        if len(units) > 1:
            warnings.append(
                "Multiple units are present; compare or aggregate only compatible units."
            )
        years = sorted(
            {row["year"] for row in rows if isinstance(row.get("year"), int)}
        )
        expected_years = expectations.get("expected_years")
        if expected_years is None and "year" in expectations:
            expected_years = [expectations["year"]]
        if "start_year" in expectations and "end_year" in expectations:
            start, end = expectations["start_year"], expectations["end_year"]
            if (
                not isinstance(start, int)
                or not isinstance(end, int)
                or not 0 <= end - start <= 500
            ):
                return {
                    "error": "Invalid year range expectations.",
                    "verified": False,
                    "passed": False,
                }
            expected_years = list(range(start, end + 1))
        missing_years: list[int] = []
        if expected_years is not None:
            if not isinstance(expected_years, list) or not all(
                isinstance(y, int) for y in expected_years
            ):
                return {
                    "error": "Expected years must be an integer list.",
                    "verified": False,
                    "passed": False,
                }
            missing_years = sorted(set(expected_years) - set(years))
            extra_years = sorted(set(years) - set(expected_years))
            if missing_years:
                failures.append(
                    "Missing requested years: "
                    + ", ".join(map(str, missing_years))
                    + ". Year expectations check returned year columns. Rerun the same intended query with year in SELECT, or omit year expectations for a derived aggregate with no year column; do not change the requested filters or row limit."
                )
            if extra_years:
                failures.append(
                    "The result includes years outside the requested range."
                )
        checks["expectations_met"] = not failures
        return {
            "result_id": result_id,
            "verified": not failures,
            "passed": not failures,
            "checks": checks,
            "row_count": len(rows),
            "units": units,
            "years": years,
            "missing_years": missing_years,
            "failures": failures,
            "warnings": warnings,
            "note": (
                "This query returned no matching rows. To confirm no_data, verify this same result_id with expectations={}; do not remove or change the requested filters to find other data."
                if not rows
                else "Checks use original stored rows; they do not prove SQL matches every meaning of the question."
            ),
        }
