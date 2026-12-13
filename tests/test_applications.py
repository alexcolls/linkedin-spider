"""Tests for the application log, what each one sent, and statuses from LinkedIn."""

import csv
import importlib
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest

apps = importlib.import_module("linkedin_spider.core.applications")
jobs_module = importlib.import_module("linkedin_spider.core.jobs")
parser_module = importlib.import_module("linkedin_spider.core.profile_parser")
Job = jobs_module.Job


def logged():
    with open(apps.log_path(), encoding="utf-8", newline="") as f:
        return [(row["job_id"], row["status"]) for row in csv.DictReader(f)]


class TestLog:
    def test_each_application_with_its_latest_status(self):
        apps.log_outcome(
            Job("1", title="Engineer", company="Acme"), "applied", Path("a.pdf")
        )
        apps.log_outcome(Job("2", title="Tester"), "declined")
        apps.log_outcome(Job("3", title="Dev"), "applied")
        apps.log_outcome(Job("1"), "viewed")

        found = {row["job_id"]: row for row in apps.applications()}

        assert set(found) == {"1", "3"}
        assert found["1"]["status"] == "viewed"
        assert found["1"]["title"] == "Engineer" and found["1"]["cv"] == "a.pdf"
        assert found["1"]["applied"]
        assert apps.applied_job_ids() == {"1", "3"}

    def test_what_was_sent_is_kept_with_the_posting(self):
        apps.record(
            Job("5", title="T", description="Desc"), {"Q": "A"}, [Path("cv.pdf")]
        )

        saved = jobs_module.load_saved_job("5")
        assert saved["description"] == "Desc"
        assert saved["application"]["answers"] == {"Q": "A"}
        assert saved["application"]["documents"] == ["cv.pdf"]


class TestStatuses:
    @pytest.fixture
    def linkedin(self, monkeypatch):
        fake = MagicMock(current_url="https://www.linkedin.com/my-items/saved-jobs/")
        fake.login_linkedin.return_value = True
        pages = [
            [["1", "Engineer\nAcme\nApplication viewed"]],
            [["9", "Dev\nBeta\nApplied 2d ago"]],
        ]
        shown = [0]

        def run(script, *args):
            if script == apps.NEXT_PAGE_JS:
                if args[0] >= len(pages):
                    return False
                shown[0] = args[0]
                return True
            return pages[shown[0]]

        fake.driver.execute_script.side_effect = run
        fake.get.side_effect = lambda url: shown.__setitem__(0, 0)
        monkeypatch.setattr(apps, "browser", fake)
        return fake

    @pytest.fixture
    def claude(self, monkeypatch):
        cards = [
            apps.AppliedCard(
                job_id="1",
                title="Engineer",
                company="Acme",
                status="viewed",
                days_ago=3,
            ),
            apps.AppliedCard(
                job_id="9", title="Dev", company="Beta", status="applied", days_ago=60
            ),
            # Not on the page: never logged
            apps.AppliedCard(
                job_id="7", title="X", company="Y", status="rejected", days_ago=None
            ),
        ]
        ask = MagicMock(return_value=apps.AppliedCards(cards=cards))
        monkeypatch.setattr(apps.ai, "ask", ask)
        return ask

    def test_changes_are_logged_and_outside_applications_remembered(
        self, linkedin, claude
    ):
        apps.log_outcome(Job("1", title="Engineer"), "applied")

        counts = apps.check_statuses()

        assert counts == {"new": 1, "changed": 1, "unchanged": 0}
        assert logged() == [("1", "applied"), ("1", "viewed"), ("9", "applied")]
        assert "Application viewed" in claude.call_args.args[2][0]["content"]
        dates = {row["job_id"]: row["applied"][:10] for row in apps.applications()}
        assert dates["9"] == f"{datetime.now() - timedelta(days=60):%Y-%m-%d}"
        assert dates["1"] == f"{datetime.now():%Y-%m-%d}"

        assert apps.check_statuses() == {"new": 0, "changed": 0, "unchanged": 2}
        assert len(logged()) == 3

    def test_every_page_is_read_until_the_last(self, linkedin, claude):
        assert set(apps.read_applied_cards()) == {"1", "9"}
        assert linkedin.get.call_count == 1
        assert linkedin.random_delay.call_count == 2

    def test_needs_a_login(self, linkedin, claude):
        linkedin.login_linkedin.return_value = False

        with pytest.raises(parser_module.SessionBlocked):
            apps.check_statuses()
