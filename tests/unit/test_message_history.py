from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

import pytest
import requests

from app_inspect.services.message_history import HistoryWriter, retention_dry_run, wrap_moderation
from app_inspect.services.models import InspectEvent, ModerationResult
from app_inspect.services.violation_detector import ViolationDetector


@pytest.fixture
def event():
    return InspectEvent("new_message", "T_FAKE", "C_FAKE", "U_FAKE", "100.001", "private example", event_ts="101.001")


def outcome(verdict, error=None, **kwargs):
    return ModerationResult(verdict, "low", [], "", "", error_type=error, **kwargs)


def response(payload):
    r = Mock()
    r.json.return_value = payload
    return r


@pytest.mark.parametrize("result,status", [
    (outcome(True), "violation"), (outcome(False), "non_violation"),
    (outcome(None, "timeout"), "error"), (outcome(None), "pending"),
])
def test_pending_before_classification_and_final_status(monkeypatch, event, result, status):
    calls = []
    def post(url, **kwargs):
        calls.append((url, kwargs["json"]))
        return response({"results": []} if url.endswith("/query") else {"id": "page"})
    def patch(url, **kwargs):
        calls.append((url, kwargs["json"]))
        return response({})
    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(requests, "patch", patch)
    def moderate(text):
        assert calls[-1][1]["properties"]["Status"]["select"]["name"] == "pending"
        return result
    assert wrap_moderation(HistoryWriter("fake", "db"), event, "EvFake", moderate, "model")(event.text) is result
    assert calls[-1][1]["properties"]["Status"]["select"]["name"] == status
    assert "private example" not in str(calls)
    assert calls[1][1]["properties"]["Preserve"] == {"checkbox": False}


def test_metadata_only_records_actual_supported_score(monkeypatch):
    patch = Mock(return_value=response({}))
    monkeypatch.setattr(requests, "patch", patch)
    writer = HistoryWriter("fake", "db")
    writer.finish("page", outcome(True, method="LLM", score_value=42, score_kind="violation_score", score_max=100), "model-fake")
    props = patch.call_args.kwargs["json"]["properties"]
    assert props["Score"]["number"] == 42
    assert props["Score maximum"]["number"] == 100
    assert props["Model"]["rich_text"][0]["text"]["content"] == "model-fake"
    writer.finish("page", outcome(False, method="Luna", confidence=0.2), "model-fake")
    assert "Score" not in patch.call_args.kwargs["json"]["properties"]
    writer.finish("page", outcome(None, "timeout", method="Decisions", confidence=0), "model-fake")
    assert "Model" not in patch.call_args.kwargs["json"]["properties"]
    assert "Score" not in patch.call_args.kwargs["json"]["properties"]


def test_detector_propagates_raw_score():
    client = Mock()
    client.chat.completions.create.return_value.choices = [Mock(message=Mock(content='{"violation_score": 64, "confidence": 0.7}'))]
    result = ViolationDetector(client, "gpt-4o-mini").detect("fabricated")
    assert (result.score_kind, result.score_value, result.score_max) == ("violation_score", 64, 100)


@pytest.mark.parametrize("stage", ["query", "create", "finish"])
def test_history_failures_are_isolated_and_do_not_log_exception(monkeypatch, caplog, event, stage):
    def post(url, **kwargs):
        if (stage == "query") == url.endswith("/query") and stage != "finish":
            raise requests.Timeout("fabricated secret and message")
        return response({"results": []} if url.endswith("/query") else {"id": "page"})
    def patch(*args, **kwargs):
        raise requests.Timeout("fabricated secret and message")
    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(requests, "patch", patch)
    expected = outcome(False)
    assert wrap_moderation(HistoryWriter("fake", "db"), event, "EvFake", lambda _: expected, "model")(event.text) is expected
    assert "fabricated secret and message" not in caplog.text


def test_duplicate_and_missing_identity_never_create_or_update(monkeypatch, event):
    post = Mock(return_value=response({"results": [{"id": "existing"}]}))
    patch = Mock()
    monkeypatch.setattr(requests, "post", post)
    monkeypatch.setattr(requests, "patch", patch)
    writer = HistoryWriter("fake", "db")
    assert writer.begin(event, None) is None
    post.assert_not_called()
    assert writer.begin(event, "EvFake") is None
    assert post.call_count == 1
    patch.assert_not_called()


def test_malformed_query_never_creates_page(monkeypatch, event):
    post = Mock(return_value=response({}))
    monkeypatch.setattr(requests, "post", post)
    with pytest.raises(ValueError):
        HistoryWriter("fake", "db").begin(event, "EvFake")
    assert post.call_count == 1


def test_distinct_edits_use_separate_event_records(monkeypatch, event):
    from dataclasses import replace
    calls = []
    def post(url, **kwargs):
        calls.append(kwargs["json"])
        return response({"results": []} if url.endswith("/query") else {"id": f"page-{len(calls)}"})
    monkeypatch.setattr(requests, "post", post)
    writer = HistoryWriter("fake", "db")
    assert writer.begin(event, "Ev1") != writer.begin(replace(event, kind="edited_message", event_ts="102.001"), "Ev2")
    assert calls[1]["properties"]["Message TS"] == calls[3]["properties"]["Message TS"]
    assert calls[1]["properties"]["Event ID"] != calls[3]["properties"]["Event ID"]


def test_retention_dry_run_preservation_and_boundary():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    def page(pid, age, preserve):
        return {"id": pid, "properties": {"Preserve": {"checkbox": preserve},
                "Recorded at": {"date": {"start": (now - timedelta(days=age)).isoformat()}}}}
    pages = [page("expired", 90, False), page("protected", 200, True), page("young", 89, False),
             {"id": "invalid", "properties": {}}]
    assert retention_dry_run(pages, now) == {"eligible": ["expired"], "preserved": ["protected"], "review": ["invalid"]}
    pages[1]["properties"]["Preserve"]["checkbox"] = False
    assert retention_dry_run(pages, now)["eligible"] == ["expired", "protected"]
    with pytest.raises(ValueError):
        retention_dry_run(pages, datetime(2026, 1, 1))
    with pytest.raises(ValueError):
        retention_dry_run([{"properties": {}}], now)


@pytest.mark.parametrize("enabled", [False, True])
def test_handler_never_invokes_history_and_preserves_violation_alert(
    enabled, mocker, mock_config, mock_external_services, load_contract_fixture,
):
    from app_inspect.handler import lambda_handler
    mock_config.history_enabled = enabled
    mock_config.notion_all_record_db_id = "fake-db"
    mock_external_services["signature"].is_valid_request.return_value = True
    mock_external_services["slack"].users_info.return_value = {"user": {"real_name": "Synthetic"}}
    moderation = mocker.patch("app_inspect.handler.run_moderation", return_value=outcome(True, method="LLM"))
    mocker.patch("app_inspect.handler.load_signing_secret", return_value="fake")
    mocker.patch("app_inspect.handler.write_health")
    # Any history call would fail; no slow/failed history service is on the critical path.
    begin = mocker.patch("app_inspect.services.message_history.HistoryWriter.begin", side_effect=AssertionError("history must not run"))
    finish = mocker.patch("app_inspect.services.message_history.HistoryWriter.finish", side_effect=AssertionError("history must not run"))
    mock_external_services["slack"].chat_getPermalink.return_value = {"permalink": "https://example.invalid"}
    mock_external_services["slack"].chat_postMessage.return_value = {"ok": True, "ts": "100.001"}
    mock_config.min_severity_to_alert = "low"
    result = lambda_handler(load_contract_fixture("event_api_message.json"), {})
    assert result == {"statusCode": 200, "body": "ok"}
    moderation.assert_called_once()
    mock_external_services["notion"].create_violation_log.assert_called_once()
    mock_external_services["slack"].chat_postMessage.assert_called_once()
    begin.assert_not_called()
    finish.assert_not_called()
