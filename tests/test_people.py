"""Tests for lists of people: the file, finding them through Google, reading profiles."""

import importlib
import json
from unittest.mock import MagicMock, PropertyMock

import pytest

from tests.conftest import private

people = importlib.import_module("linkedin_spider.core.people")
SessionBlocked = people.SessionBlocked

ANA = "https://www.linkedin.com/in/ana"
BOB = "https://www.linkedin.com/in/bob"


def person(name="Ana García", degree="2nd", **extra):
    return people.Person(
        name=name,
        headline="Family doctor",
        role="Doctor",
        company="Clínica Sol",
        location="Barcelona",
        degree=degree,
        language="es",
        about="",
        experience=[],
        education=[],
        highlights=["Founded Clínica Sol in 2015"],
        **extra,
    )


def answers(monkeypatch, *replies):
    """Claude's answers, in order; returns what each call was sent."""
    queue = list(replies)
    sent = []

    def ask(schema, system, messages, effort="medium"):
        sent.append(messages[-1]["content"])
        messages.append({"role": "assistant", "content": "{}"})
        reply = queue.pop(0)
        if isinstance(reply, BaseException):
            raise reply
        return reply

    monkeypatch.setattr(people.ai, "ask", ask)
    monkeypatch.setattr(people.ai, "client", lambda: None)
    return sent


def google(monkeypatch, pages):
    """Each search yields these result pages."""

    def search(query, max_pages=None):
        yield from pages

    monkeypatch.setattr(people.google_scraper, "search", search)


class TestTheFile:
    def test_saved_list_is_private_and_reads_back(self):
        kept = people.PeopleList(audience="Doctors")
        kept.people[ANA] = people.Entry(url=ANA, profile=person())

        path = people.save_list("doctors", kept)

        assert path.name == "doctors.json"
        assert private(path)
        assert people.load_list("doctors") == kept
        assert list(path.parent.iterdir()) == [path]

    @pytest.mark.parametrize(
        "name, slug",
        [("Médicos BCN", "medicos-bcn"), ("../../etc/passwd", "etc-passwd")],
    )
    def test_names_stay_inside_the_folder(self, name, slug):
        assert people.list_path(name) == people.people_dir() / f"{slug}.json"

    def test_unusable_name_is_refused(self):
        with pytest.raises(ValueError):
            people.list_path("../")

    def test_contacted_or_declined_in_any_list_counts(self):
        a = people.PeopleList(audience="a")
        a.people[ANA] = people.Entry(url=ANA, status="contacted")
        b = people.PeopleList(audience="b")
        b.people[BOB] = people.Entry(url=BOB, status="declined")
        b.people["x"] = people.Entry(url="x", status="read")
        people.save_list("a", a)
        people.save_list("b", b)

        assert people.contacted_anywhere() == {ANA, BOB}


class TestSearch:
    def plan(self, *queries):
        return people.Queries(summary="Doctors", queries=list(queries))

    def screening(self, *fits):
        return people.Screening(
            people=[
                people.Score(number=i, fit=f, reason="r") for i, f in enumerate(fits)
            ]
        )

    def test_finds_screens_and_keeps_the_audience(self, monkeypatch):
        google(monkeypatch, [{ANA: "Ana - Médico", BOB: "Bob - Plumber"}])
        answers(monkeypatch, self.plan("q1"), self.screening(9, 1))

        new = people.search_people("doctors", "Doctors in Barcelona")

        kept = people.load_list("doctors")
        assert [e.url for e in new] == [ANA, BOB]
        assert kept.audience == "Doctors in Barcelona"
        assert kept.queries == ["q1"]
        assert kept.people[ANA].fit == 9 and kept.people[BOB].fit == 1
        assert kept.people[ANA].result == "Ana - Médico"

    def test_a_new_list_needs_an_audience(self, monkeypatch):
        with pytest.raises(ValueError, match="who the list is for"):
            people.search_people("doctors")

    def test_next_search_reuses_the_audience_and_avoids_old_queries(self, monkeypatch):
        people.save_list(
            "doctors", people.PeopleList(audience="Doctors", queries=["q1"])
        )
        google(monkeypatch, [{}])
        sent = answers(monkeypatch, self.plan("q2"))

        people.search_people("doctors")

        assert "Doctors" in sent[0] and "q1" in sent[0]
        assert people.load_list("doctors").queries == ["q1", "q2"]

    def test_people_already_listed_stay_as_they_are(self, monkeypatch):
        kept = people.PeopleList(audience="Doctors")
        kept.people[ANA] = people.Entry(url=ANA, status="contacted", fit=8)
        people.save_list("doctors", kept)
        google(monkeypatch, [{ANA: "Ana"}, {BOB: "Bob"}])
        answers(monkeypatch, self.plan("q"), self.screening(7))

        new = people.search_people("doctors")

        kept = people.load_list("doctors")
        assert [e.url for e in new] == [BOB]
        assert kept.people[ANA].status == "contacted"
        assert kept.people[ANA].fit == 8

    def test_declining_the_plan_searches_nothing(self, monkeypatch):
        search = MagicMock()
        monkeypatch.setattr(people.google_scraper, "search", search)
        answers(monkeypatch, self.plan("q"))

        assert people.search_people("doctors", "Doctors", lambda plan: False) == []
        search.assert_not_called()

    def test_interrupted_search_keeps_what_it_found(self, monkeypatch):
        def search(query, max_pages=None):
            yield {ANA: "Ana"}
            raise KeyboardInterrupt

        monkeypatch.setattr(people.google_scraper, "search", search)
        answers(monkeypatch, self.plan("q"))

        with pytest.raises(KeyboardInterrupt):
            people.search_people("doctors", "Doctors")

        # Unscreened, so the next search screens it
        assert people.load_list("doctors").people[ANA].fit is None

    def test_urls_from_a_file_join_without_duplicates(self):
        people.add_urls("doctors", [ANA, "https://es.linkedin.com/in/ana/"], "Doctors")
        new = people.add_urls("doctors", [ANA, BOB, "https://evil.example/in/x"])

        assert [e.url for e in new] == [BOB]
        assert set(people.load_list("doctors").people) == {ANA, BOB}


class TestScrape:
    @pytest.fixture
    def browser(self, monkeypatch):
        browser = MagicMock()
        browser.login_linkedin.return_value = True
        browser.current_url = ANA
        browser.driver.execute_script.return_value = "Ana García · 2nd\nFamily doctor"
        monkeypatch.setattr(people, "browser", browser)
        monkeypatch.setattr(people.ai, "client", lambda: None)
        return browser

    @staticmethod
    def pages(browser, *urls):
        """Where the browser is each time it's asked: three times per profile."""
        type(browser).current_url = PropertyMock(side_effect=urls)

    def listed(self, **fits):
        kept = people.PeopleList(audience="Doctors")
        for slug, fit in fits.items():
            url = f"https://www.linkedin.com/in/{slug}"
            kept.people[url] = people.Entry(url=url, fit=fit)
        people.save_list("doctors", kept)

    def reading(self, name="Ana García", fit=8):
        return people.Reading(person=person(name), fit=fit, fit_reason="A doctor")

    def test_reads_best_fits_first_and_skips_poor_ones(self, browser, monkeypatch):
        self.listed(low=2, mid=6, high=9, added=None)
        answers(monkeypatch, *(self.reading() for _ in range(3)))

        counts = people.scrape_people("doctors", min_fit=5)

        opened = [call.args[0].rsplit("/", 1)[1] for call in browser.get.call_args_list]
        assert opened == ["added", "high", "mid"]
        assert counts == {"read": 3, "failed": 0}
        kept = people.load_list("doctors").people
        assert kept["https://www.linkedin.com/in/high"].status == "read"
        assert kept["https://www.linkedin.com/in/high"].profile.name == "Ana García"
        assert kept["https://www.linkedin.com/in/low"].status == "found"

    def test_stops_at_the_maximum(self, browser, monkeypatch):
        self.listed(a=9, b=8)
        answers(monkeypatch, self.reading())

        assert people.scrape_people("doctors", max_profiles=1) == {
            "read": 1,
            "failed": 0,
        }

    def test_login_wall_stops_and_keeps_what_was_read(self, browser, monkeypatch):
        self.listed(a=9, b=8)
        answers(monkeypatch, self.reading())
        self.pages(browser, ANA, ANA, ANA, "https://www.linkedin.com/authwall")

        with pytest.raises(SessionBlocked):
            people.scrape_people("doctors")

        kept = people.load_list("doctors").people
        assert kept["https://www.linkedin.com/in/a"].status == "read"
        assert kept["https://www.linkedin.com/in/b"].status == "found"

    def test_removed_profile_fails_for_good_other_errors_retry(
        self, browser, monkeypatch
    ):
        self.listed(gone=9, flaky=8)
        answers(monkeypatch, RuntimeError("timeout"))
        self.pages(browser, *["https://www.linkedin.com/404/"] * 3, ANA, ANA, ANA)

        assert people.scrape_people("doctors") == {"read": 0, "failed": 2}

        kept = people.load_list("doctors").people
        assert kept["https://www.linkedin.com/in/gone"].status == "failed"
        flaky = kept["https://www.linkedin.com/in/flaky"]
        assert flaky.status == "found" and flaky.error == "timeout"

    def test_repeated_failures_stop_the_run(self, browser, monkeypatch):
        self.listed(**{f"p{i}": 9 for i in range(8)})
        browser.driver.execute_script.return_value = ""

        counts = people.scrape_people("doctors")

        assert counts["failed"] == people.MAX_CONSECUTIVE_FAILURES

    def test_interrupt_keeps_what_was_read(self, browser, monkeypatch):
        self.listed(a=9, b=8)
        answers(monkeypatch, self.reading(), KeyboardInterrupt())

        with pytest.raises(KeyboardInterrupt):
            people.scrape_people("doctors")

        data = json.loads(people.list_path("doctors").read_text(encoding="utf-8"))
        statuses = {url: e["status"] for url, e in data["people"].items()}
        assert sorted(statuses.values()) == ["found", "read"]

    def test_no_list_says_to_search_first(self):
        with pytest.raises(ValueError, match="run search first"):
            people.scrape_people("nobody")

    def test_page_text_is_data_with_the_audience(self, browser, monkeypatch):
        self.listed(a=9)
        sent = answers(monkeypatch, self.reading())

        people.scrape_people("doctors")

        assert "<looking_for>\nDoctors\n</looking_for>" in sent[0]
        assert "Family doctor" in sent[0]


class TestCampaign:
    def brief(self, *questions):
        return people.Brief(
            questions=list(questions),
            summary="Seed investors for a clinic app",
            audience="Seed VCs and angels in Spain who back health software",
            goal="A 15-minute call about our seed round",
        )

    def test_asks_what_the_profile_and_notes_dont_say(self, monkeypatch):
        from tests.test_cv import make_me

        question = people.Question(question="How much?", options=["€500k", "€1M"])
        sent = answers(monkeypatch, self.brief(question), self.brief())
        ask_user = MagicMock(return_value=["€1M"])

        brief = people.plan_campaign("investors", "seed round", make_me(), ask_user)

        assert brief.goal == "A 15-minute call about our seed round"
        assert brief.questions == []
        ask_user.assert_called_once_with([question])
        assert "seed round" in sent[0]
        assert sent[1] == "How much?\n€1M"
