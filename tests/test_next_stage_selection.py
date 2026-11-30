"""Historical query contracts must be explicitly excluded, never counted as passes."""

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def runner(monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    spec = importlib.util.spec_from_file_location(
        "check_next_stage", ROOT / "scripts/check_next_stage.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def cases():
    return json.loads((ROOT / "tests/next_stage_cases.json").read_text())


def test_default_selection_keeps_global_replacement_and_reports_legacy_exclusion(
    monkeypatch,
):
    selected, excluded = runner(monkeypatch).select_cases(cases(), None)
    assert len(selected) == 8
    assert "global_registry_hemisphere_2021" in {case["id"] for case in selected}
    assert "proposal_hemisphere_pilot_scope" not in {case["id"] for case in selected}
    assert len(excluded) == 1
    assert excluded[0]["id"] == "proposal_hemisphere_pilot_scope"
    assert excluded[0]["superseded_by"] == "global_registry_hemisphere_2021"
    assert excluded[0]["reason"]
    # The known broad-prompt cardinality failure must not be hidden as superseded.
    assert "proposal_nigeria_area_share" in {case["id"] for case in selected}


def test_explicit_historical_selection_remains_available(monkeypatch):
    selected, excluded = runner(monkeypatch).select_cases(
        cases(), ["proposal_hemisphere_pilot_scope"]
    )
    assert [case["id"] for case in selected] == ["proposal_hemisphere_pilot_scope"]
    assert excluded == []


def test_unknown_case_does_not_silently_run_other_queries(monkeypatch):
    with pytest.raises(ValueError, match="Unknown case IDs"):
        runner(monkeypatch).select_cases(cases(), ["not_a_case"])
