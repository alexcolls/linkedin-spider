"""Tests for the browser: logging in to LinkedIn and the Chrome profile it keeps."""

import importlib
from unittest.mock import MagicMock

import pytest

from tests.conftest import private


class TestLogin:
    @pytest.fixture
    def manager(self, monkeypatch):
        browser_module = importlib.import_module("linkedin_spider.core.browser")
        monkeypatch.setenv("LINKEDIN_EMAIL", "me@example.com")
        monkeypatch.setenv("LINKEDIN_PASSWORD", "pw")
        monkeypatch.setattr(browser_module.time, "sleep", lambda _: None)
        manager = browser_module.BrowserManager()
        manager.driver = MagicMock()
        manager.wait = MagicMock()
        return manager

    def test_existing_session_counts_as_logged_in(self, manager):
        manager.driver.current_url = "https://www.linkedin.com/feed/"

        assert manager.login_linkedin() is True
        manager.driver.find_element.assert_not_called()

    def test_feed_in_a_profile_slug_is_not_a_session(self, manager):
        browser_module = importlib.import_module("linkedin_spider.core.browser")

        assert not browser_module.is_logged_in_url("https://www.linkedin.com/in/feed")

    def test_without_credentials_you_log_in_in_the_window(self, manager, monkeypatch):
        browser_module = importlib.import_module("linkedin_spider.core.browser")
        monkeypatch.delenv("LINKEDIN_PASSWORD")
        manager.driver.current_url = "https://www.linkedin.com/login"
        wait = MagicMock()
        monkeypatch.setattr(browser_module, "WebDriverWait", wait)

        assert manager.login_linkedin() is True
        manager.driver.find_element.assert_not_called()
        assert wait.call_args.args[1] == browser_module.LOGIN_TIMEOUT_VISIBLE

    def test_a_task_can_be_stopped_while_you_log_in(self, manager, monkeypatch):
        monkeypatch.delenv("LINKEDIN_PASSWORD")
        manager.driver.current_url = "https://www.linkedin.com/login"
        manager.cancelled.set()

        with pytest.raises(KeyboardInterrupt):
            manager.login_linkedin()

    def test_headless_without_credentials_fails(self, manager, monkeypatch):
        monkeypatch.delenv("LINKEDIN_PASSWORD")
        monkeypatch.setenv("HEADLESS", "true")
        manager.driver.current_url = "https://www.linkedin.com/login"

        assert manager.login_linkedin() is False

    def test_a_page_load_reopens_a_browser_that_died(self, manager, monkeypatch):
        browser_module = importlib.import_module("linkedin_spider.core.browser")
        dead = manager.driver
        dead.get.side_effect = browser_module.InvalidSessionIdException("gone")
        fresh = MagicMock()
        monkeypatch.setattr(manager, "create_driver", lambda: fresh)

        manager.get("https://www.linkedin.com/jobs/view/1/")

        fresh.get.assert_called_once_with("https://www.linkedin.com/jobs/view/1/")
        assert manager.driver is fresh


class TestChromeProfile:
    @pytest.fixture
    def chrome(self, monkeypatch):
        browser_module = importlib.import_module("linkedin_spider.core.browser")
        fake = MagicMock()
        monkeypatch.setattr(browser_module.webdriver, "Chrome", fake)
        return lambda: fake.call_args.kwargs["options"].arguments

    def test_keeps_a_private_profile_and_the_real_user_agent(
        self, chrome, tmp_path, monkeypatch
    ):

        browser_module = importlib.import_module("linkedin_spider.core.browser")
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
        browser_module.BrowserManager().create_driver()

        profile = tmp_path / "linkedin-spider" / "chrome-profile"
        assert f"--user-data-dir={profile}" in chrome()
        assert private(profile, 0o700)
        assert not any(a.startswith("user-agent=") for a in chrome())

    def test_none_starts_fresh(self, chrome, monkeypatch):
        browser_module = importlib.import_module("linkedin_spider.core.browser")
        monkeypatch.setenv("CHROME_PROFILE", "none")
        browser_module.BrowserManager().create_driver()

        assert not any(a.startswith("--user-data-dir") for a in chrome())

    def test_selenium_sends_no_usage_stats(self):
        import os

        importlib.import_module("linkedin_spider.core.browser")
        assert os.environ["SE_AVOID_STATS"] == "true"
