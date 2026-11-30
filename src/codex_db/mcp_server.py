"""Request-local STDIO tools. Audit records are written by Python, never the model."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

from .database import DatabaseTools


def main() -> None:
    tools = DatabaseTools(
        os.environ["CODEX_DB_DSN"],
        os.environ.get("CODEX_DB_VIEW", "country_agricultural"),
    )
    audit = Path(os.environ["CODEX_DB_AUDIT"])
    seen: set[str] = set()
    calls = 0
    server = FastMCP("agriculture")

    def invoke(name: str, arguments: dict) -> dict:
        nonlocal calls
        calls += 1
        started = time.monotonic()
        if calls > 16:
            result = {
                "error": "Tool budget exhausted. Finish with an error or clarification."
            }
        elif name == "execute_sql" and not {
            "get_database_schema",
            "search_metadata",
        }.issubset(seen):
            result = {
                "error": "Call get_database_schema and search_metadata successfully before execute_sql."
            }
        else:
            result = getattr(tools, name)(**arguments)
            if "error" not in result:
                seen.add(name)
        entry = {
            "tool": name,
            "arguments": arguments,
            "result": result,
            "duration_ms": round((time.monotonic() - started) * 1000),
        }
        with audit.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(entry, ensure_ascii=False, allow_nan=False) + "\n")
        return result

    readonly = ToolAnnotations(
        readOnlyHint=True, destructiveHint=False, openWorldHint=False
    )

    @server.tool(annotations=readonly)
    def get_database_schema() -> dict:
        """Read the allowed view, columns, scope, data provenance and SQL constraints."""
        return invoke("get_database_schema", {})

    @server.tool(annotations=readonly)
    def search_metadata(keywords: str) -> dict:
        """Resolve actual country/product/measurement labels and years before writing SQL."""
        return invoke("search_metadata", {"keywords": keywords})

    @server.tool(annotations=readonly)
    def execute_sql(query: str) -> dict:
        """Run a single safe SELECT against the allowed view, returning stored result_id and rows."""
        return invoke("execute_sql", {"query": query})

    @server.tool(annotations=readonly)
    def verify_result(result_id: str, expectations: dict | None = None) -> dict:
        """Check the latest SQL result only. Keys: unit, expected_years, nonempty. Include year/unit in SELECT before expecting them. Use {} for empty results; preserve the requested filters."""
        return invoke(
            "verify_result", {"result_id": result_id, "expectations": expectations}
        )

    server.run(transport="stdio")


if __name__ == "__main__":
    main()
