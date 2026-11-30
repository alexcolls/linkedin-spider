"""Tests for first-run setup: init and doctor."""

import importlib
import stat
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from dotenv import dotenv_values, load_dotenv
from typer.testing import CliRunner

from linkedin_spider.cli.main import app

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
        assert stat.S_IMODE(Path(".env").stat().st_mode) == 0o600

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
