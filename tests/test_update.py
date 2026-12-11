"""Tests for updating to the latest release before running."""

import sys
from unittest.mock import MagicMock

import pytest

from linkedin_spider.cli import update


def test_parse_version():
    assert update.parse_version("v0.10.0") > update.parse_version("0.9.9")
    assert update.parse_version("v0.4.0") == update.parse_version("0.4.0+local")


def test_a_checkout_or_dev_install_is_left_alone(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    assert update.installer() is None  # the test venv: neither uv nor pipx

    (tmp_path / "uv-receipt.toml").write_text(
        '[tool]\nrequirements = [{ name = "x", directory = "/src" }]\n'
    )
    assert update.installer() is None

    (tmp_path / "uv-receipt.toml").write_text(
        '[tool]\nrequirements = [{ name = "x", url = "https://x/v1.zip" }]\n'
    )
    assert update.installer() == "uv"


@pytest.fixture
def installed(monkeypatch):
    """A uv-installed 0.4.0, with no real install, restart or network."""
    monkeypatch.setenv(update.RESTARTED, "")  # restored after the test
    monkeypatch.setattr(update, "__version__", "0.4.0")
    monkeypatch.setattr(update, "installer", lambda: "uv")
    monkeypatch.setattr(update.shutil, "which", lambda tool: "/bin/" + tool)
    monkeypatch.setattr(update.sys, "platform", "linux")
    run = MagicMock(return_value=MagicMock(returncode=0))
    monkeypatch.setattr(update.subprocess, "run", run)
    monkeypatch.setattr(update.os, "execv", MagicMock())
    return run


def test_installs_a_newer_release_and_restarts(monkeypatch, installed):
    monkeypatch.setattr(update, "latest_tag", lambda: "v0.5.0")
    update.update()

    command = installed.call_args.args[0]
    assert command[:4] == ["uv", "tool", "install", "--force"]
    assert command[-1].endswith("/archive/refs/tags/v0.5.0.zip")
    update.os.execv.assert_called_once()
    assert update.os.environ[update.RESTARTED] == "1"


def test_nothing_happens_when_up_to_date_or_offline(monkeypatch, installed):
    monkeypatch.setattr(update, "latest_tag", lambda: "v0.4.0")
    update.update()

    def offline():
        raise OSError("no network")

    monkeypatch.setattr(update, "latest_tag", offline)
    update.update()

    installed.assert_not_called()
    update.os.execv.assert_not_called()
