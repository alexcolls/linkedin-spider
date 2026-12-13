"""Tests for configuration loading."""

from pathlib import Path

import pytest

from linkedin_spider.utils.config import Config
from tests.conftest import private


@pytest.fixture
def config_file(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text(
        "logging:\n"
        "  level: WARNING\n"
        "  file: custom/x.log\n"
        "  console: false\n"
        "export:\n"
        "  data_dir: custom_data\n"
        "  default_format: json\n"
    )
    return path


def test_yaml_settings_are_honoured(config_file, monkeypatch):
    monkeypatch.delenv("DATA_DIR")
    config = Config(config_file)

    assert config.log_level == "WARNING"
    assert config.log_file == "custom/x.log"
    assert config.console_logging is False
    assert config.data_dir.name == "custom_data"
    assert config.default_export_format == "json"


def test_defaults_without_yaml(tmp_path, monkeypatch):
    monkeypatch.delenv("DATA_DIR")
    config = Config(tmp_path / "missing.yaml")

    assert config.log_level == "INFO"
    assert config.log_file == "logs/linkedin-spider.log"
    assert config.console_logging is True
    assert config.data_dir.name == "data"
    assert config.default_export_format == "csv"


def test_documented_env_vars_override_yaml(config_file, monkeypatch):
    monkeypatch.setenv("LOG_LEVEL", "ERROR")
    monkeypatch.setenv("LOG_FILE", "env.log")
    monkeypatch.setenv("DATA_DIR", "env_data")
    monkeypatch.setenv("DEFAULT_EXPORT_FORMAT", "excel")

    config = Config(config_file)

    assert config.log_level == "ERROR"
    assert config.log_file == "env.log"
    assert config.data_dir.name == "env_data"
    assert config.default_export_format == "excel"


def test_generic_env_vars_are_ignored(config_file, monkeypatch):
    monkeypatch.setenv("LEVEL", "DEBUG")
    monkeypatch.setenv("FILE", "/etc/passwd")
    monkeypatch.setenv("CONSOLE", "true")
    monkeypatch.setenv("COMMAND", "rm -rf /")
    monkeypatch.setenv("ENABLED", "true")

    config = Config(config_file)

    assert config.log_level == "WARNING"
    assert config.log_file == "custom/x.log"
    assert config.console_logging is False
    assert config.vpn_command == "protonvpn-cli c -r"
    assert config.vpn_enabled is False


@pytest.mark.parametrize("password", ["0123456", "true", "12.5"])
def test_password_stays_exactly_as_written(tmp_path, monkeypatch, password):
    monkeypatch.setenv("LINKEDIN_PASSWORD", password)

    assert Config(tmp_path / "missing.yaml").linkedin_password == password


def test_decimal_delays_are_numbers(tmp_path, monkeypatch):
    monkeypatch.setenv("MIN_DELAY", "2.5")

    assert Config(tmp_path / "missing.yaml").min_delay == 2.5


def test_ai_model_from_yaml_and_env(tmp_path, monkeypatch):
    path = tmp_path / "config.yaml"
    path.write_text("ai:\n  model: claude-sonnet-5-5\n")

    assert Config(tmp_path / "missing.yaml").ai_model == "claude-opus-5-5"
    assert Config(path).ai_model == "claude-sonnet-5-5"
    monkeypatch.setenv("AI_MODEL", "claude-haiku-5-5")
    assert Config(path).ai_model == "claude-haiku-5-5"


def test_env_file_is_read_from_the_working_directory(tmp_path, monkeypatch):
    import importlib

    from dotenv import load_dotenv

    config_module = importlib.import_module("linkedin_spider.utils.config")
    monkeypatch.setattr(config_module, "load_dotenv", load_dotenv)
    (tmp_path / ".env").write_text("LINKEDIN_EMAIL=me@example.com\n")
    # Registered with monkeypatch so the value load_dotenv sets is undone afterwards
    monkeypatch.setenv("LINKEDIN_EMAIL", "")
    monkeypatch.delenv("LINKEDIN_EMAIL")

    assert Config(tmp_path / "missing.yaml").linkedin_email == "me@example.com"


def test_log_file_is_owner_only(tmp_path):

    from linkedin_spider.utils.logger import add_file_handler

    log = tmp_path / "logs" / "x.log"
    add_file_handler(str(log))

    assert private(log)


def test_env_values_are_taken_literally(tmp_path, monkeypatch):
    import importlib

    from dotenv import load_dotenv

    config_module = importlib.import_module("linkedin_spider.utils.config")
    monkeypatch.setattr(config_module, "load_dotenv", load_dotenv)
    (tmp_path / ".env").write_text("LINKEDIN_PASSWORD='pa${HOME}ss'\n")
    monkeypatch.setenv("LINKEDIN_PASSWORD", "")
    monkeypatch.delenv("LINKEDIN_PASSWORD")

    assert Config(tmp_path / "missing.yaml").linkedin_password == "pa${HOME}ss"


def test_chrome_profile_defaults_and_none(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    config = Config(tmp_path / "missing.yaml")
    assert config.chrome_profile == str(tmp_path / "linkedin-spider" / "chrome-profile")

    monkeypatch.setenv("CHROME_PROFILE", "none")
    assert config.chrome_profile == ""

    monkeypatch.setenv("CHROME_PROFILE", "~/spider-profile")
    assert config.chrome_profile == str(Path("~/spider-profile").expanduser())
    assert "~" not in config.chrome_profile


def test_data_folder_is_the_same_from_any_folder(tmp_path, monkeypatch):
    monkeypatch.delenv("DATA_DIR")
    home = tmp_path / "user-data" / "linkedin-spider"
    config = Config(tmp_path / "missing.yaml")

    assert config.data_dir == home / "data"
    monkeypatch.chdir(tmp_path / "..")
    assert config.data_dir == home / "data"

    monkeypatch.setenv("DATA_DIR", "elsewhere")
    assert config.data_dir == home / "elsewhere"
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "mine"))
    assert config.data_dir == tmp_path / "mine"
