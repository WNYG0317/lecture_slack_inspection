import pytest

from app_inspect.services.config import load_config


@pytest.fixture
def config_dependencies(mocker):
    mocker.patch("app_inspect.services.config.get_parameter_by_name", return_value="test-value")
    mocker.patch("app_inspect.services.config.get_secret", return_value="test-secret")


@pytest.mark.parametrize("value", [None, "", "   "])
def test_history_id_is_optional(monkeypatch, config_dependencies, value):
    if value is None:
        monkeypatch.delenv("NOTION_ALL_RECORD_DB_ID", raising=False)
    else:
        monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", value)
    config = load_config("T_TEST")
    assert config.notion_all_record_db_id == ""
    assert config.notion_db_id == "db_id"
    assert config.openai_model == "gpt-4"


@pytest.mark.parametrize("value", [
    "0123456789abcdef0123456789abcdef",
    "01234567-89ab-cdef-0123-456789abcdef",
])
def test_history_id_is_loaded(monkeypatch, config_dependencies, value):
    monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", value)
    config = load_config("T_TEST")
    assert config.notion_all_record_db_id == value
    assert value not in repr(config)


def test_invalid_history_id_is_disabled_without_exposing_value(monkeypatch, config_dependencies, caplog):
    monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", "invalid-test-value")
    config = load_config("T_TEST")
    assert config.notion_all_record_db_id == ""
    assert config.notion_db_id == "db_id"
    assert "Invalid NOTION_ALL_RECORD_DB_ID" in caplog.text
    assert "invalid-test-value" not in caplog.text


def test_invalid_optional_id_does_not_stop_inspection(
    monkeypatch, mocker, mock_external_services, config_dependencies, load_contract_fixture,
):
    from app_inspect.handler import lambda_handler

    monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", "invalid-test-value")
    mock_external_services["signature"].is_valid_request.return_value = True
    mock_external_services["slack"].users_info.return_value = {"user": {"real_name": "test"}}
    moderation = mocker.patch("app_inspect.handler.run_moderation")
    moderation.return_value.is_violation = False
    mocker.patch("app_inspect.handler.load_signing_secret", return_value="test-secret")
    mocker.patch("app_inspect.handler.write_health")

    result = lambda_handler(load_contract_fixture("event_api_message.json"), {})

    assert result == {"statusCode": 200, "body": "ok"}
    moderation.assert_called_once()
