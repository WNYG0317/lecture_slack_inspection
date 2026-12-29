import json
from unittest.mock import Mock

import pytest
import requests

from app_inspect.history_handler import lambda_handler
from app_inspect.services.history_delivery import submit_history
from app_inspect.services.models import InspectEvent, ModerationResult


@pytest.fixture
def event():
    return InspectEvent("new_message", "T_FAKE", "C_FAKE", "U_FAKE", "100.001", "SENSITIVE", event_ts="101.001")


def verdict(flag, **kw):
    return ModerationResult(flag, "low", [], "SECRET REASON", "", **kw)


@pytest.mark.parametrize("result,status", [(verdict(True, method="LLM", score_value=60, score_kind="violation_score", score_max=100), "violation"), (verdict(False), "non_violation"), (verdict(None, error_type="timeout"), "error")])
def test_submit_actual_terminal_result_without_private_content(mocker, event, result, status):
    client = mocker.patch("app_inspect.services.history_delivery.boto3.client").return_value
    client.invoke.return_value = {"StatusCode": 202}
    assert submit_history("fake-function", event, "EvFake", result, "fake-model") is True
    args = client.invoke.call_args.kwargs
    assert args["InvocationType"] == "Event"
    payload = json.loads(args["Payload"])
    assert payload["status"] == status
    assert "SENSITIVE" not in str(payload) and "SECRET REASON" not in str(payload)
    if status == "violation":
        assert payload["score_value"] == 60 and payload["chat_model"] == "fake-model"
    else:
        assert "score_value" not in payload and "chat_model" not in payload
    assert client.invoke.call_count == 1


def test_submit_bounded_no_retry_and_failure_isolated(mocker, event, caplog):
    factory = mocker.patch("app_inspect.services.history_delivery.boto3.client")
    factory.return_value.invoke.side_effect = TimeoutError("private fabricated value")
    assert submit_history("fake-function", event, "EvFake", verdict(False), "fake") is False
    cfg = factory.call_args.kwargs["config"]
    assert (cfg.connect_timeout, cfg.read_timeout, cfg.retries["total_max_attempts"]) == (0.5, 0.5, 1)
    assert "private fabricated value" not in caplog.text


def test_pending_and_missing_id_not_submitted(mocker, event):
    factory = mocker.patch("app_inspect.services.history_delivery.boto3.client")
    assert submit_history("fake", event, "EvFake", verdict(None), "fake") is False
    assert submit_history("fake", event, None, verdict(False), "fake") is False
    factory.assert_not_called()


def test_worker_creates_terminal_not_pending_and_retries_safely(mocker, monkeypatch):
    monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", "0123456789abcdef0123456789abcdef")
    mocker.patch("app_inspect.history_handler._get_notion_key", return_value="fake-secret")
    response = Mock()
    response.json.return_value = {"results": []}
    post = mocker.patch("app_inspect.services.message_history.requests.post", return_value=response)
    payload = {"event_id": "EvFake", "team_id": "TFake", "channel_id": "CFake", "message_ts": "1.1", "kind": "new_message", "event_ts": "1.1", "status": "non_violation"}
    assert lambda_handler(payload, None) == {"ok": True}
    assert post.call_count == 2
    props = post.call_args.kwargs["json"]["properties"]
    assert props["Status"]["select"]["name"] == "non_violation"
    assert props["Preserve"]["checkbox"] is False
    post.reset_mock()
    response.json.return_value = {"results": [{"id": "fake-page"}]}
    assert lambda_handler(payload, None) == {"ok": True}
    assert post.call_count == 1
    post.reset_mock()
    post.side_effect = requests.Timeout("fake secret")
    with pytest.raises(RuntimeError, match="^history_worker_failed$"):
        lambda_handler(payload, None)
    assert post.call_count == 1


def test_worker_rejects_missing_identity_without_retrieving_secret(mocker):
    secret = mocker.patch("app_inspect.history_handler._get_notion_key")
    with pytest.raises(RuntimeError, match="^history_worker_failed$"):
        lambda_handler({}, None)
    secret.assert_not_called()


def test_worker_reads_only_configured_parameter(mocker, monkeypatch):
    from app_inspect.history_handler import _get_notion_key
    monkeypatch.setenv("NOTION_API_KEY_PARAM_NAME", "/fake/notion/key")
    client = mocker.patch("app_inspect.history_handler.boto3.client").return_value
    client.get_parameter.return_value = {"Parameter": {"Value": "fake-key"}}
    assert _get_notion_key() == "fake-key"
    client.get_parameter.assert_called_once_with(Name="/fake/notion/key", WithDecryption=True)


def test_ambiguous_create_is_retried_by_worker_query(mocker, monkeypatch):
    monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", "0123456789abcdef0123456789abcdef")
    mocker.patch("app_inspect.history_handler._get_notion_key", return_value="fake-secret")
    missing = Mock()
    missing.json.return_value = {"results": []}
    existing = Mock()
    existing.json.return_value = {"results": [{"id": "fake-page"}]}
    post = mocker.patch("app_inspect.services.message_history.requests.post", side_effect=[missing, requests.Timeout("fake timeout"), existing])
    payload = {"event_id": "EvFake", "team_id": "TFake", "channel_id": "CFake", "message_ts": "1.1", "kind": "new_message", "status": "violation"}
    with pytest.raises(RuntimeError, match="^history_worker_failed$"):
        lambda_handler(payload, None)
    assert lambda_handler(payload, None) == {"ok": True}
    assert post.call_count == 3


@pytest.mark.parametrize("result,expected", [(verdict(False), "non_violation"), (verdict(None, error_type="timeout"), "error")])
def test_handler_forwards_actual_nonviolation_and_error(mocker, mock_config, mock_external_services, load_contract_fixture, monkeypatch, result, expected):
    from app_inspect.handler import lambda_handler as inspect
    mock_config.history_enabled = True
    monkeypatch.setenv("HISTORY_WRITER_FUNCTION_NAME", "history-fake")
    mock_external_services["signature"].is_valid_request.return_value = True
    mock_external_services["slack"].users_info.return_value = {"user": {"real_name": "Synthetic"}}
    mocker.patch("app_inspect.handler.run_moderation", return_value=result)
    mocker.patch("app_inspect.handler.load_signing_secret", return_value="fake")
    mocker.patch("app_inspect.handler.write_health")
    submit = mocker.patch("app_inspect.handler.submit_history")
    response = inspect(load_contract_fixture("event_api_message.json"), {})
    assert response["body"] == ("classification_error" if expected == "error" else "ok")
    assert submit.call_args.args[3] is result
    assert submit.call_args.args[3].status == expected


def test_slack_retry_skip_never_submits(mocker, mock_config, load_contract_fixture):
    from app_inspect.handler import lambda_handler as inspect
    mock_config.history_enabled = True
    submit = mocker.patch("app_inspect.handler.submit_history")
    slack_event = load_contract_fixture("event_api_message.json")
    slack_event.setdefault("headers", {})["x-slack-retry-num"] = "1"
    assert inspect(slack_event, {}) == {"statusCode": 200, "body": "ok"}
    submit.assert_not_called()


def test_worker_does_not_overwrite_out_of_order_edit(mocker, monkeypatch):
    monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", "0123456789abcdef0123456789abcdef")
    mocker.patch("app_inspect.history_handler._get_notion_key", return_value="fake-secret")
    response = Mock()
    response.json.return_value = {"results": []}
    post = mocker.patch("app_inspect.services.message_history.requests.post", return_value=response)
    base = {"team_id": "TFake", "channel_id": "CFake", "message_ts": "1.1", "kind": "edited_message", "status": "violation"}
    lambda_handler({**base, "event_id": "new", "event_ts": "3.1"}, None)
    lambda_handler({**base, "event_id": "old", "event_ts": "2.1"}, None)
    creates = [c.kwargs["json"]["properties"] for c in post.call_args_list if c.args[0].endswith("/pages")]
    assert len(creates) == 2
    assert creates[0]["Event ID"] != creates[1]["Event ID"]


@pytest.mark.parametrize("failure", ["lookup", "slack_reply"])
def test_edit_failure_still_submits_actual_result_and_measures_total(
    failure, mocker, mock_config, mock_external_services, load_contract_fixture, monkeypatch,
):
    from app_inspect.handler import lambda_handler as inspect
    mock_config.history_enabled = True
    monkeypatch.setenv("HISTORY_WRITER_FUNCTION_NAME", "history-fake")
    mock_external_services["signature"].is_valid_request.return_value = True
    actual = verdict(True, method="LLM")
    mocker.patch("app_inspect.handler.run_moderation", return_value=actual)
    mocker.patch("app_inspect.handler.load_signing_secret", return_value="fake")
    health = mocker.patch("app_inspect.handler.write_health")
    now = [0]
    class FakeTimer:
        def ms(self):
            return now[0]
    mocker.patch("app_inspect.handler.Timer", side_effect=FakeTimer)
    metrics = mocker.patch("app_inspect.handler.emit_metric")
    def submit(*args):
        assert args[3] is actual
        now[0] = 1250
        return False
    submission = mocker.patch("app_inspect.handler.submit_history", side_effect=submit)
    notion = mock_external_services["notion"]
    if failure == "lookup":
        notion.find_violation_by_message_ts.side_effect = RuntimeError("synthetic lookup failure")
    else:
        notion.find_violation_by_message_ts.return_value = {"id": "fake-page"}
        notion.extract_reminder_fields.return_value = {"admin_channel_id": "C_FAKE", "admin_message_ts": "1.1"}
        mocker.patch("app_inspect.services.inspection_flow.decide_edit_transition", return_value=Mock(action="reply_still_violation", current_status="open"))
        mocker.patch("app_inspect.services.inspection_flow.send_edit_still_violation_reply", side_effect=RuntimeError("synthetic reply failure"))
    slack_event = load_contract_fixture("event_api_message.json")
    body = json.loads(slack_event["body"])
    body["event"] = {"type": "message", "subtype": "message_changed", "channel": "C_FAKE", "event_ts": "2.1", "message": {"ts": "1.1", "user": "U_FAKE", "text": "fabricated after"}, "previous_message": {"ts": "1.1", "user": "U_FAKE", "text": "fabricated before"}}
    slack_event["body"] = json.dumps(body)
    assert inspect(slack_event, {}) == {"statusCode": 200, "body": "error_handled"}
    health.assert_called_once()
    submission.assert_called_once()
    metric_calls = [(c.args[1], c.args[2]) for c in metrics.call_args_list]
    assert ("HistorySubmissionFailed", 1) in metric_calls
    assert metric_calls[-1] == ("TotalLatencyMs", 1250)


def test_metrics_include_submission_on_normal_response(mocker, mock_config, mock_external_services, load_contract_fixture, monkeypatch):
    from app_inspect.handler import lambda_handler as inspect
    mock_config.history_enabled = True
    monkeypatch.setenv("HISTORY_WRITER_FUNCTION_NAME", "history-fake")
    mock_external_services["signature"].is_valid_request.return_value = True
    mock_external_services["slack"].users_info.return_value = {"user": {"real_name": "Synthetic"}}
    mocker.patch("app_inspect.handler.run_moderation", return_value=verdict(False))
    mocker.patch("app_inspect.handler.load_signing_secret", return_value="fake")
    mocker.patch("app_inspect.handler.write_health")
    now = [0]
    class FakeTimer:
        def ms(self):
            return now[0]
    mocker.patch("app_inspect.handler.Timer", side_effect=FakeTimer)
    metrics = mocker.patch("app_inspect.handler.emit_metric")
    def submit(*args):
        now[0] = 900
        return True
    mocker.patch("app_inspect.handler.submit_history", side_effect=submit)
    assert inspect(load_contract_fixture("event_api_message.json"), {})["body"] == "ok"
    metric_calls = [(c.args[1], c.args[2]) for c in metrics.call_args_list]
    assert metric_calls[-1] == ("TotalLatencyMs", 900)
    assert all(name != "HistorySubmissionFailed" for name, _ in metric_calls)


def test_moderation_exception_emits_missing_outcome_without_submitting(mocker, mock_config, mock_external_services, load_contract_fixture):
    from app_inspect.handler import lambda_handler as inspect
    mock_config.history_enabled = True
    mock_external_services["signature"].is_valid_request.return_value = True
    mock_external_services["slack"].users_info.return_value = {"user": {"real_name": "Synthetic"}}
    mocker.patch("app_inspect.handler._build_moderation_executor", return_value=Mock(side_effect=RuntimeError("synthetic error")))
    mocker.patch("app_inspect.handler.load_signing_secret", return_value="fake")
    mocker.patch("app_inspect.handler.write_health")
    submit = mocker.patch("app_inspect.handler.submit_history")
    metrics = mocker.patch("app_inspect.handler.emit_metric")
    assert inspect(load_contract_fixture("event_api_message.json"), {})["body"] == "error_handled"
    submit.assert_not_called()
    assert any(c.args[1] == "HistoryOutcomeUnavailable" for c in metrics.call_args_list)
    assert metrics.call_args_list[-1].args[1] == "TotalLatencyMs"
