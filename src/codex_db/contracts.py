"""Public contract shared by the runtime, database tools, and thin UI."""

from typing import Any, Literal, TypedDict


class AskResult(TypedDict):
    status: Literal["ok", "needs_clarification", "no_data", "error"]
    answer: str
    data: list[dict[str, Any]]
    warnings: list[str]
    trace: list[dict[str, Any]]


def error_result(message: str, trace: list[dict[str, Any]] | None = None) -> AskResult:
    return {
        "status": "error",
        "answer": message,
        "data": [],
        "warnings": [],
        "trace": trace or [],
    }
