"""Conservative PostgreSQL SELECT validation before a read-only DB execution."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.optimizer.scope import Scope, traverse_scope

from .collections import COLLECTIONS

ALLOWED_VIEWS = frozenset(COLLECTIONS)
SAFE_FUNCTIONS = frozenset(
    {
        "ABS",
        "AND",
        "AVG",
        "CASE",
        "CAST",
        "CEIL",
        "COALESCE",
        "COUNT",
        "DENSE_RANK",
        "IF",
        "OR",
        "EXTRACT",
        "FLOOR",
        "GREATEST",
        "LAG",
        "LEAD",
        "LEAST",
        "LENGTH",
        "LOWER",
        "MAX",
        "MIN",
        "NULLIF",
        "POWER",
        "RANK",
        "ROUND",
        "ROW_NUMBER",
        "SUM",
        "TRIM",
        "UPPER",
    }
)
SAFE_CAST_TYPES = frozenset(
    {
        "BIGINT",
        "BOOLEAN",
        "CHAR",
        "DATE",
        "DECIMAL",
        "DOUBLE",
        "FLOAT",
        "INT",
        "SMALLINT",
        "TEXT",
        "TIMESTAMP",
        "TIMESTAMPTZ",
        "VARCHAR",
    }
)


class UnsafeSQL(ValueError):
    """The query is outside the application's deliberately small SQL surface."""


def validate_sql(query: str, view: str = "country_agricultural") -> str:
    """Return normalized SQL or reject it, including unreferenced CTE bodies.

    This is one defense. The caller must still use a non-superuser reader,
    READ ONLY transactions, a statement timeout, and a bounded result fetch.
    """
    if view not in ALLOWED_VIEWS:
        raise UnsafeSQL("Unsupported data view.")
    if not isinstance(query, str) or not query.strip() or len(query) > 20000:
        raise UnsafeSQL("Provide one SELECT query of at most 20,000 characters.")
    try:
        statements = sqlglot.parse(query, read="postgres")
        if len(statements) != 1 or statements[0] is None:
            raise UnsafeSQL("Only one SELECT statement is allowed.")
        tree = statements[0]
        if not isinstance(tree, (exp.Select, exp.Union, exp.Intersect, exp.Except)):
            raise UnsafeSQL("Only SELECT queries are allowed.")
        nodes = list(tree.walk())
        if (
            len(nodes) > 600
            or sum(isinstance(node, exp.Join) for node in nodes) > 4
            or sum(isinstance(node, exp.CTE) for node in nodes) > 8
        ):
            raise UnsafeSQL(
                "Query complexity exceeds the application limit; simplify the analysis."
            )
        for node in nodes:
            # Explicit operators can dispatch to user-defined functions and evade
            # a function-name allowlist. String building can multiply a single
            # result value exponentially even when the row count is bounded.
            if isinstance(node, (exp.Operator, exp.DPipe)):
                raise UnsafeSQL(
                    "Explicit PostgreSQL operators and string concatenation are not allowed."
                )
            depth, parent = 0, node.parent
            while parent is not None and depth <= 50:
                depth, parent = depth + 1, parent.parent
            if depth > 50:
                raise UnsafeSQL("Query nesting exceeds the application limit.")
        if any(
            isinstance(node, (exp.Into, exp.Lock, exp.Command, exp.DML, exp.DDL))
            for node in tree.walk()
        ):
            raise UnsafeSQL("Writes, SELECT INTO, and row locks are not allowed.")
        for cte in tree.find_all(exp.CTE):
            if not isinstance(
                cte.this, (exp.Select, exp.Union, exp.Intersect, exp.Except)
            ):
                raise UnsafeSQL("Every CTE must contain a SELECT query.")
        if any(w.args.get("recursive") for w in tree.find_all(exp.With)):
            raise UnsafeSQL("Recursive queries are not allowed.")
        for function in tree.find_all(exp.Func):
            name = (
                function.name.upper()
                if isinstance(function, exp.Anonymous)
                else function.sql_name()
            )
            if name not in SAFE_FUNCTIONS:
                raise UnsafeSQL(f"Function {name} is not in the safe function list.")
            if isinstance(function.parent, exp.Dot):
                raise UnsafeSQL("Schema-qualified function calls are not allowed.")
        for datatype in tree.find_all(exp.DataType):
            if datatype.this.name not in SAFE_CAST_TYPES:
                raise UnsafeSQL(
                    "Only simple numeric, text, boolean, and date casts are allowed."
                )
            for parameter in datatype.expressions:
                for literal in parameter.find_all(exp.Literal):
                    if literal.is_number and abs(float(literal.this)) > 1000:
                        raise UnsafeSQL(
                            "Cast size and precision must be at most 1,000."
                        )

        # Use SQL scopes instead of treating every CTE name as a safe table name:
        # WITH pg_class AS (SELECT * FROM pg_class) still reads a physical table.
        physical_tables = 0
        checked_tables: set[int] = set()
        for scope in traverse_scope(tree):
            for node, source in scope.selected_sources.values():
                if isinstance(node, exp.Table):
                    checked_tables.add(id(node))
                if isinstance(source, Scope):
                    continue
                if not isinstance(source, exp.Table) or not isinstance(
                    source.this, exp.Identifier
                ):
                    raise UnsafeSQL(
                        "Table functions and external sources are not allowed."
                    )
                physical_tables += 1
                if (
                    source.catalog
                    or source.db not in ("", "public")
                    or source.name != view
                ):
                    raise UnsafeSQL(f"Queries may read only public.{view}.")
        if physical_tables == 0:
            raise UnsafeSQL(f"The query must read public.{view}.")
        if any(id(table) not in checked_tables for table in tree.find_all(exp.Table)):
            raise UnsafeSQL("Unsupported table reference.")
        return tree.sql(dialect="postgres")
    except UnsafeSQL:
        raise
    except Exception as exc:
        raise UnsafeSQL("The query could not be validated as a safe SELECT.") from exc
