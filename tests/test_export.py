"""Tests for exports, URL files and other files holding sensitive data."""

import json
import pickle
from pathlib import Path

import pytest

from linkedin_spider.utils.export import load_urls, neutralize_formula, timestamped
from linkedin_spider.utils.session import SessionManager
from linkedin_spider.utils.vpn import VPNManager
from tests.conftest import private

FORMULA = '=HYPERLINK("http://evil.example","click")'


class TestFormulaInjection:
    @pytest.mark.parametrize("payload", [FORMULA, "+1+1", "-1+1", "@SUM(A1)"])
    def test_formulas_are_neutralized(self, payload):
        assert neutralize_formula(payload) == "'" + payload

    @pytest.mark.parametrize("value", ["Ana García", "", 3])
    def test_ordinary_values_are_untouched(self, value):
        assert neutralize_formula(value) == value


class TestTimestampedNames:
    def test_in_the_data_folder_with_a_timestamp(self):
        path = timestamped("jobs", "csv")

        assert path.parent == Path("data").resolve()
        assert path.name.startswith("jobs_") and path.suffix == ".csv"
        assert not path.exists()

    def test_timestamp_can_be_turned_off(self, monkeypatch):
        monkeypatch.setenv("TIMESTAMP_FILENAMES", "false")

        assert timestamped("jobs", "csv").name == "jobs.csv"


class TestUrlFiles:
    def test_load_cleans_and_filters(self, tmp_path):
        path = tmp_path / "urls.txt"
        path.write_text(
            "https://es.linkedin.com/in/a/\n"
            "\n"
            "https://www.linkedin.com/in/a?trk=x\n"
            "https://evil.example/in/b\n"
            "https://www.linkedin.com/in/c\n"
        )

        assert load_urls(path) == [
            "https://www.linkedin.com/in/a",
            "https://www.linkedin.com/in/c",
        ]


class TestCookieFiles:
    COOKIES = [{"name": "li_at", "value": "secret"}]

    def test_round_trip_is_json_and_owner_only(self, tmp_path):
        manager = SessionManager(tmp_path / "cookies.json")

        assert manager.save_cookies(self.COOKIES)

        assert json.loads(manager.cookie_path.read_text()) == self.COOKIES
        assert private(manager.cookie_path)
        assert manager.load_cookies() == self.COOKIES

    def test_pickle_file_is_never_executed(self, tmp_path):
        marker = tmp_path / "executed"

        class Payload:
            def __reduce__(self):
                return (Path.touch, (marker,))

        path = tmp_path / "cookies.pkl"
        path.write_bytes(pickle.dumps(Payload()))

        assert SessionManager(path).load_cookies() == []
        assert not marker.exists()

    def test_k8s_secret_is_owner_only(self, tmp_path):
        path = tmp_path / "k8s" / "linkedin-cookies-secret.yaml"

        assert SessionManager().create_k8s_secret_yaml(self.COOKIES, path)

        assert private(path)


class TestVpnCommands:
    @pytest.fixture
    def calls(self, monkeypatch):
        recorded = []

        class Result:
            returncode = 1
            stdout = stderr = ""

        def fake_run(*args, **kwargs):
            recorded.append((args, kwargs))
            return Result()

        monkeypatch.setattr("subprocess.run", fake_run)
        return recorded

    def test_connect_doesnt_use_a_shell(self, calls):
        VPNManager(command="vpn connect; touch /tmp/pwned", enabled=True).connect()

        (args, kwargs) = calls[0]
        assert args[0] == ["vpn", "connect;", "touch", "/tmp/pwned"]
        assert not kwargs.get("shell")

    def test_disconnect_doesnt_kill_other_tunnels(self, calls):
        VPNManager(command="vpn", enabled=True).disconnect()

        assert calls
        for args, kwargs in calls:
            assert "killall" not in args[0]
            assert not kwargs.get("shell")
