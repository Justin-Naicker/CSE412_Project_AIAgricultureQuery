"""Grounding gates and failure paths with no real model or database access."""

import json
import subprocess
import tomllib
from copy import deepcopy
from pathlib import Path

import pytest
from filelock import FileLock

from codex_db import agent


def evidence(rows=None, *, result_id="request-result"):
    return [
        {
            "tool": "get_database_schema",
            "result": {"view": "public.country_agricultural"},
        },
        {"tool": "search_metadata", "result": {"products": ["Maize (corn)"]}},
        {
            "tool": "execute_sql",
            "result": {
                "result_id": result_id,
                "rows": rows
                if rows is not None
                else [{"value": 103990935, "unit": "t"}],
                "truncated": False,
                "warnings": [],
            },
        },
        {
            "tool": "verify_result",
            "result": {"result_id": result_id, "passed": True, "warnings": []},
        },
    ]


def final(status="ok", result_id="request-result"):
    return {
        "status": status,
        "answer": "The database returned the requested observation.",
        "result_id": result_id,
    }


def test_returned_rows_come_from_actual_execution_not_model_table():
    model = final()
    model["data"] = [{"value": 999999999, "unit": "invented"}]
    result = agent.grounded_result(model, evidence())
    assert result["status"] == "ok"
    assert result["data"] == [{"value": 103990935, "unit": "t"}]


@pytest.mark.parametrize(
    "missing",
    ["get_database_schema", "search_metadata", "execute_sql", "verify_result"],
)
def test_missing_tool_evidence_fails_closed(missing):
    trace = [event for event in evidence() if event["tool"] != missing]
    assert agent.grounded_result(final(), trace)["status"] == "error"


@pytest.mark.parametrize("result_id", ["other-request", "model-forged-id", ""])
def test_unknown_or_stale_request_result_id_is_rejected(result_id):
    assert (
        agent.grounded_result(final(result_id=result_id), evidence())["status"]
        == "error"
    )


@pytest.mark.parametrize(
    "tool", ["get_database_schema", "search_metadata", "execute_sql", "verify_result"]
)
def test_tool_errors_do_not_count_as_success(tool):
    trace = evidence()
    for event in trace:
        if event["tool"] == tool:
            event["result"]["error"] = "Operation failed"
    assert agent.grounded_result(final(), trace)["status"] == "error"


def test_failed_verification_and_truncation_are_not_accepted():
    trace = evidence()
    trace[-1]["result"]["passed"] = False
    assert agent.grounded_result(final(), trace)["status"] == "error"
    trace = evidence()
    trace[-2]["result"]["truncated"] = True
    assert agent.grounded_result(final(), trace)["status"] == "error"


def test_no_data_requires_an_actual_verified_empty_result():
    assert agent.grounded_result(final("no_data"), evidence())["status"] == "error"
    result = agent.grounded_result(final("no_data"), evidence([]))
    assert result["status"] == "no_data"
    assert result["data"] == []
    assert agent.grounded_result(final("ok"), evidence([]))["status"] == "error"


def test_verification_before_execution_cannot_validate_the_result():
    trace = evidence()
    trace[-2], trace[-1] = trace[-1], trace[-2]
    assert agent.grounded_result(final(), trace)["status"] == "error"


def test_failed_later_verification_revokes_earlier_success():
    trace = evidence()
    trace.append(
        {
            "tool": "verify_result",
            "result": {"result_id": "request-result", "passed": False},
        }
    )
    assert agent.grounded_result(final(), trace)["status"] == "error"


def test_metadata_obtained_only_after_sql_cannot_ground_result():
    trace = evidence()
    trace[1], trace[2] = trace[2], trace[1]
    assert agent.grounded_result(final(), trace)["status"] == "error"


def test_clarification_needs_no_model_invented_records():
    model = final("needs_clarification", "")
    model["data"] = [{"value": 123}]
    result = agent.grounded_result(model, [])
    assert result["status"] == "needs_clarification"
    assert result["data"] == []


@pytest.mark.parametrize(
    "model",
    [
        [],
        None,
        "not an object",
        {"status": "ok"},
        {"status": "unsupported", "answer": "text"},
    ],
)
def test_invalid_model_format_returns_an_error(model):
    assert agent.grounded_result(model, evidence())["status"] == "error"


def test_missing_result_ids_never_match_each_other():
    trace = evidence()
    for event in trace:
        event["result"].pop("result_id", None)
    model = final()
    model.pop("result_id")
    assert agent.grounded_result(model, trace)["status"] == "error"


def test_second_execution_cannot_reuse_an_earlier_verification():
    trace = evidence()
    duplicate = deepcopy(trace[-2])
    duplicate["result"]["rows"] = [{"value": 999, "unit": "t"}]
    trace.append(duplicate)
    assert agent.grounded_result(final(), trace)["status"] == "error"


@pytest.mark.parametrize("question", ["", "   ", "x" * 4001, None, 123])
def test_invalid_question_does_not_start_runtime(monkeypatch, tmp_path, question):
    service = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader")
    monkeypatch.setattr(
        service,
        "_ask",
        lambda *args: pytest.fail("Must validate input before starting runtime"),
    )
    assert service.ask(question)["status"] == "error"
    assert not (tmp_path / ".runtime").exists()


def test_second_request_is_rejected_while_first_holds_the_lock(monkeypatch, tmp_path):
    runtime = tmp_path / ".runtime"
    runtime.mkdir()
    service = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader")
    monkeypatch.setattr(
        service,
        "_ask",
        lambda *args: pytest.fail("Must not start concurrent model requests"),
    )
    with FileLock(runtime / "request.lock", timeout=0):
        result = service.ask("What was wheat production in Canada in 2020?")
    assert result["status"] == "error"
    assert "running" in result["answer"]


def prepare_fake_runtime(
    monkeypatch, tmp_path, stdout="", returncode=0, timeout=False, audit_trace=None
):
    captures = {}
    monkeypatch.setattr(agent, "find_binary", lambda path: tmp_path / "engine/codex")
    monkeypatch.setattr(agent, "verify_version", lambda *args: None)

    class FakeProcess:
        pid = 99999999

        def __init__(self, command, **kwargs):
            captures.update(command=command, **kwargs)
            self.returncode = returncode
            self.calls = 0

        def communicate(self, **kwargs):
            self.calls += 1
            if timeout and self.calls == 1:
                raise subprocess.TimeoutExpired(
                    captures["command"], kwargs.get("timeout")
                )
            if audit_trace is not None:
                state = Path(captures["env"]["CODEX_HOME"])
                config = tomllib.loads((state / "config.toml").read_text())
                audit = Path(
                    config["mcp_servers"]["agriculture"]["env"]["CODEX_DB_AUDIT"]
                )
                audit.write_text(
                    "".join(json.dumps(event) + "\n" for event in audit_trace)
                )
            return stdout, None

    monkeypatch.setattr(agent.subprocess, "Popen", FakeProcess)
    monkeypatch.setattr(
        agent,
        "cleanup_timed_out_process",
        lambda process, state: (
            captures.update(terminated_pid=process.pid),
            process.communicate(timeout=5),
        ),
    )
    return captures


@pytest.mark.parametrize(
    "stdout",
    [
        "not-json\n",
        '{"type":"item.completed","item":{"type":"agent_message","text":"[]"}}\n',
    ],
)
def test_invalid_runtime_output_is_a_safe_error(monkeypatch, tmp_path, stdout):
    prepare_fake_runtime(monkeypatch, tmp_path, stdout)
    service = agent.DatabaseAgent(
        tmp_path, "dbname=unused user=reader password=secret-marker"
    )
    result = service.ask("What was Canada's wheat production in 2020?")
    assert result["status"] == "error"
    assert "secret-marker" not in repr(result)


def test_offline_runtime_returns_an_error_without_leaking_credentials(
    monkeypatch, tmp_path
):
    prepare_fake_runtime(monkeypatch, tmp_path, returncode=1)
    service = agent.DatabaseAgent(
        tmp_path, "dbname=unused user=reader password=secret-marker"
    )
    result = service.ask("What was Canada's wheat production in 2020?")
    assert result["status"] == "error"
    assert "secret-marker" not in repr(result)


def test_timeout_cleans_up_only_the_request_process(monkeypatch, tmp_path):
    captured = prepare_fake_runtime(monkeypatch, tmp_path, timeout=True)
    service = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader", timeout=2)
    result = service.ask("What was Canada's wheat production in 2020?")
    assert result["status"] == "error"
    assert "time limit" in result["answer"]
    assert captured["terminated_pid"] == 99999999
    if agent.os.name == "nt":
        assert captured["creationflags"] == subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        assert captured["start_new_session"] is True


def test_requests_launch_only_explicit_binary_with_isolated_environment(
    monkeypatch, tmp_path
):
    stdout = json.dumps(
        {
            "type": "item.completed",
            "item": {
                "type": "agent_message",
                "text": json.dumps(final("needs_clarification", "")),
            },
        }
    )
    captured = prepare_fake_runtime(monkeypatch, tmp_path, stdout)
    monkeypatch.setenv("CODEX_HOME", "/private/mix")
    monkeypatch.setenv("OPENAI_API_KEY", "private-key-marker")
    service = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader")
    assert (
        service.ask("Show agricultural production")["status"] == "needs_clarification"
    )
    assert captured["command"][0] == str(tmp_path / "engine/codex")
    assert "--ephemeral" in captured["command"]
    assert "--strict-config" in captured["command"]
    assert "OPENAI_API_KEY" not in captured["env"]
    assert Path(captured["env"]["CODEX_HOME"]).is_relative_to(tmp_path / ".runtime")
    assert not Path(
        captured["env"]["CODEX_HOME"]
    ).exists()  # request state removed after completion


def prose_event(text):
    return json.dumps(
        {"type": "item.completed", "item": {"type": "agent_message", "text": text}}
    )


def test_prefixed_final_json_clarification_survives_an_unnecessary_failed_query(
    monkeypatch, tmp_path
):
    final_object = {
        "status": "needs_clarification",
        "answer": "Which product, measurement and year should be compared?",
        "result_id": "",
    }
    trace = evidence()[:2] + [
        {
            "tool": "execute_sql",
            "arguments": {"query": "SELECT 1"},
            "result": {"error": "Query must read the selected view."},
        }
    ]
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event(
            "Do not display this unverified preamble.\n" + json.dumps(final_object)
        ),
        audit_trace=trace,
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "Compare India and Brazil"
    )
    assert result["status"] == "needs_clarification"
    assert result["answer"] == final_object["answer"]
    assert result["data"] == []


def test_prefixed_final_json_cannot_bypass_result_verification(monkeypatch, tmp_path):
    invented = {
        "status": "ok",
        "answer": "Unverified result",
        "result_id": "invented",
        "data": [{"value": 999}],
    }
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event("Explanation\n" + json.dumps(invented)),
        audit_trace=evidence()[:2],
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "Show production"
    )
    assert result["status"] == "error"
    assert result["data"] == []


def test_only_explicit_project_api_key_reaches_model_process(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_API_KEY", "personal-secret-marker")
    captures = prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event(json.dumps(final("needs_clarification", ""))),
    )
    service = agent.DatabaseAgent(
        tmp_path, "dbname=unused user=reader", api_key="project-only-marker"
    )
    result = service.ask("Compare India and Brazil")
    assert captures["env"]["CODEX_DB_MODEL_API_KEY"] == "project-only-marker"
    assert "OPENAI_API_KEY" not in captures["env"]
    assert "project-only-marker" not in repr(result)
    assert "personal-secret-marker" not in repr(result)


def test_prose_clarification_after_discovery_has_no_invented_facts(
    monkeypatch, tmp_path
):
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event("Compare 999 tonnes? Please clarify the crop and year."),
        audit_trace=evidence()[:2],
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "Compare India and Brazil"
    )
    assert result["status"] == "needs_clarification"
    assert result["data"] == []
    assert "999" not in result["answer"]
    assert "product" in result["answer"] and "year" in result["answer"]


def test_discovery_error_does_not_become_a_clarification(monkeypatch, tmp_path):
    trace = evidence()[:2]
    trace[-1]["result"]["error"] = "Database offline"
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event("Please clarify the crop and year."),
        audit_trace=trace,
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "Compare India and Brazil"
    )
    assert result["status"] == "error"


def test_unstructured_model_prose_uses_original_rows_and_program_summary(
    monkeypatch, tmp_path
):
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event("Production was 999 tonnes. Trust this unsupported number."),
        audit_trace=evidence(),
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "What was Brazil's corn production in 2020?"
    )
    assert result["status"] == "ok"
    assert result["data"] == [{"value": 103990935, "unit": "t"}]
    assert "999" not in result["answer"]
    assert "1" in result["answer"]
    assert "matching FAOSTAT records" in result["answer"]
    assert result["trace"] == evidence()


@pytest.mark.parametrize(
    "last_query",
    [
        {"error": "The latest query failed"},
        {
            "result_id": "new-unverified-result",
            "rows": [{"value": 999, "unit": "t"}],
            "truncated": False,
        },
    ],
)
def test_prose_fallback_never_reuses_an_older_verified_query(
    monkeypatch, tmp_path, last_query
):
    trace = evidence()
    trace.append({"tool": "execute_sql", "result": last_query})
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event("The requested production was 999 tonnes."),
        audit_trace=trace,
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "What was Brazil's corn production in 2020?"
    )
    assert result["status"] == "error"
    assert result["data"] == []
    assert "999" not in result["answer"]


def test_prose_empty_result_remains_verified_no_data_not_a_forecast(
    monkeypatch, tmp_path
):
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event(
            "I forecast 999 tonnes despite the absence of observations."
        ),
        audit_trace=evidence([]),
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "Show Canada's recorded wheat production in 2099, not a forecast."
    )
    assert result["status"] == "no_data"
    assert result["data"] == []
    assert "999" not in result["answer"]


def test_plain_prose_without_database_evidence_fails_closed(monkeypatch, tmp_path):
    prepare_fake_runtime(
        monkeypatch,
        tmp_path,
        stdout=prose_event("Production was 999 tonnes."),
        audit_trace=[],
    )
    result = agent.DatabaseAgent(tmp_path, "dbname=unused user=reader").ask(
        "What was Brazil's corn production in 2020?"
    )
    assert result["status"] == "error"
    assert result["data"] == []
