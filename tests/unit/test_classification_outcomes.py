import json
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import requests

from app_inspect.services.violation_detector import ViolationDetector
from app_inspect.services.models import ModerationResult
from app_inspect.services.inspection_flow import handle_edited_message, handle_new_message
from app_inspect.services.moderation import run_moderation
from common.observability import build_context


def response(data):
    return MagicMock(choices=[MagicMock(message=MagicMock(content=json.dumps(data)))])


@pytest.mark.parametrize('mode', ['llm_score', 'luna', 'decisions'])
def test_failed_inference_is_not_non_violation(mode, mocker, caplog):
    client = MagicMock()
    secret = 'synthetic-secret-and-message'
    client.chat.completions.create.side_effect = requests.Timeout(secret)
    mocker.patch('app_inspect.services.violation_detector.requests.post', side_effect=requests.Timeout(secret))
    result = ViolationDetector(client, 'test-model', detection_mode=mode).detect(secret)
    assert result.status == 'error'
    assert result.is_violation is None
    assert result.error_type == 'timeout'
    assert secret not in caplog.text and secret not in repr(result)


def test_authentication_error_propagates_without_exception_text(mocker, capsys):
    client = MagicMock()
    response_obj = requests.Response()
    response_obj.status_code = 401
    client.chat.completions.create.side_effect = requests.HTTPError('synthetic-secret', response=response_obj)
    mocker.patch.dict('os.environ', {'DETECTION_MODE': 'llm_score'})
    result = run_moderation(client, 'test-model', 'synthetic-message')
    assert (result.status, result.is_violation, result.error_type) == ('error', None, 'authentication')
    assert 'synthetic-secret' not in repr(result) + capsys.readouterr().out


@pytest.mark.parametrize('mode,data', [('llm_score', {}), ('luna', {'decision': 'unknown'})])
def test_malformed_verdict_is_error(mode, data):
    client = MagicMock()
    client.chat.completions.create.return_value = response(data)
    result = ViolationDetector(client, 'test-model', detection_mode=mode).detect('synthetic')
    assert result.status == 'error'
    assert result.error_type == 'invalid_response'


@pytest.mark.parametrize('confidence', ['not-a-number', '0.5', None, True, -0.1, 1.1, float('nan')])
def test_invalid_confidence_is_error_at_detector_boundary(confidence):
    client = MagicMock()
    client.chat.completions.create.return_value = response({
        'violation_score': 70, 'confidence': confidence, 'reason': 'synthetic',
    })
    result = ViolationDetector(client, 'test-model', detection_mode='llm_score').detect('synthetic')
    assert (result.status, result.is_violation, result.error_type) == ('error', None, 'invalid_response')


@pytest.mark.parametrize('confidence', [0, 0.5, 1])
def test_valid_confidence_preserves_verdict(confidence):
    client = MagicMock()
    client.chat.completions.create.return_value = response({
        'violation_score': 70, 'confidence': confidence, 'reason': 'synthetic',
    })
    result = ViolationDetector(client, 'test-model', detection_mode='llm_score').detect('synthetic')
    assert (result.status, result.is_violation, result.confidence) == ('violation', True, confidence)


def test_successful_decisions_fallback_remains_valid(mocker):
    mocker.patch('app_inspect.services.violation_detector.requests.post', side_effect=requests.Timeout())
    client = MagicMock()
    client.chat.completions.create.return_value = response({'decision': 'safe', 'candidates': [], 'reason': 'ok'})
    result = ViolationDetector(client, 'test-model', detection_mode='decisions').detect('synthetic')
    assert (result.status, result.is_violation, result.method) == ('non_violation', False, 'LLM-fallback')


@pytest.mark.parametrize('handler', [handle_new_message, handle_edited_message])
def test_error_never_alerts_or_closes_existing_violation(handler):
    result = ModerationResult(None, 'low', [], '', '', error_type='timeout')
    notion, slack = MagicMock(), MagicMock()
    event = SimpleNamespace(text='synthetic', message_ts='123')
    response_obj = handler(context=build_context({}, None, 'test'), cfg=MagicMock(), inspect_event=event,
                           slack_client=slack, notion=notion, moderate_text=lambda text: result)
    assert response_obj['body'] == 'classification_error'
    notion.assert_not_called()
    assert notion.mock_calls == [] and slack.mock_calls == []


def test_pending_and_success_statuses():
    def result(verdict, error=None):
        return ModerationResult(verdict, 'low', [], '', '', error_type=error)
    assert [result(None).status, result(True).status, result(False).status, result(None, 'timeout').status] == [
        'pending', 'violation', 'non_violation', 'error']


def test_batch_reports_classification_errors(mocker):
    from app_batch.handler import lambda_handler
    cfg = SimpleNamespace(use_mock_openai=True, max_messages_per_invoke=10, sleep_ms=0,
                          slack_bot_token='synthetic', notion_api_key='synthetic', notion_db_id='synthetic',
                          notion_articles_db_id='synthetic')
    mocker.patch('app_batch.handler.load_config', return_value=cfg)
    mocker.patch('app_batch.handler.WebClient')
    mocker.patch('app_batch.handler.iter_channel_messages', return_value=iter([{'ts': '1', 'text': 'synthetic'}]))
    mocker.patch('app_batch.handler._moderate', return_value=ModerationResult(None, 'low', [], '', '', error_type='timeout'))
    result = lambda_handler({'team_id': 'T', 'channel_id': 'C', 'dry_run': True}, None)
    assert result['ok'] is False
    assert result['classification_errors'] == 1 and result['violations'] == 0
