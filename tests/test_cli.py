"""Tests for the command line and its output of untrusted text."""

import importlib
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from linkedin_spider import __version__
from linkedin_spider.cli import commands, display
from linkedin_spider.cli.main import app
from linkedin_spider.models import Profile
from linkedin_spider.utils.export import load_urls

# core/__init__.py and cli/__init__.py replace these submodule names with instances
scraper_module = importlib.import_module("linkedin_spider.core.scraper")
main_module = importlib.import_module("linkedin_spider.cli.main")

runner = CliRunner()
URL = "https://www.linkedin.com/in/ana"


def write_urls(path="urls.txt"):
    Path(path).write_text(URL + "\n")
    return path


@pytest.fixture
def scrape_profiles(monkeypatch):
    fake = MagicMock(return_value=[Profile(url=URL, name="Ana")])
    monkeypatch.setattr(main_module.scraper, "scrape_profiles", fake)
    return fake


class TestVersion:
    def test_prints_the_package_version(self):
        result = runner.invoke(app, ["version"])

        assert result.exit_code == 0
        assert __version__ in result.output

    def test_creates_nothing(self):
        runner.invoke(app, ["version"])

        assert list(Path(".").iterdir()) == []


def test_importing_models_needs_no_browser_and_creates_nothing(tmp_path):
    src = str(Path(__file__).parent.parent / "src")
    code = "import sys, linkedin_spider.models; assert 'selenium' not in sys.modules"

    subprocess.run(
        [sys.executable, "-c", code],
        check=True,
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": src, "PYTHONDONTWRITEBYTECODE": "1"},
    )

    assert list(tmp_path.iterdir()) == []


class TestScrape:
    def test_bad_format_fails_before_scraping(self, scrape_profiles):
        result = runner.invoke(
            app, ["scrape", "--urls", write_urls(), "--format", "pdf"]
        )

        assert result.exit_code == 2
        scrape_profiles.assert_not_called()

    def test_missing_openpyxl_fails_before_scraping(self, scrape_profiles, monkeypatch):
        monkeypatch.setitem(sys.modules, "openpyxl", None)

        result = runner.invoke(
            app, ["scrape", "--urls", write_urls(), "--format", "excel"]
        )

        assert result.exit_code == 1
        scrape_profiles.assert_not_called()

    def test_exports_then_finishes_the_session(self, scrape_profiles, monkeypatch):
        finish = MagicMock()
        monkeypatch.setattr(main_module.scraper, "finish_session", finish)

        result = runner.invoke(
            app, ["scrape", "--urls", write_urls(), "--format", "json"]
        )

        assert result.exit_code == 0
        assert len(list(Path("data").glob("profiles_*.json"))) == 1
        finish.assert_called_once()

    def test_failed_export_keeps_the_session(self, scrape_profiles, monkeypatch):
        finish = MagicMock()
        monkeypatch.setattr(main_module.scraper, "finish_session", finish)
        monkeypatch.setattr(
            main_module.exporter, "export", MagicMock(side_effect=OSError("disk full"))
        )

        result = runner.invoke(
            app, ["scrape", "--urls", write_urls(), "--format", "csv"]
        )

        assert result.exit_code == 1
        finish.assert_not_called()

    def test_format_defaults_to_config(self, scrape_profiles, monkeypatch):
        monkeypatch.setenv("DEFAULT_EXPORT_FORMAT", "json")

        result = runner.invoke(app, ["scrape", "--urls", write_urls()])

        assert result.exit_code == 0
        assert len(list(Path("data").glob("profiles_*.json"))) == 1

    def test_default_url_file_is_in_the_data_dir(self, scrape_profiles, monkeypatch):
        monkeypatch.setenv("DATA_DIR", str(Path("custom").resolve()))
        Path("custom").mkdir()
        write_urls("custom/profile_urls.txt")

        result = runner.invoke(app, ["scrape", "--dry-run"])

        assert result.exit_code == 0
        assert scrape_profiles.call_args.args[0] == [URL]

    def test_missing_url_file_fails(self, scrape_profiles):
        result = runner.invoke(app, ["scrape", "--urls", "nope.txt"])

        assert result.exit_code == 1
        scrape_profiles.assert_not_called()

    def test_error_text_with_brackets_is_reported(self, scrape_profiles):
        scrape_profiles.side_effect = RuntimeError("selenium said [/div]")

        result = runner.invoke(app, ["scrape", "--urls", write_urls()])

        assert result.exit_code == 1
        assert "[/div]" in result.output

    def test_debug_reaches_the_console(self, scrape_profiles):
        logger = main_module.logger
        level_before = logger.level
        handlers_before = [(h, h.level) for h in logger.handlers]
        try:
            runner.invoke(
                app, ["scrape", "--urls", write_urls(), "--debug", "--dry-run"]
            )

            assert logger.level == 10
            assert all(h.level == 10 for h in logger.handlers)
        finally:
            logger.setLevel(level_before)
            for handler, level in handlers_before:
                handler.setLevel(level)


class TestInterruptAndResume:
    """The whole journey through the real CLI, with only the browser replaced."""

    @pytest.fixture
    def parse(self, monkeypatch):
        browser = MagicMock()
        browser.login_linkedin.return_value = True
        monkeypatch.setattr(scraper_module, "browser", browser)
        monkeypatch.setattr(main_module, "scraper", scraper_module.LinkedInScraper())

        fake = MagicMock()
        monkeypatch.setattr(scraper_module.profile_parser, "parse_profile", fake)
        return fake

    @staticmethod
    def exported_names():
        newest = max(
            Path("data").glob("profiles_*.json"), key=lambda p: p.stat().st_mtime_ns
        )
        return [row["name"] for row in json.loads(newest.read_text("utf-8"))]

    def test_ctrl_c_exports_then_resume_exports_everything(self, parse, monkeypatch):
        urls = [f"https://www.linkedin.com/in/u{i}" for i in range(3)]
        Path("urls.txt").write_text("\n".join(urls))
        progress = Path("data/.progress_job.json")
        args = ["--format", "json", "--session", "job", "--output", "first"]

        # First run: one profile scraped, then Ctrl+C
        parse.side_effect = [Profile(url=urls[0], name="First"), KeyboardInterrupt]
        result = runner.invoke(app, ["scrape", "--urls", "urls.txt", *args])

        assert result.exit_code == 0
        assert [
            row["name"]
            for row in json.loads(next(Path("data").glob("first_*.json")).read_text())
        ] == ["First"]
        assert progress.exists()

        # Resume: fresh process state, the rest get scraped, the export has everyone
        monkeypatch.setattr(main_module, "scraper", scraper_module.LinkedInScraper())
        parse.side_effect = [
            Profile(url=urls[1], name="Second"),
            Profile(url=urls[2], name="Third"),
        ]
        result = runner.invoke(app, ["scrape", "--resume", "job", "--format", "json"])

        assert result.exit_code == 0
        assert self.exported_names() == ["First", "Second", "Third"]
        assert not progress.exists()


class TestSearch:
    def test_second_search_adds_to_the_url_file(self, monkeypatch):
        fake = MagicMock(return_value=["https://www.linkedin.com/in/one"])
        monkeypatch.setattr(main_module.scraper, "search_profiles", fake)

        runner.invoke(app, ["search", "x"])
        fake.return_value = ["https://www.linkedin.com/in/two"]
        result = runner.invoke(app, ["search", "y"])

        assert result.exit_code == 0
        assert load_urls(Path("data/profile_urls.txt")) == [
            "https://www.linkedin.com/in/one",
            "https://www.linkedin.com/in/two",
        ]


class TestSessionsCommand:
    def test_corrupt_session_is_reported_and_others_still_listed(self):
        data = Path("data")
        data.mkdir()
        (data / ".progress_bad.json").write_text("{not json")
        (data / ".progress_good.json").write_text(
            '{"session_name": "good", "created_at": "2025-01-01T00:00:00",'
            ' "updated_at": "2025-01-01T00:00:00", "total_urls": 0,'
            ' "completed_urls": [], "failed_urls": [], "skipped_urls": [],'
            ' "remaining_urls": []}'
        )

        result = runner.invoke(app, ["sessions"])

        assert result.exit_code == 0
        assert "good" in result.output
        assert "Can't read progress file" in result.output


class TestUntrustedText:
    NAME = "Bob [/x] [red]Smith"

    def test_profiles_table_shows_brackets_literally(self):
        with display.console.capture() as captured:
            display.show_profiles_table([Profile(url=URL, name=self.NAME)])

        assert self.NAME in captured.get()

    def test_url_list_shows_brackets_literally(self):
        with display.console.capture() as captured:
            display.show_urls_list(["https://www.linkedin.com/in/[/x]"])

        assert "[/x]" in captured.get().replace("\n", "")

    @pytest.mark.parametrize(
        "show", [display.success, display.error, display.warning, display.info]
    )
    def test_messages_show_brackets_literally(self, show):
        with display.console.capture() as captured:
            show(self.NAME)

        assert self.NAME in captured.get()

    def test_prompts_show_brackets_literally(self, monkeypatch):
        monkeypatch.setattr("builtins.input", lambda *_: "")

        with display.console.capture() as captured:
            assert display.confirm(self.NAME) is False

        output = captured.get()
        assert self.NAME in output
        assert "[y/N]" in output


class TestConnectCommand:
    def test_each_person_is_asked_and_the_default_is_no(self, monkeypatch):
        answers = []
        monkeypatch.setattr(
            commands.display,
            "confirm",
            lambda message, default=False: answers.append((message, default)) or False,
        )

        assert commands._confirm_connection("Ana", URL) is False
        assert answers == [(f"Send request to Ana ({URL})?", False)]


class TestJobHunterCli:
    def test_ask_user_takes_a_number_or_free_text(self, monkeypatch):
        from linkedin_spider.core.jobs import Question

        replies = iter(["2", "Barcelona or remote"])
        monkeypatch.setattr(display, "prompt", lambda *args, **kwargs: next(replies))
        questions = [
            Question(question="Remote?", options=["Yes", "No"]),
            Question(question="Where?", options=[]),
        ]

        assert commands.ask_user(questions) == ["No", "Barcelona or remote"]

    def test_cv_without_a_profile_says_what_to_do(self):
        Path("jobs.txt").write_text("https://www.linkedin.com/jobs/view/1/\n")

        result = runner.invoke(app, ["cv", "--jobs", "jobs.txt"])

        assert result.exit_code == 1
        assert "linkedin-spider me" in result.output

    def test_claude_errors_exit_cleanly(self, monkeypatch):
        from linkedin_spider.ai import AIError

        monkeypatch.setattr(
            commands, "plan_search", MagicMock(side_effect=AIError("Set the key [x]"))
        )

        result = runner.invoke(app, ["jobs", "python jobs"])

        assert result.exit_code == 1
        assert "Set the key [x]" in result.output

    def test_inbox_list_shows_what_waits_on_you_without_a_browser(self, monkeypatch):
        from linkedin_spider.core import messages
        from linkedin_spider.core.jobs import Question

        monkeypatch.setattr(commands, "run_inbox", MagicMock())
        ana = messages.Thread("Ana [x]", "Salary?", url="https://x/1/")
        asks = [Question(question="Salary?", options=[])]
        messages.keep(
            ana,
            "left",
            "Happy to talk",
            messages.Draft(summary="Recruiter", reply="", questions=asks, remember=[]),
        )

        result = runner.invoke(app, ["inbox", "--list"])

        assert result.exit_code == 0
        assert "Ana [x]" in result.output and "pending" in result.output
        assert "Salary?" in result.output
        commands.run_inbox.assert_not_called()


class TestBuildingCvs:
    @pytest.fixture
    def setup(self, monkeypatch):
        from linkedin_spider.core.cv import save_me
        from tests.test_cv import make_cv, make_me

        save_me(make_me())
        Path("jobs.txt").write_text("https://www.linkedin.com/jobs/view/42/\n")
        folder = Path("data/cvs")
        folder.mkdir(parents=True)
        (folder / "42-acme.pdf").write_bytes(b"old")
        (folder / "42-acme.json").write_text(make_cv().model_dump_json())
        monkeypatch.setattr(commands, "fetch_job", MagicMock())
        monkeypatch.setattr(commands.browser, "random_delay", MagicMock())
        build = MagicMock(return_value=folder / "42-acme.pdf")
        monkeypatch.setattr(commands, "build_cv", build)
        return build

    def test_existing_cvs_are_kept(self, setup):
        commands.run_build_cvs(Path("jobs.txt"))

        setup.assert_not_called()

    def test_rebuild_writes_new_ones(self, setup):
        commands.run_build_cvs(Path("jobs.txt"), rebuild=True)

        setup.assert_called_once()

    def test_no_cv_built_exits_with_an_error(self, setup):
        from linkedin_spider.core.cv import CVError

        setup.side_effect = CVError("Gave up")

        result = runner.invoke(app, ["cv", "--jobs", "jobs.txt", "--rebuild"])

        assert result.exit_code == 1
        assert "No CV could be built" in result.output

    def test_docx_for_an_existing_cv_needs_no_claude(self, setup):
        commands.run_build_cvs(Path("jobs.txt"), docx=True)

        setup.assert_not_called()
        assert Path("data/cvs/42-acme.docx").exists()


class TestFindingJobs:
    def test_poor_fits_are_dropped(self, monkeypatch):
        from linkedin_spider.core.jobs import Job, Search, SearchPlan

        plan = SearchPlan(
            questions=[],
            summary="python",
            searches=[Search(keywords="python", location="")],
            workplace=[],
            experience=[],
            job_types=[],
            posted_within_days=0,
            easy_apply_only=False,
            max_results=10,
        )
        monkeypatch.setattr(commands, "plan_search", lambda *a: plan)
        monkeypatch.setattr(display, "confirm", lambda *a, **k: True)
        monkeypatch.setattr(
            commands, "search_jobs", lambda p: [Job(job_id="1"), Job(job_id="2")]
        )
        monkeypatch.setattr(
            commands,
            "rank_jobs",
            lambda request, jobs, profile: [
                Job(job_id="2", fit="8"),
                Job(job_id="1", fit="2"),
            ],
        )
        write = MagicMock(return_value=Path("jobs.csv"))
        monkeypatch.setattr(commands, "write_jobs_csv", write)

        commands.run_find_jobs("python", min_fit=4)

        assert [j.job_id for j in write.call_args.args[0]] == ["2"]

    def test_jobs_you_applied_to_are_left_out(self, monkeypatch):
        from linkedin_spider.core.applications import log_outcome
        from linkedin_spider.core.jobs import Job, Search, SearchPlan

        monkeypatch.setattr(
            commands,
            "plan_search",
            lambda *a: SearchPlan(
                questions=[],
                summary="python",
                searches=[Search(keywords="python", location="")],
                workplace=[],
                experience=[],
                job_types=[],
                posted_within_days=0,
                easy_apply_only=False,
                max_results=10,
            ),
        )
        monkeypatch.setattr(
            commands, "search_jobs", lambda p: [Job(job_id="1"), Job(job_id="2")]
        )
        log_outcome(Job(job_id="1"), "applied")
        write = MagicMock(return_value=Path("jobs.csv"))
        monkeypatch.setattr(commands, "write_jobs_csv", write)

        commands.run_find_jobs("python", rank=False, confirm=False)

        assert [j.job_id for j in write.call_args.args[0]] == ["2"]


class TestConfirmingApplications:
    def test_view_opens_the_documents_then_asks_again(self, monkeypatch, tmp_path):
        from linkedin_spider.core.jobs import Job

        cv = tmp_path / "cv.pdf"
        cv.write_bytes(b"pdf")
        replies = iter(["v", "y"])
        monkeypatch.setattr(display, "prompt", lambda *a, **k: next(replies))
        opened = MagicMock()
        monkeypatch.setattr(commands.webbrowser, "open", opened)

        assert commands._confirm_application(Job(job_id="1"), {"Q": "A"}, [cv]) is True
        opened.assert_called_once_with(cv.resolve().as_uri())

    def test_anything_but_yes_declines(self, monkeypatch):
        from linkedin_spider.core.jobs import Job

        monkeypatch.setattr(display, "prompt", lambda *a, **k: "")

        assert commands._confirm_application(Job(job_id="1"), {}, []) is False


class TestOneDataFolder:
    def test_old_data_here_is_copied_once(self, monkeypatch, tmp_path):
        from linkedin_spider.cli.main import adopt_local_data
        from linkedin_spider.utils import config

        monkeypatch.setenv("DATA_DIR", str(tmp_path / "home" / "data"))
        Path("data/cvs").mkdir(parents=True)
        Path("data/me.json").write_text("{}")
        warn = MagicMock()
        monkeypatch.setattr(display, "warning", warn)

        adopt_local_data()

        assert (config.data_dir / "me.json").read_text() == "{}"
        assert Path("data/me.json").exists()
        warn.assert_not_called()

        adopt_local_data()

        warn.assert_called_once()

    def test_nothing_to_do_without_old_data(self, monkeypatch, tmp_path):
        from linkedin_spider.cli.main import adopt_local_data
        from linkedin_spider.utils import config

        monkeypatch.setenv("DATA_DIR", str(tmp_path / "home" / "data"))
        Path("data").mkdir()

        adopt_local_data()

        assert not config.data_dir.exists()
