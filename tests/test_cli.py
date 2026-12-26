"""Tests for the command line and its output of untrusted text."""

import importlib
import os
import shlex
import subprocess
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from linkedin_spider import __version__
from linkedin_spider.cli import commands, display
from linkedin_spider.cli.main import app
from tests.test_people import person

# core/__init__.py and cli/__init__.py replace these submodule names with instances
main_module = importlib.import_module("linkedin_spider.cli.main")
people = importlib.import_module("linkedin_spider.core.people")

runner = CliRunner()
URL = "https://www.linkedin.com/in/ana"


def write_urls(path="urls.txt"):
    Path(path).write_text(URL + "\n")
    return path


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


class TestPeopleCommands:
    def test_urls_from_a_file_start_a_list(self):
        result = runner.invoke(
            app, ["search", "doctors", "Doctors in Barcelona", "--urls", write_urls()]
        )

        assert result.exit_code == 0
        kept = people.load_list("doctors")
        assert kept.audience == "Doctors in Barcelona"
        assert list(kept.people) == [URL]

    def test_new_list_without_who_its_for_says_what_to_do(self):
        result = runner.invoke(app, ["search", "doctors", "--urls", write_urls()])

        assert result.exit_code == 1
        assert "Say who the list is for" in result.output

    def test_search_shows_the_plan_and_asks(self, monkeypatch):
        plan = people.Queries(
            summary="Doctors [/x]", queries=['site:linkedin.com/in "médico"']
        )
        monkeypatch.setattr(people, "plan_queries", lambda *a: plan)
        search = MagicMock()
        monkeypatch.setattr(people.google_scraper, "search", search)

        result = runner.invoke(app, ["search", "doctors", "Doctors"], input="n\n")

        assert result.exit_code == 0
        assert "Doctors [/x]" in result.output
        assert '"médico"' in result.output
        assert "Nothing searched" in result.output
        search.assert_not_called()
        assert people.load_list("doctors").audience == "Doctors"

    def test_scrape_without_a_list_fails(self):
        result = runner.invoke(app, ["scrape", "nobody"])

        assert result.exit_code == 1
        assert "run search first" in result.output

    def test_outreach_needs_your_profile(self):
        result = runner.invoke(app, ["outreach", "doctors", "Feedback"])

        assert result.exit_code == 1
        assert "linkedin-spider me" in result.output

    def test_people_lists_the_lists_then_one(self):
        kept = people.PeopleList(audience="Doctors")
        kept.people[URL] = people.Entry(
            url=URL, status="read", fit=8, profile=person("Bob [/x] [red]Smith")
        )
        people.save_list("doctors", kept)

        lists = runner.invoke(app, ["people"])
        one = runner.invoke(app, ["people", "doctors"])

        assert lists.exit_code == one.exit_code == 0
        assert "doctors" in lists.output
        assert "Bob [/x] [red]Smith" in one.output.replace("\n", "")


class TestReviewingOutreach:
    def test_shows_the_draft_and_the_default_is_no(self, monkeypatch):
        asked = []
        monkeypatch.setattr(
            commands.display,
            "prompt",
            lambda message, default=None, **_: asked.append(default) or default,
        )
        entry = people.Entry(url=URL, fit=8, profile=person("Ana [/x]"))
        draft = commands.outreach.Draft(text="Hola [b]Ana", hook="Clínica", skip="")

        with display.console.capture() as captured:
            answer = commands._review_outreach(entry, draft, "invite")

        assert answer == "n" and asked == ["n"]
        output = captured.get()
        assert "Ana [/x]" in output and "Hola [b]Ana" in output
        assert "connection request" in output

    def test_a_request_without_a_note_only_asks_to_connect(self, monkeypatch):
        asked = []
        monkeypatch.setattr(
            commands.display,
            "prompt",
            lambda message, default=None, **_: (
                asked.append((message, default)) or default
            ),
        )
        entry = people.Entry(url=URL, fit=8, profile=person("Ana [/x]"))
        empty = commands.outreach.Draft(text="", hook="", skip="")

        with display.console.capture() as captured:
            answer = commands._review_outreach(entry, empty, "invite")

        assert answer == "n"
        assert asked == [("Connect? [y]es / [n]o, never contact them", "n")]
        assert "without a note" in captured.get()


class TestAutomaticOutreach:
    def test_sends_unless_claude_would_skip(self):
        entry = people.Entry(url=URL, profile=person())
        draft = commands.outreach.Draft(text="Hola", hook="Clínica", skip="")

        assert commands._auto_review(entry, draft, "invite") == "yes"
        draft.skip = "Not an investor"
        assert commands._auto_review(entry, draft, "inmail") == "no"


class TestCampaign:
    def test_asks_once_then_searches_reads_and_writes(self, monkeypatch):
        monkeypatch.setattr(commands, "_require_me", lambda: None)
        monkeypatch.setattr(commands.display, "confirm", lambda *a, **k: True)
        brief = people.Brief(
            questions=[], summary="Seed VCs", audience="Seed VCs", goal="A call"
        )
        plan = MagicMock(return_value=brief)
        monkeypatch.setattr(commands.people, "plan_campaign", plan)
        steps = MagicMock()
        steps.outreach.return_value = {"sent": 3}
        monkeypatch.setattr(commands, "run_search_people", steps.search)
        monkeypatch.setattr(commands, "run_scrape_people", steps.scrape)
        monkeypatch.setattr(commands, "run_outreach", steps.outreach)

        assert commands.run_campaign("investors", "seed", auto=True) == {"sent": 3}
        # Run again, it carries on with what it was told
        commands.run_campaign("investors", auto=True)

        plan.assert_called_once()
        kept = people.load_list("investors")
        assert (kept.audience, kept.goal) == ("Seed VCs", "A call")
        steps.search.assert_called_with("investors", "Seed VCs", confirm=False)
        steps.scrape.assert_called_with("investors", max_profiles=20)
        steps.outreach.assert_called_with("investors", most=10, auto=True)

    def test_the_cron_line_runs_from_here_by_its_full_path(self, monkeypatch, tmp_path):
        people.save_list("clinics", people.PeopleList(audience="Clinics", goal="Demo"))
        monkeypatch.setattr(commands, "_require_me", lambda: None)
        for step in ("run_search_people", "run_scrape_people", "run_outreach"):
            monkeypatch.setattr(commands, step, MagicMock(return_value={}))
        monkeypatch.setattr(
            commands.shutil, "which", lambda name: "/opt/my tools/linkedin-spider"
        )
        shown = []
        monkeypatch.setattr(commands.display, "info", shown.append)
        monkeypatch.chdir(tmp_path)

        commands.run_campaign("clients", auto=True, list_name="clinics")

        # cron starts in your home folder: config.yaml and .env are read from here
        assert (
            f"0 10 * * * cd {shlex.quote(str(tmp_path))} && '/opt/my tools/linkedin-spider' clients "
            "--auto --list clinics"
        ) in shown[-1]


class TestUntrustedText:
    NAME = "Bob [/x] [red]Smith"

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


def test_scrolling_stops_once_nothing_more_loads(monkeypatch):
    import importlib
    from unittest.mock import MagicMock

    browser_module = importlib.import_module("linkedin_spider.core.browser")

    manager = browser_module.BrowserManager()
    manager.driver = MagicMock()
    # Scrolling down, then at the bottom while more loads, then nothing more
    manager.driver.execute_script.side_effect = [
        [False, 1000],
        [True, 2000],
        [True, 3000],
        [True, 3000],
        [True, 3000],
    ]
    monkeypatch.setattr(browser_module.time, "sleep", lambda s: None)

    manager.scroll_page(60)

    assert manager.driver.execute_script.call_count == 4
