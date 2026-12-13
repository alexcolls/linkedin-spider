"""Tests for first-run setup: init and doctor."""

import importlib
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from dotenv import dotenv_values, load_dotenv
from typer.testing import CliRunner

from linkedin_spider.cli.main import app
from tests.conftest import private

setup = importlib.import_module("linkedin_spider.cli.setup")
browser_module = importlib.import_module("linkedin_spider.core.browser")
config_module = importlib.import_module("linkedin_spider.utils.config")

ROOT = Path(__file__).parent.parent
PASSWORD = "p@ss ${HOME} $USER \"dq\" 'sq' back\\slash #hash \\n end"


def init(email="me@example.com", password=PASSWORD, api_key="", force=False):
    secrets = iter([password, api_key])
    setup.run_init(force, ask=lambda _: email, ask_secret=lambda _: next(secrets))


def test_packaged_config_template_matches_the_repo_one():
    packaged = ROOT / "src/linkedin_spider/assets/config.yaml"

    assert packaged.read_text() == (ROOT / "config.yaml").read_text()


class TestInit:
    def test_writes_both_files_with_a_private_env(self):
        init()

        assert Path("config.yaml").read_text() == (ROOT / "config.yaml").read_text()
        assert private(Path(".env"))

    def test_secrets_read_back_exactly(self, monkeypatch):
        init()

        assert dotenv_values(".env", interpolate=False)["LINKEDIN_PASSWORD"] == PASSWORD
        # And through the app's own loading
        monkeypatch.setattr(config_module, "load_dotenv", load_dotenv)
        monkeypatch.setenv("LINKEDIN_PASSWORD", "")
        monkeypatch.delenv("LINKEDIN_PASSWORD")
        assert config_module.Config().linkedin_password == PASSWORD

    def test_skipped_secrets_are_left_out(self):
        init(email="", password="", api_key="")

        assert dotenv_values(".env") == {}

    def test_existing_files_are_kept_unless_forced(self):
        Path(".env").write_text("LINKEDIN_EMAIL=old\n")
        Path("config.yaml").write_text("mine: true\n")

        init()
        assert Path(".env").read_text() == "LINKEDIN_EMAIL=old\n"
        assert Path("config.yaml").read_text() == "mine: true\n"

        init(force=True)
        assert dotenv_values(".env")["LINKEDIN_EMAIL"] == "me@example.com"


class TestLogin:
    @pytest.fixture
    def claude(self, monkeypatch):
        import anthropic

        fake = MagicMock()
        monkeypatch.setattr(anthropic, "Anthropic", fake)
        monkeypatch.setattr(setup.shutil, "which", lambda _: None)  # no `ant` CLI
        return fake

    def test_a_pasted_key_is_checked_and_saved_privately(self, claude):
        assert setup.run_login(ask_secret=lambda _: "  sk-ant-test\n") is True

        claude.assert_called_once_with(api_key="sk-ant-test")
        assert private(config_module.config.api_key_file)
        assert config_module.config.anthropic_api_key == "sk-ant-test"
        assert setup._check_claude()[1] == setup.OK

    def test_a_rejected_key_is_not_saved(self, claude):
        import anthropic

        claude.return_value.models.list.side_effect = anthropic.AnthropicError("no")

        assert setup.run_login(ask_secret=lambda _: "sk-ant-bad") is False
        assert not config_module.config.api_key_file.exists()

    def test_the_environment_key_wins(self, claude, monkeypatch):
        setup.run_login(ask_secret=lambda _: "sk-ant-saved")
        monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-env")

        assert config_module.config.anthropic_api_key == "sk-ant-env"

    def test_init_saves_the_key_with_your_user_not_the_folder(self, claude):
        init(api_key="sk-ant-test")

        assert "ANTHROPIC_API_KEY" not in dotenv_values(".env")
        assert config_module.config.anthropic_api_key == "sk-ant-test"


class TestDoctor:
    @pytest.fixture
    def chrome(self, monkeypatch):
        fake = MagicMock()
        fake.return_value.capabilities = {
            "browserName": "chrome",
            "browserVersion": "150.0",
            "chrome": {"chromedriverVersion": "150.0 (abc)"},
        }
        monkeypatch.setattr(browser_module, "headless_chrome", fake)
        return fake

    def test_a_working_chrome_passes(self, chrome):
        assert setup.run_doctor() is True
        chrome.return_value.quit.assert_called_once()

    def test_chrome_that_wont_start_fails_with_a_hint(self, chrome, capsys):
        chrome.side_effect = RuntimeError("session not created: version mismatch")

        assert setup.run_doctor() is False
        assert "browser.binary" in capsys.readouterr().out

    def test_missing_credentials_only_warn(self, chrome, capsys):
        assert setup.run_doctor() is True
        assert "linkedin-spider init" in capsys.readouterr().out

    def test_writes_nothing(self):
        result = CliRunner().invoke(app, ["doctor", "--no-chrome"])

        assert result.exit_code == 0
        assert list(Path(".").iterdir()) == []
