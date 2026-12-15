"""Pytest configuration and fixtures."""

import importlib
import logging
import stat
import sys
from pathlib import Path

import pytest

from linkedin_spider.models import Profile
from linkedin_spider.utils.logger import logger

# core/__init__.py and utils/__init__.py replace these submodule names with instances
config_module = importlib.import_module("linkedin_spider.utils.config")

CONFIG_ENV_VARS = [
    "LINKEDIN_EMAIL",
    "LINKEDIN_PASSWORD",
    "DATA_DIR",
    "MAX_SEARCH_PAGES",
    "TIMESTAMP_FILENAMES",
    "LOG_LEVEL",
    "LOG_FILE",
    "HEADLESS",
    "MIN_DELAY",
    "MAX_DELAY",
    "SCROLL_DURATION",
    "CHROME_NO_SANDBOX",
    "ENABLE_VPN",
    "VPN_COMMAND",
    "AI_MODEL",
    "CHROME_BINARY",
    "CHROME_PROFILE",
    "XDG_DATA_HOME",
    "CV_DESIGN",
    "CV_PHOTO",
    "CV_REVIEW",
    "COVER_LETTERS",
    "AUTO_APPLY",
    "AUTO_REPLY",
    "ANTHROPIC_API_KEY",
]


@pytest.fixture(autouse=True)
def isolated_environment(tmp_path, monkeypatch):
    """Run every test in an empty directory, unaffected by the developer's setup."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(config_module, "load_dotenv", lambda *_, **__: None)
    for name in CONFIG_ENV_VARS:
        monkeypatch.delenv(name, raising=False)
    # Keys `login` saves go here, not to the developer's own config folder
    for name in ("XDG_CONFIG_HOME", "APPDATA"):
        monkeypatch.setenv(name, str(tmp_path / "user-config"))
    # And the app's own folder, so nothing reaches ~/.local/share. The data folder
    # is ./data, where the tests look for what they save.
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "user-data"))
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))

    yield

    for handler in [h for h in logger.handlers if isinstance(h, logging.FileHandler)]:
        logger.removeHandler(handler)
        handler.close()


@pytest.fixture
def sample_profiles():
    """Create multiple sample profiles for testing."""
    return [
        Profile(
            url="https://www.linkedin.com/in/johndoe",
            name="John Doe",
            title="Software Engineer",
        ),
        Profile(
            url="https://www.linkedin.com/in/janedoe",
            name="Jane Doe",
            title="Data Scientist",
        ),
    ]


def private(path, bits=0o600) -> bool:
    """
    Whether only the owner can read it.

    Windows has no permission bits to check: files in the user's folders are
    private through its access lists.
    """
    return sys.platform == "win32" or stat.S_IMODE(Path(path).stat().st_mode) == bits
