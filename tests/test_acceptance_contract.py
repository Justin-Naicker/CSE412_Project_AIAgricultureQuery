"""Independent checks for the acceptance evaluator, without model inference."""

import importlib.util
from collections import Counter
from decimal import Decimal
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "evaluate", Path(__file__).resolve().parents[1] / "scripts" / "evaluate.py"
)
evaluate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluate)


def test_golden_case_categories_and_queries():
    cases = evaluate.load_cases()
    assert Counter(case["category"] for case in cases) == {
        "lookup": 5,
        "ranking": 4,
        "trend": 4,
        "comparison": 4,
        "missing_or_ambiguous": 3,
    }
    for case in cases:
        assert case["comparison"]
        if case["expected_status"] != "needs_clarification":
            assert "country_agricultural" in case["reference_sql"]
            assert case["reference_sql"].startswith("SELECT ")
            assert "unit" in case["fields"]


def test_numeric_tolerance_and_extra_display_columns():
    case = {"fields": ["value", "unit"]}
    assert (
        evaluate.compare_rows(
            [{"production": 100.25, "units": "t", "country": "Canada"}],
            [{"value": Decimal("100.25000000"), "unit": "t"}],
            case,
        )
        == []
    )


def test_aliases_do_not_hide_multiple_ambiguous_numeric_columns():
    assert evaluate.compare_rows(
        [{"value": 100, "yield": 100, "unit": "t"}],
        [{"value": 100, "unit": "t"}],
        {"fields": ["value", "unit"]},
    )


@pytest.mark.parametrize(
    "actual",
    [
        [{"value": 10, "unit": "kg"}],
        [{"value": 100, "unit": "t"}],
        [{"value": 10}],
        [{"value": float("nan"), "unit": "t"}],
        [],
    ],
)
def test_wrong_values_missing_units_or_nonfinite_values_fail(actual):
    assert evaluate.compare_rows(
        actual, [{"value": 10, "unit": "t"}], {"fields": ["value", "unit"]}
    )


def test_country_year_are_compared_not_only_number():
    actual = [{"country": "Brazil", "year": 2021, "value": 10, "unit": "t"}]
    expected = [{"country": "India", "year": 2020, "value": 10, "unit": "t"}]
    assert evaluate.compare_rows(
        actual, expected, {"fields": ["country", "year", "value", "unit"]}
    )


def test_ranking_order_is_observed_but_comparison_order_may_vary():
    expected = [
        {"country": "India", "value": 20, "unit": "t"},
        {"country": "Canada", "value": 10, "unit": "t"},
    ]
    actual = list(reversed(expected))
    case = {"fields": ["country", "value", "unit"], "ordered": True}
    assert evaluate.compare_rows(actual, expected, case)
    case["ordered"] = False
    assert evaluate.compare_rows(actual, expected, case) == []


def test_duplicate_rows_do_not_cover_missing_country():
    expected = [{"country": "India", "value": 10}, {"country": "Canada", "value": 10}]
    actual = [expected[0], expected[0]]
    assert evaluate.compare_rows(actual, expected, {"fields": ["country", "value"]})


def valid_result():
    return {
        "status": "ok",
        "answer": "The value is 10 t.",
        "data": [{"value": 10, "unit": "t"}],
        "warnings": [],
        "trace": [
            {"tool": "get_database_schema", "result": {}},
            {"tool": "search_metadata", "result": {}},
            {
                "tool": "execute_sql",
                "result": {"result_id": "r1", "rows": [{"value": 10, "unit": "t"}]},
            },
            {"tool": "verify_result", "result": {"result_id": "r1", "passed": True}},
        ],
    }


def test_plausible_answer_without_actual_tool_trace_fails():
    case = {"expected_status": "ok", "fields": ["value", "unit"]}
    result = valid_result()
    assert evaluate.assess_result(case, result, [{"value": 10, "unit": "t"}]) == []
    result["trace"] = []
    assert evaluate.assess_result(case, result, [{"value": 10, "unit": "t"}])


def test_metadata_after_execution_is_not_metadata_first():
    result = valid_result()
    result["trace"][1], result["trace"][2] = result["trace"][2], result["trace"][1]
    assert evaluate.validate_trace(result, "ok")


@pytest.mark.parametrize(
    "verification",
    [
        {"result_id": "other-request", "passed": True},
        {"result_id": "r1", "passed": False},
        {"result_id": "r1", "verified": True},
        {"result_id": "r1", "passed": True, "error": "unknown ID"},
    ],
)
def test_failed_or_foreign_result_verification_is_not_accepted(verification):
    result = valid_result()
    result["trace"][-1]["result"] = verification
    assert evaluate.validate_trace(result, "ok")


def test_mock_data_is_not_accepted_as_no_data():
    result = valid_result()
    result["status"] = "no_data"
    case = {"expected_status": "no_data", "fields": ["value", "unit"]}
    assert evaluate.assess_result(case, result, [])
    result["data"] = []
    assert evaluate.assess_result(case, result, []) == []


def test_clarification_does_not_require_a_database_query():
    case = {"expected_status": "needs_clarification"}
    result = {
        "status": "needs_clarification",
        "answer": "Which crop and year?",
        "data": [],
        "warnings": [],
        "trace": [],
    }
    assert evaluate.assess_result(case, result, []) == []
