"""Tests for planning job searches, reading results and saving them."""

import csv
import importlib
from pathlib import Path
from unittest.mock import MagicMock, PropertyMock
from urllib.parse import parse_qs, urlparse

import pytest

from tests.conftest import private

jobs_module = importlib.import_module("linkedin_spider.core.jobs")
parser_module = importlib.import_module("linkedin_spider.core.profile_parser")

Job = jobs_module.Job
Question = jobs_module.Question
Search = jobs_module.Search
SearchPlan = jobs_module.SearchPlan
parse_job_id = jobs_module.parse_job_id

# Trimmed from LinkedIn's logged-out search results
CARDS_HTML = """
<li><div class="base-card base-search-card job-search-card"
     data-entity-urn="urn:li:jobPosting:4493814435">
  <a class="base-card__full-link"
     href="https://es.linkedin.com/jobs/view/backend-python-at-indra-4493814435?position=1"></a>
  <h3 class="base-search-card__title">Ingeniero/a Backend Python</h3>
  <h4 class="base-search-card__subtitle"><a>Indra Group</a></h4>
  <span class="job-search-card__location">Barcelona, Catalonia, Spain</span>
  <time class="job-search-card__listdate" datetime="2026-11-26">4 days ago</time>
</div></li>
<li><div class="base-card job-search-card" data-entity-urn="urn:li:jobPosting:4400000001">
  <h3 class="base-search-card__title">=HYPERLINK("evil")</h3>
  <h4 class="base-search-card__subtitle">Acme</h4>
</div></li>
"""

POSTING_HTML = """
<h2 class="top-card-layout__title">Ingeniero/a Backend Python</h2>
<a class="topcard__org-name-link">Indra Group</a>
<span class="topcard__flavor--bullet">Barcelona, Spain</span>
<div class="show-more-less-html__markup"><p>Buscamos Python.</p><ul><li>Django</li></ul></div>
<ul class="description__job-criteria-list"><li>Seniority level Mid-Senior</li></ul>
"""


def plan(**overrides):
    fields = dict(
        questions=[],
        summary="Python jobs",
        searches=[Search(keywords="python", location="Spain")],
        workplace=[],
        experience=[],
        job_types=[],
        posted_within_days=0,
        easy_apply_only=False,
        max_results=50,
    )
    fields.update(overrides)
    return SearchPlan(**fields)


class TestJobIds:
    @pytest.mark.parametrize(
        "text",
        [
            "4493814435",
            "https://www.linkedin.com/jobs/view/4493814435/",
            "https://es.linkedin.com/jobs/view/backend-python-at-indra-4493814435?trk=x",
            "https://www.linkedin.com/jobs/search/?currentJobId=4493814435&keywords=x",
        ],
    )
    def test_reads_the_id(self, text):
        assert parse_job_id(text) == "4493814435"

    @pytest.mark.parametrize(
        "text",
        [
            "https://evil.example/jobs/view/4493814435/",
            "https://linkedin.com.evil.example/jobs/view/4493814435/",
            "https://www.linkedin.com/in/ana",
            "javascript:alert(1)",
            "",
        ],
    )
    def test_rejects_anything_else(self, text):
        assert parse_job_id(text) is None

    def test_url_is_canonical(self):
        assert Job(job_id="1").url == "https://www.linkedin.com/jobs/view/1/"


class TestSearchUrl:
    def test_maps_every_filter(self):
        url = jobs_module.build_search_url(
            plan(
                workplace=["remote", "hybrid"],
                experience=["mid_senior", "director"],
                job_types=["full_time", "contract"],
                posted_within_days=7,
                easy_apply_only=True,
            ),
            Search(keywords="python OR golang", location="Spain"),
            start=10,
        )

        params = {k: v[0] for k, v in parse_qs(urlparse(url).query).items()}
        assert urlparse(url).hostname == "www.linkedin.com"
        assert params == {
            "keywords": "python OR golang",
            "location": "Spain",
            "f_WT": "2,3",
            "f_E": "4,5",
            "f_JT": "F,C",
            "f_TPR": "r604800",
            "f_AL": "true",
            "start": "10",
        }

    def test_leaves_out_unset_filters(self):
        url = jobs_module.build_search_url(plan(), Search(keywords="x", location=""))

        assert set(parse_qs(urlparse(url).query)) == {"keywords", "start"}


class TestReadingPages:
    def test_reads_job_cards(self):
        jobs = jobs_module.parse_job_cards(CARDS_HTML)

        assert [j.job_id for j in jobs] == ["4493814435", "4400000001"]
        assert jobs[0].title == "Ingeniero/a Backend Python"
        assert jobs[0].company == "Indra Group"
        assert jobs[0].location == "Barcelona, Catalonia, Spain"
        assert jobs[0].posted == "2026-11-26"

    def test_fetch_job_reads_the_description(self, monkeypatch):
        page = MagicMock(
            page_source=POSTING_HTML, current_url="https://www.linkedin.com/x"
        )
        monkeypatch.setattr(jobs_module, "browser", page)

        job = jobs_module.fetch_job(Job(job_id="4493814435"))

        assert job.title == "Ingeniero/a Backend Python"
        assert job.company == "Indra Group"
        assert "Buscamos Python." in job.description
        assert "Django" in job.description
        assert "Seniority level" in job.description

    def test_a_posting_read_once_is_kept_and_reused(self, monkeypatch):
        page = MagicMock(
            page_source=POSTING_HTML, current_url="https://www.linkedin.com/x"
        )
        monkeypatch.setattr(jobs_module, "browser", page)
        jobs_module.fetch_job(Job(job_id="4493814435"))
        page.reset_mock()
        assert jobs_module.posting_saved("4493814435")
        assert private(jobs_module.job_path("4493814435"))

        job = jobs_module.fetch_job(Job(job_id="4493814435", title="Mine"))

        page.get.assert_not_called()
        assert job.title == "Mine" and "Buscamos Python." in job.description
        assert job.company == "Indra Group"

    def test_only_job_ids_name_files(self):
        with pytest.raises(ValueError):
            jobs_module.job_path("../me")

    def test_closed_job_without_description_fails(self, monkeypatch):
        page = MagicMock(
            page_source="<html></html>", current_url="https://www.linkedin.com/x"
        )
        monkeypatch.setattr(jobs_module, "browser", page)

        with pytest.raises(ValueError):
            jobs_module.fetch_job(Job(job_id="1"))


class TestSearching:
    @pytest.fixture
    def browser(self, monkeypatch):
        fake = MagicMock(current_url="https://www.linkedin.com/jobs-guest/x")
        monkeypatch.setattr(jobs_module, "browser", fake)
        return fake

    def test_pages_until_results_run_out(self, browser):
        type(browser).page_source = PropertyMock(side_effect=[CARDS_HTML, CARDS_HTML])

        jobs = jobs_module.search_jobs(plan(easy_apply_only=True))

        assert [j.job_id for j in jobs] == ["4493814435", "4400000001"]
        assert all(
            j.easy_apply == "yes" and j.search == "python in Spain" for j in jobs
        )
        # A page with nothing new ends the search
        assert browser.get.call_count == 2

    def test_stops_at_max_results(self, browser):
        browser.page_source = CARDS_HTML

        assert len(jobs_module.search_jobs(plan(max_results=1))) == 1
        assert browser.get.call_count == 1

    def test_every_search_in_the_plan_runs(self, browser):
        other = CARDS_HTML.replace("4493814435", "4500000001").replace(
            "4400000001", "4500000002"
        )
        type(browser).page_source = PropertyMock(side_effect=[CARDS_HTML, other])
        searches = [
            Search(keywords="python", location="Spain"),
            Search(keywords="ai", location="Worldwide"),
        ]

        jobs = jobs_module.search_jobs(plan(searches=searches, max_results=3))

        # The first search fills only its share, so the second one runs too
        assert {j.search for j in jobs} == {"python in Spain", "ai in Worldwide"}
        assert len(jobs) == 3
        assert browser.random_delay.call_count == 1

    def test_login_wall_keeps_what_was_found(self, browser):
        urls = iter(
            [
                "https://www.linkedin.com/jobs-guest/x",
                "https://www.linkedin.com/authwall",
            ]
        )
        browser.page_source = CARDS_HTML
        browser.get.side_effect = lambda url: setattr(
            browser, "current_url", next(urls)
        )

        assert len(jobs_module.search_jobs(plan())) == 2
        assert browser.get.call_count == 2

    def test_interrupt_keeps_what_was_found(self, browser):
        browser.page_source = CARDS_HTML
        browser.random_delay.side_effect = KeyboardInterrupt

        assert len(jobs_module.search_jobs(plan())) == 2
        browser.stop.assert_called_once()


class TestPlanning:
    def test_asks_until_claude_has_no_questions(self, monkeypatch):
        question = Question(question="Remote?", options=["Yes", "No"])
        replies = [plan(questions=[question]), plan(summary="done")]
        seen = []

        def ask(schema, system, messages, effort="medium"):
            seen.append([m["content"] for m in messages if m["role"] == "user"])
            messages.append({"role": "assistant", "content": "{}"})
            return replies.pop(0)

        monkeypatch.setattr(jobs_module.ai, "ask", ask)
        ask_user = MagicMock(return_value=["Yes"])

        result = jobs_module.plan_search("python jobs", ask_user)

        assert result.summary == "done"
        ask_user.assert_called_once_with([question])
        assert seen[1] == ["python jobs", "Remote?\nYes"]

    def test_questions_are_capped(self, monkeypatch):
        question = Question(question="More?", options=[])
        calls = []

        def ask(schema, system, messages, effort="medium"):
            calls.append(1)
            messages.append({"role": "assistant", "content": "{}"})
            return plan(questions=[question])

        monkeypatch.setattr(jobs_module.ai, "ask", ask)
        ask_user = MagicMock(return_value=["?"])

        result = jobs_module.plan_search("x", ask_user)

        assert result.questions == []
        assert ask_user.call_count == jobs_module.MAX_QUESTION_ROUNDS
        assert len(calls) == jobs_module.MAX_QUESTION_ROUNDS + 1


class TestFiles:
    def test_csv_round_trip_is_private_and_formula_safe(self):
        jobs = jobs_module.parse_job_cards(CARDS_HTML)

        path = jobs_module.write_jobs_csv(jobs, "jobs")

        assert private(path)
        rows = list(csv.DictReader(path.open(encoding="utf-8")))
        assert rows[1]["title"] == '\'=HYPERLINK("evil")'
        assert rows[0]["url"] == "https://www.linkedin.com/jobs/view/4493814435/"
        assert [j.job_id for j in jobs_module.load_jobs(path)] == [
            "4493814435",
            "4400000001",
        ]

    def test_text_file_of_urls(self):
        path = Path("jobs.txt")
        path.write_text(
            "https://www.linkedin.com/jobs/view/1/\n\n"
            "https://www.linkedin.com/jobs/view/python-2?x=1\n"
            "https://www.linkedin.com/jobs/view/1/\n"
            "https://evil.example/jobs/view/3/\n"
        )

        assert [j.job_id for j in jobs_module.load_jobs(path)] == ["1", "2"]


class TestEasyApplyDetection:
    @pytest.mark.parametrize(
        "button, expected",
        [
            (
                '<button data-tracking-control-name="public_jobs_apply-link-onsite">',
                "yes",
            ),
            (
                '<a data-tracking-control-name="public_jobs_apply-link-offsite_contextual-sign-in-modal_join-link">',
                "no",
            ),
            ("", ""),
        ],
    )
    def test_posting_says_where_you_apply(self, monkeypatch, button, expected):
        page = MagicMock(
            page_source=POSTING_HTML + button, current_url="https://www.linkedin.com/x"
        )
        monkeypatch.setattr(jobs_module, "browser", page)

        assert jobs_module.fetch_job(Job(job_id="1")).easy_apply == expected


class TestRanking:
    def test_sorts_by_fit_and_keeps_every_job(self, monkeypatch):
        def ask(schema, system, messages, effort="medium"):
            assert "senior python" in messages[0]["content"]
            assert "<profile>" in messages[0]["content"]
            return jobs_module.Ranking(
                jobs=[
                    jobs_module.Fit(job_id="1", fit=3, reason="Junior role"),
                    jobs_module.Fit(job_id="2", fit=42, reason="Exact match"),
                ]
            )

        monkeypatch.setattr(jobs_module.ai, "ask", ask)
        found = [Job(job_id="1"), Job(job_id="2"), Job(job_id="3")]

        ranked = jobs_module.rank_jobs("senior python", found, '{"name": "Ana"}')

        assert [(j.job_id, j.fit) for j in ranked] == [
            ("2", "10"),
            ("1", "3"),
            ("3", ""),
        ]
        assert ranked[0].fit_reason == "Exact match"

    def test_fit_survives_the_csv(self):
        path = jobs_module.write_jobs_csv(
            [Job(job_id="1", fit="7", fit_reason="Good")], "jobs"
        )

        job = jobs_module.load_jobs(path)[0]
        assert (job.fit, job.fit_reason) == ("7", "Good")
