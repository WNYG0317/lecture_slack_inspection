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


def test_invalid_history_id_does_not_appear_in_error(monkeypatch, config_dependencies):
    monkeypatch.setenv("NOTION_ALL_RECORD_DB_ID", "invalid-test-value")
    with pytest.raises(RuntimeError, match="Invalid NOTION_ALL_RECORD_DB_ID") as exc:
        load_config("T_TEST")
    assert "invalid-test-value" not in str(exc.value)
