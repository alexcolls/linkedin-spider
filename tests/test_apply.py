"""Tests for guided Easy Apply: confirmation, limits, answers and the log."""

import csv
import importlib
from dataclasses import replace
from pathlib import Path
from unittest.mock import MagicMock
from urllib.parse import quote

import pytest
import yaml
from selenium.common.exceptions import InvalidSessionIdException
from selenium.webdriver.common.by import By
from urllib3.exceptions import ReadTimeoutError

from tests.test_cv import make_me

apply_module = importlib.import_module("linkedin_spider.core.apply")
jobs_module = importlib.import_module("linkedin_spider.core.jobs")
parser_module = importlib.import_module("linkedin_spider.core.profile_parser")

Field = apply_module.Field
FormAnswer = apply_module.FormAnswer
FormAnswers = apply_module.FormAnswers
Job = jobs_module.Job
CV = Path("cv.pdf")


def jobs(count):
    return [
        Job(job_id=str(i), title="Engineer", company=f"Co{i}") for i in range(count)
    ]


class FakePage:
    """An Easy Apply form whose last step has the Submit button."""

    def __init__(self, *steps, kind="easy", errors=0, apply_url="", takes_letter=False):
        self.steps = steps or ([],)
        self.kind = kind
        self.errors = errors
        self.apply_url = apply_url
        self.takes_letter = takes_letter
        self.opened = []
        self.submitted = []
        self.discarded = []
        self.filled = {}

    def open(self, job):
        self.job, self.step, self.errors_left = job, 0, self.errors
        self.opened.append(job.job_id)
        return self.kind

    def upload(self, documents):
        # Like the real pages: a letter is only asked for where the form has a slot
        self.cv = documents.cv
        self.cover_letter = documents.letter() if self.takes_letter else None

    def external_url(self):
        return self.apply_url

    def fields(self):
        return [
            replace(
                f,
                value=self.filled.get(f.label, f.value),
                error=f.error if self.errors_left < self.errors else "",
            )
            for f in self.steps[self.step]
        ]

    def fill(self, field, value):
        self.filled[field.label] = value

    def at_submit(self):
        return self.step == len(self.steps) - 1

    def next(self):
        if self.errors_left:
            self.errors_left -= 1
        else:
            self.step += 1

    def submit(self):
        self.submitted.append(self.job.job_id)

    def discard(self):
        self.discarded.append(self.job.job_id)


@pytest.fixture(autouse=True)
def browser(monkeypatch):
    fake = MagicMock()
    fake.login_linkedin.return_value = True
    monkeypatch.setattr(apply_module, "browser", fake)
    monkeypatch.setattr(apply_module, "find_cv", lambda job_id: CV)
    return fake


@pytest.fixture
def claude(monkeypatch):
    """Claude's answers by question. Anything missing comes back as null."""
    known = {}
    calls = []

    def ask(schema, system, messages, effort="medium"):
        asked = [
            line[2:].split(" (options")[0].split(" (rejected")[0]
            for line in messages[0]["content"].splitlines()
            if line.startswith("- ")
        ]
        if schema is apply_module.JobSpecific:
            # Questions naming "this job" are about the job
            return schema(questions=[q for q in asked if "this job" in q])
        calls.append(asked)
        return FormAnswers(
            answers=[
                FormAnswer(question=q, answer=known.get(q.removesuffix(" (optional)")))
                for q in asked
            ],
            blockers=[],
        )

    monkeypatch.setattr(apply_module.ai, "ask", ask)
    return known, calls


def run(page, job_list, confirm=lambda *_: True, ask_user=None, **options):
    options.setdefault("cover_letters", False)
    return apply_module.apply_to_jobs(
        job_list,
        make_me(),
        confirm,
        ask_user or MagicMock(return_value=[]),
        page=page,
        **options,
    )


def logged(*columns):
    columns = columns or ("job_id", "status")
    with open("data/applications.csv", encoding="utf-8", newline="") as f:
        return [tuple(row[c] for c in columns) for row in csv.DictReader(f)]


class TestConfirming:
    def test_confirm_is_required(self):
        with pytest.raises(TypeError):
            apply_module.apply_to_jobs(jobs(1), make_me())

    def test_submits_after_confirmation(self, claude):
        known, _ = claude
        known["Years of Python?"] = "5"
        page = FakePage([Field(label="Years of Python?", kind="text", required=True)])
        confirm = MagicMock(return_value=True)

        counts = run(page, jobs(1), confirm)

        assert counts["applied"] == 1
        assert page.submitted == ["0"] and page.cv == CV
        confirm.assert_called_once_with(jobs(1)[0], {"Years of Python?": "5"}, [CV])
        assert logged() == [("0", "applied")]

    def test_declining_discards_the_form(self, claude):
        page = FakePage()

        counts = run(page, jobs(1), confirm=lambda *_: False)

        assert counts["declined"] == 1
        assert page.submitted == [] and page.discarded == ["0"]
        assert logged() == [("0", "declined")]

    def test_stops_at_the_limit(self, claude):
        limit = apply_module.MAX_APPLICATIONS_PER_RUN
        page = FakePage()

        counts = run(page, jobs(limit + 3))

        assert counts["applied"] == limit
        assert len(page.opened) == limit

    def test_declining_doesnt_use_up_the_limit(self, claude):
        limit = apply_module.MAX_APPLICATIONS_PER_RUN
        decisions = iter([False, False] + [True] * limit)

        counts = run(FakePage(), jobs(limit + 5), confirm=lambda *_: next(decisions))

        assert counts["applied"] == limit
        assert counts["declined"] == 2

    def test_the_same_role_in_another_city_is_applied_to_once(self, claude):
        def posting(job_id, location):
            return Job(
                job_id=job_id,
                title="Lead AI Engineer",
                company="Raft",
                location=location,
            )

        run(FakePage(), [posting("1", "Tampa"), posting("2", "Tacoma")])
        page = FakePage()

        counts = run(page, [posting("3", "Austin"), *jobs(1)])

        assert counts["already_applied"] == 1
        assert page.opened == ["0"]
        assert logged() == [("1", "applied"), ("0", "applied")]

    def test_already_applied_jobs_are_skipped(self, claude):
        run(FakePage(), jobs(1))
        page = FakePage()

        counts = run(page, jobs(2))

        assert counts["already_applied"] == 1
        assert page.opened == ["1"]


class TestEligibility:
    def posting(self, monkeypatch, blockers, language="Spanish"):
        built = []
        monkeypatch.setattr(apply_module, "find_cv", lambda job_id: None)
        monkeypatch.setattr(
            apply_module, "build_cv", lambda me, job, *a, **k: built.append(job) or CV
        )
        seen = []

        def ask(schema, system, messages, effort="medium"):
            assert schema is apply_module.Blockers
            seen.append((system, messages[0]["content"]))
            return schema(language=language, blockers=blockers)

        monkeypatch.setattr(apply_module.ai, "ask", ask)
        job = Job(
            job_id="1",
            title="AI Engineer",
            company="Raft",
            location="Tampa, FL",
            description="U.S. citizenship required.",
        )
        return job, built, seen

    def test_a_job_whose_requirements_cant_be_met_gets_no_cv(self, monkeypatch):
        job, built, seen = self.posting(monkeypatch, ["Requires U.S. citizenship"])
        page = FakePage()

        counts = run(page, [job])

        assert counts["skipped"] == 1
        assert built == [] and page.opened == []
        system, content = seen[0]
        assert "Barcelona" in system and "U.S. citizenship required." in content

    def test_a_posting_in_a_language_you_dont_speak_gets_no_cv(self, monkeypatch):
        job, built, _ = self.posting(monkeypatch, [], language="Korean")

        counts = run(FakePage(), [job])

        assert counts["skipped"] == 1 and built == []

    def test_a_job_without_blockers_is_applied_to(self, monkeypatch):
        job, built, _ = self.posting(monkeypatch, [])

        counts = run(FakePage(), [job])

        assert counts["applied"] == 1 and built == [job]


class TestAnswers:
    def test_unknown_required_answer_is_asked_once_and_saved(self, claude):
        _, calls = claude
        field = Field(label="Expected salary?", kind="text", required=True)
        ask_user = MagicMock(return_value=["50000"])

        run(FakePage([field]), jobs(2), ask_user=ask_user)

        ask_user.assert_called_once()
        assert yaml.safe_load(Path("data/answers.yaml").read_text()) == {
            "Expected salary?": "50000"
        }
        # The second job used the saved answer without asking Claude
        assert calls == [["Expected salary?"]]

    def test_a_declined_required_answer_skips_the_job(self, claude):
        field = Field(label="Years with Azure?", kind="text", required=True)
        ask_user = MagicMock(return_value=[""])
        page = FakePage([field], [])

        counts = run(page, jobs(1), ask_user=ask_user)

        ask_user.assert_called_once()
        assert counts["skipped"] == 1
        assert page.discarded == ["0"] and page.submitted == []

    def test_a_job_waits_until_its_question_is_answered(self, claude):
        field = Field(label="Years with Azure?", kind="text", required=True)
        ask_user = MagicMock(return_value=[""])

        run(FakePage([field], []), jobs(1), ask_user=ask_user)
        counts = run(FakePage([field], []), jobs(1), ask_user=ask_user)

        # Not opened or asked again while nothing could answer it
        assert counts["skipped"] == 1 and ask_user.call_count == 1

        Path("data/answers.yaml").write_text("Years with Azure?: '3'\n")
        counts = run(FakePage([field], []), jobs(1), ask_user=ask_user)

        assert counts["applied"] == 1

    def test_a_job_waiting_on_you_is_retried_after_you_edit_your_notes(self, claude):
        field = Field(label="Years with Azure?", kind="text", required=True)
        ask_user = MagicMock(return_value=[""])
        run(FakePage([field], []), jobs(1), ask_user=ask_user)
        saved = apply_module.load_saved_job("0")
        saved["unanswered"]["time"] = "2020-01-01T00:00:00"
        apply_module.save_job(jobs(1)[0], **saved)

        Path("data/notes.md").write_text("Azure: 3 years")
        run(FakePage([field], []), jobs(1), ask_user=ask_user)

        assert ask_user.call_count == 2

    def test_claude_knows_where_the_job_is(self, monkeypatch):
        sent = []

        def ask(schema, system, messages, **kwargs):
            if schema is apply_module.JobSpecific:
                return schema(questions=[])
            sent.append(messages[0]["content"])
            return FormAnswers(answers=[], blockers=[])

        monkeypatch.setattr(apply_module.ai, "ask", ask)
        job = Job(job_id="0", title="Engineer", company="Co", location="Barcelona")
        field = Field(label="Are you based there?", kind="text", required=True)

        counts = run(FakePage([field]), [job], ask_user=MagicMock(return_value=["Yes"]))

        assert "(Barcelona)" in sent[0]
        assert counts["applied"] == 1

    def test_written_answers_follow_the_corrections_to_earlier_cvs(self, monkeypatch):
        from linkedin_spider.core.cv import remember_feedback

        remember_feedback(
            "CV", "It was designed to handle millions, not processing them"
        )
        systems = []

        def ask(schema, system, messages, **kwargs):
            if schema is apply_module.JobSpecific:
                return schema(questions=[])
            systems.append(system)
            return FormAnswers(answers=[], blockers=[])

        monkeypatch.setattr(apply_module.ai, "ask", ask)
        field = Field(label="Describe a project", kind="textarea", required=True)

        run(FakePage([field]), jobs(1), ask_user=MagicMock(return_value=["Text"]))

        assert "designed to handle millions" in systems[0]

    def test_a_question_showing_office_days_skips_the_job(self, monkeypatch):
        office = "This role is hybrid. Fine with the office 2 days a week?"

        def ask(schema, system, messages, **kwargs):
            return FormAnswers(
                answers=[FormAnswer(question=office, answer="No")],
                blockers=["Hybrid, 2 office days a week"],
            )

        monkeypatch.setattr(apply_module.ai, "ask", ask)
        field = Field(label=office, kind="radio", options=["Yes", "No"], required=True)
        page = FakePage([field])
        confirm = MagicMock()

        counts = run(page, jobs(1), confirm)

        assert counts["skipped"] == 1
        confirm.assert_not_called()
        assert page.discarded == ["0"] and page.submitted == []

    def test_answers_about_one_job_are_not_saved(self, claude):
        fields = [
            Field(label="Can you work where this job is?", kind="text", required=True),
            Field(label="Years of Rust?", kind="text", required=True),
        ]

        run(FakePage(fields), jobs(1), ask_user=MagicMock(side_effect=[["Yes"], ["3"]]))

        assert yaml.safe_load(Path("data/answers.yaml").read_text()) == {
            "Years of Rust?": "3"
        }

    def test_a_date_is_asked_in_its_format_and_not_saved(self, claude):
        _, calls = claude
        field = Field(
            label="Start date?", kind="date", required=True, format="MM/DD/YYYY"
        )
        ask_user = MagicMock(return_value=["12/31/2026"])
        page = FakePage([field])

        run(page, jobs(1), ask_user=ask_user)

        assert calls == [["Start date? (a date: MM/DD/YYYY)"]]
        assert ask_user.call_args.args[0][0].question == "Start date? (MM/DD/YYYY)"
        assert page.filled["Start date?"] == "12/31/2026"
        # Next week it's a date in the past
        saved = Path("data/answers.yaml")
        assert not saved.exists() or "Start date?" not in saved.read_text()

    def test_one_answer_left_empty_skips_the_rest(self, claude):
        fields = [
            Field(label="Years of Go?", kind="text", required=True),
            Field(label="Years of Rust?", kind="text", required=True),
        ]
        ask_user = MagicMock(return_value=[""])

        counts = run(FakePage(fields), jobs(1), ask_user=ask_user)

        assert counts["skipped"] == 1
        assert ask_user.call_count == 1

    def test_unknown_optional_answer_is_left_empty(self, claude):
        page = FakePage([Field(label="Cover letter?", kind="textarea")])
        ask_user = MagicMock()

        run(page, jobs(1), ask_user=ask_user)

        ask_user.assert_not_called()
        assert page.filled == {}

    def test_claude_knows_which_questions_are_optional(self, claude):
        known, calls = claude
        known["Street?"] = "Main St 1"
        page = FakePage(
            [
                Field(label="City?", kind="text", required=True),
                Field(label="Street?", kind="text"),
            ]
        )

        run(page, jobs(1), ask_user=MagicMock(return_value=["Springfield"]))

        assert calls == [["City?", "Street? (optional)"]]

    def test_claude_must_pick_a_real_option(self, claude):
        known, _ = claude
        known["Authorized to work?"] = "Maybe"
        field = Field(
            label="Authorized to work?",
            kind="radio",
            options=["Yes", "No"],
            required=True,
        )
        ask_user = MagicMock(return_value=["1"])

        run(FakePage([field]), jobs(1), ask_user=ask_user)

        ask_user.assert_called_once()

    def test_a_choice_linkedin_remembered_follows_the_notes(self, claude):
        known, _ = claude
        known["Hybrid?"] = "Yes"
        page = FakePage(
            [
                Field(label="Hybrid?", kind="radio", options=["Yes", "No"], value="No"),
                Field(
                    label="Remote?", kind="radio", options=["Yes", "No"], value="Yes"
                ),
            ]
        )
        confirm = MagicMock(return_value=True)

        run(page, jobs(1), confirm)

        # Claude settles "Hybrid?" from the notes; "Remote?" it can't, so it stays
        assert page.filled == {"Hybrid?": "Yes"}
        assert confirm.call_args.args[1] == {"Hybrid?": "Yes", "Remote?": "Yes"}

    def test_a_number_linkedin_remembered_follows_the_notes(self, claude):
        known, _ = claude
        known["Years of AI?"] = "8"
        page = FakePage(
            [
                Field(label="Years of AI?", kind="text", value="10"),
                Field(label="Years of LLMs?", kind="text", value="3"),
            ]
        )
        confirm = MagicMock(return_value=True)

        run(page, jobs(1), confirm)

        assert page.filled == {"Years of AI?": "8"}
        assert confirm.call_args.args[1] == {"Years of AI?": "8", "Years of LLMs?": "3"}

    def test_prefilled_fields_are_kept(self, claude):
        page = FakePage([Field(label="Email", kind="select", value="ana@example.com")])
        confirm = MagicMock(return_value=True)

        run(page, jobs(1), confirm)

        assert page.filled == {}
        assert confirm.call_args.args[1] == {"Email": "ana@example.com"}

    @pytest.mark.parametrize("copied", ["Start?", "Start? (a date: MM/DD/YYYY)"])
    def test_a_question_copied_with_its_hint_is_the_same_one(self, monkeypatch, copied):
        monkeypatch.setattr(
            apply_module.ai,
            "ask",
            lambda *a, **k: FormAnswers(
                answers=[FormAnswer(question=copied, answer="01/01/2027")], blockers=[]
            ),
        )
        ask_user = MagicMock()
        answerer = apply_module.Answerer(make_me(), Job(job_id="1"), ask_user)
        start = Field(label="Start?", kind="date", required=True, format="MM/DD/YYYY")

        assert answerer.answer([start]) == {"Start?": "01/01/2027"}
        ask_user.assert_not_called()

    def test_claude_sees_the_posting_for_its_pay(self, monkeypatch):
        seen = []

        def ask(schema, system, messages, effort="medium"):
            seen.append(messages[0]["content"])
            return FormAnswers(
                answers=[FormAnswer(question="Salary?", answer="90000")], blockers=[]
            )

        monkeypatch.setattr(apply_module.ai, "ask", ask)
        job = Job(job_id="1", title="Engineer", description="Pay: CHF 90k to 110k")
        answerer = apply_module.Answerer(make_me(), job, MagicMock())

        answers = answerer.answer([Field(label="Salary?", kind="text", required=True)])

        assert answers == {"Salary?": "90000"}
        assert "<posting>\nPay: CHF 90k to 110k\n</posting>" in seen[0]


class TestRejectedAnswers:
    FIELD = Field(
        label="Phone", kind="text", required=True, error="Enter a valid phone"
    )

    def test_rejected_answer_goes_to_the_user(self, claude):
        known, _ = claude
        known["Phone"] = "bad"
        ask_user = MagicMock(return_value=["+34 600 000 000"])
        page = FakePage([self.FIELD], [], errors=1)

        counts = run(page, jobs(1), ask_user=ask_user)

        assert counts["applied"] == 1
        assert "Enter a valid phone" in ask_user.call_args.args[0][0].question
        assert page.filled["Phone"] == "+34 600 000 000"

    def test_claude_writes_a_rejected_answer_another_way(self, claude, monkeypatch):
        field = Field(
            label="Notice period?", kind="text", required=True, error="Invalid input"
        )
        asked = []

        def ask(schema, system, messages, effort="medium"):
            asked.append(messages[0]["content"].splitlines()[-1])
            answer = "14" if "rejected" in asked[-1] else "2 weeks"
            return FormAnswers(
                answers=[FormAnswer(question="Notice period?", answer=answer)],
                blockers=[],
            )

        monkeypatch.setattr(apply_module.ai, "ask", ask)
        ask_user = MagicMock()
        page = FakePage([field], [], errors=1)

        counts = run(page, jobs(1), ask_user=ask_user)

        assert counts["applied"] == 1
        assert page.filled["Notice period?"] == "14"
        assert asked[1] == "- Notice period? (rejected: '2 weeks', Invalid input)"
        ask_user.assert_not_called()
        # Only good for this form: the next one may take words
        assert not Path("data/answers.yaml").exists()

    def test_errors_a_step_shows_before_it_is_filled_go_to_claude(self, claude):
        known, _ = claude
        known["LinkedIn profile"] = "https://www.linkedin.com/in/ana"
        field = Field(
            label="LinkedIn profile",
            kind="text",
            required=True,
            error="This field is required",
        )
        ask_user = MagicMock()

        class ErrorsFromTheStart(FakePage):
            def fields(self):
                # The page marks the empty field before anything is typed
                return [
                    replace(f, error="" if f.value else field.error)
                    for f in super().fields()
                ]

        page = ErrorsFromTheStart([field], [])

        counts = run(page, jobs(1), ask_user=ask_user)

        assert counts["applied"] == 1
        ask_user.assert_not_called()
        assert page.filled["LinkedIn profile"] == "https://www.linkedin.com/in/ana"

    def test_answers_rejected_again_and_again_give_up(self, claude):
        page = FakePage([self.FIELD], [], errors=10)

        counts = run(page, jobs(1), ask_user=MagicMock(return_value=["x"]))

        assert counts["skipped"] == 1
        assert page.discarded == ["0"] and page.submitted == []


class TestStopping:
    def test_external_jobs_are_logged(self, claude):
        counts = run(FakePage(kind="external"), jobs(1))

        assert counts["external"] == 1
        assert logged() == [("0", "external")]

    def test_a_closed_browser_stops_the_run(self, claude, browser):
        class Closed(FakePage):
            def open(self, job):
                super().open(job)
                raise InvalidSessionIdException("browser has closed")

        page = Closed()

        counts = run(page, jobs(3))

        # Opened again once, then given up
        assert page.opened == ["0", "0"]
        assert counts["skipped"] == 0
        assert browser.stop.call_count == 2

    def test_a_browser_closed_once_is_opened_again(self, claude, browser):
        class ClosedOnce(FakePage):
            closed = False

            def open(self, job):
                if not self.closed:
                    self.closed = True
                    raise InvalidSessionIdException("browser has closed")
                return super().open(job)

        page = ClosedOnce()

        counts = run(page, jobs(2))

        assert counts["applied"] == 2
        assert browser.start.call_count == 2

    def test_a_browser_that_stops_answering_is_opened_again(
        self, monkeypatch, claude, browser
    ):
        hung = [ReadTimeoutError(None, "/session/x/url", "read timed out")]

        def fetch(job):
            if hung:
                raise hung.pop()

        monkeypatch.setattr(apply_module, "fetch_job", fetch)
        monkeypatch.setattr(apply_module, "build_cover_letter", MagicMock())

        counts = run(FakePage(takes_letter=True), jobs(2), cover_letters=True)

        assert counts["applied"] == 2
        assert browser.start.call_count == 2

    @pytest.mark.parametrize("went_out", [True, False])
    def test_a_failed_submit_is_checked_on_the_job_page(self, claude, went_out):
        class SubmittedByHand(FakePage):
            def submit(self):
                # Pressing Submit in the browser window leaves no button to click
                self.kind = "applied" if went_out else "easy"
                raise RuntimeError("No submit button on this step")

        page = SubmittedByHand()

        run(page, jobs(1))

        assert page.opened == ["0", "0"]
        assert logged() == [("0", "applied" if went_out else "skipped")]

    def test_after_the_daily_limit_no_cvs_are_written_until_tomorrow(
        self, monkeypatch, claude
    ):
        class Limited(FakePage):
            def open(self, job):
                raise apply_module.EasyApplyLimit("daily limit")

        built = []
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        monkeypatch.setattr(apply_module, "find_cv", lambda job_id: None)
        monkeypatch.setattr(
            apply_module, "build_cv", lambda me, job, *a, **k: built.append(job) or CV
        )

        run(Limited(), jobs(3))
        assert built  # The first batch's CVs were written before the limit showed
        built.clear()
        counts = run(FakePage(), jobs(3))

        assert counts["applied"] == 0 and built == []

        Path("data/easy-apply-limit.txt").write_text("2020-01-01")
        assert run(FakePage(), jobs(1))["applied"] == 1

    def test_login_wall_stops_the_run(self, claude):
        page = FakePage()
        real_open = page.open

        def open_then_block(job):
            if page.opened:
                raise parser_module.SessionBlocked("authwall")
            return real_open(job)

        page.open = open_then_block

        counts = run(page, jobs(3))

        assert counts["applied"] == 1
        assert logged() == [("0", "applied")]

    def test_failed_login_applies_to_nothing(self, browser, claude):
        browser.login_linkedin.return_value = False
        page = FakePage()

        assert run(page, jobs(1))["applied"] == 0
        assert page.opened == []

    def test_interrupt_closes_the_dead_browser(self, browser, claude):
        page = FakePage()
        page.open = MagicMock(side_effect=KeyboardInterrupt)

        run(page, jobs(2))

        browser.stop.assert_called_once()

    def test_chrome_dying_on_submit_still_counts_the_application(self, claude):
        page = FakePage()
        sent = page.submit

        def crash():
            sent()
            page.kind = "applied"  # What the job page shows from now on
            raise apply_module.BROWSER_GONE[0]("gone")

        page.submit = crash

        counts = run(page, jobs(1))

        assert counts["applied"] == 1
        assert logged() == [("0", "applied")]

    def test_missing_cv_is_built_first(self, monkeypatch, claude):
        monkeypatch.setattr(apply_module, "find_cv", lambda job_id: None)
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        build = MagicMock(return_value=CV)
        monkeypatch.setattr(apply_module, "build_cv", build)

        assert run(FakePage(), jobs(1))["applied"] == 1
        build.assert_called_once()


GREENHOUSE = "https://job-boards.greenhouse.io/acme/jobs/123"


class TestCompanySites:
    def test_supported_hosts_only(self):
        supported = apply_module.supported_ats
        assert supported(GREENHOUSE)
        assert supported("https://jobs.lever.co/acme/abc")
        assert not supported("http://jobs.lever.co/acme/abc")
        assert not supported("https://jobs.lever.co.evil.example/acme")
        assert not supported("https://acme.wd3.myworkdayjobs.com/x")
        assert not supported("")

    def test_lever_form_is_on_the_apply_page(self):
        url = apply_module.application_url
        assert (
            url("https://jobs.lever.co/acme/abc")
            == "https://jobs.lever.co/acme/abc/apply"
        )
        assert (
            url("https://jobs.lever.co/acme/abc/apply")
            == "https://jobs.lever.co/acme/abc/apply"
        )
        assert url(GREENHOUSE) == GREENHOUSE

    def test_external_jobs_are_logged_with_their_link(self, claude):
        counts = run(FakePage(kind="external", apply_url=GREENHOUSE), jobs(1))

        assert counts["external"] == 1
        assert logged("status", "apply_url") == [("external", GREENHOUSE)]

    def test_applies_on_a_supported_site_when_asked(self, claude):
        known, _ = claude
        known["First Name"] = "Ana"
        site = FakePage([Field(label="First Name", kind="text", required=True)])

        counts = run(
            FakePage(kind="external", apply_url=GREENHOUSE),
            jobs(1),
            external=True,
            external_page=site,
        )

        assert counts["applied"] == 1
        assert site.submitted == ["0"] and site.filled == {"First Name": "Ana"}
        assert logged("status", "apply_url") == [("applied", GREENHOUSE)]

    def test_unsupported_sites_are_left_to_you(self, claude):
        site = FakePage()

        counts = run(
            FakePage(kind="external", apply_url="https://acme.myworkdayjobs.com/x"),
            jobs(1),
            external=True,
            external_page=site,
        )

        assert counts["external"] == 1
        assert site.opened == []


class TestCoverLetters:
    @pytest.fixture
    def letter(self, monkeypatch):
        path = Path("data/cover-letters/0-co0.pdf")
        path.parent.mkdir(parents=True)
        path.write_bytes(b"pdf")
        path.with_suffix(".txt").write_text("Dear team, ...")
        monkeypatch.setattr(apply_module, "find_cover_letter", lambda job_id: path)
        return path

    def test_cover_letter_fields_are_told_from_questions_saying_cover(self):
        for text in [
            "Cover letter",
            "upload-cover-letter",
            "coverLetter",
            "Covering letter",
            "Carta de presentación",
        ]:
            assert apply_module.is_cover_letter(text), text
        for text in [
            "Describe one improvement. Include evidence, such as recovery time.",
            "What test coverage do you aim for?",
        ]:
            assert not apply_module.is_cover_letter(text), text

    def test_existing_letter_is_attached_and_used_for_text_boxes(self, claude, letter):
        page = FakePage(
            [Field(label="Cover letter", kind="textarea")], takes_letter=True
        )
        confirm = MagicMock(return_value=True)

        run(page, jobs(1), confirm)

        assert page.cover_letter == letter
        assert page.filled == {"Cover letter": "Dear team, ..."}
        assert confirm.call_args.args[2] == [CV, letter]

    def test_a_letter_kept_from_another_job_is_replaced(self, claude, letter):
        old = "Hola, creo que mi perfil encaja bien con la oferta."
        page = FakePage([Field(label="Cover letter", kind="textarea", value=old)])

        run(page, jobs(1))

        assert page.filled == {"Cover letter": "Dear team, ..."}

    def test_a_letter_kept_from_another_job_is_cleared_when_this_one_has_none(
        self, monkeypatch, claude
    ):
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        build = MagicMock()
        monkeypatch.setattr(apply_module, "build_cover_letter", build)
        old = "Dear Runware team, I would like to lead your serverless platform."
        page = FakePage([Field(label="Cover letter", kind="textarea", value=old)])
        confirm = MagicMock(return_value=True)

        run(page, jobs(1), confirm, cover_letters=True, cv=Path("My CV.pdf"))

        build.assert_not_called()
        assert page.filled == {"Cover letter": ""}
        assert confirm.call_args.args[1] == {"Cover letter": ""}

    def test_missing_letter_is_written_when_asked(self, monkeypatch, claude):
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        build = MagicMock(return_value=Path("letter.pdf"))
        monkeypatch.setattr(apply_module, "build_cover_letter", build)
        page = FakePage(takes_letter=True)

        run(page, jobs(1), cover_letters=True)

        build.assert_called_once()
        assert page.cover_letter == Path("letter.pdf")

    def test_no_letter_when_the_form_has_no_place_for_one(self, monkeypatch, claude):
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        build = MagicMock()
        monkeypatch.setattr(apply_module, "build_cover_letter", build)

        run(FakePage(), jobs(1), cover_letters=True)

        build.assert_not_called()

    def test_letter_turned_down_means_applying_without_one(self, monkeypatch, claude):
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        monkeypatch.setattr(
            apply_module,
            "build_cover_letter",
            MagicMock(side_effect=apply_module.CVError("You turned down the letter")),
        )
        page = FakePage(takes_letter=True)
        confirm = MagicMock(return_value=True)

        counts = run(page, jobs(1), confirm, cover_letters=True)

        assert counts["applied"] == 1
        assert confirm.call_args.args[2] == [CV]

    def test_posting_is_read_before_the_form_opens(self, monkeypatch, claude):
        order = []
        monkeypatch.setattr(
            apply_module, "fetch_job", lambda job: order.append("fetch")
        )
        monkeypatch.setattr(apply_module, "build_cover_letter", MagicMock())
        page = FakePage(takes_letter=True)
        real_open = page.open
        page.open = lambda job: order.append("open") or real_open(job)

        run(page, jobs(1), cover_letters=True)

        assert order == ["fetch", "open"]

    def test_fixed_cv_writes_letters_only_for_forms_that_require_one(
        self, monkeypatch, claude
    ):
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        build_cv = MagicMock()
        monkeypatch.setattr(apply_module, "build_cv", build_cv)
        letter = Path("letter.pdf")
        letter.with_suffix(".txt").write_text("Dear team, ...")
        build = MagicMock(return_value=letter)
        monkeypatch.setattr(apply_module, "build_cover_letter", build)
        fixed = Path("My CV.pdf")
        optional = FakePage(takes_letter=True)

        run(optional, jobs(1), cover_letters=True, cv=fixed)

        assert optional.cv == fixed and optional.cover_letter is None
        build.assert_not_called()
        build_cv.assert_not_called()

        required = FakePage(
            [Field(label="Cover letter", kind="textarea", required=True)]
        )
        run(
            required,
            [Job(job_id="9", title="Engineer", company="Co9")],
            cover_letters=True,
            cv=fixed,
        )

        build.assert_called_once()
        assert required.filled == {"Cover letter": "Dear team, ..."}

    @pytest.mark.parametrize("heading, written", [("*", True), (" (optional)", False)])
    def test_an_upload_button_gets_a_letter_when_the_form_needs_one(
        self, browser, monkeypatch, heading, written
    ):
        monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)
        buttons = [
            MagicMock(text="Upload resume"),
            MagicMock(text="Upload cover letter"),
        ]
        monkeypatch.setattr(apply_module, "visible_buttons", lambda *a: buttons)
        dialog = MagicMock(text=f"Resume*\nCover letter{heading}\nUpload cover letter")
        write = MagicMock(return_value=Path("letter.pdf"))
        documents = apply_module.Documents(CV, write_letter=write, only_required=True)

        page = apply_module.LinkedInApplyPage()
        assert page._upload_with_buttons(dialog, documents)

        assert write.called == written
        assert buttons[1].click.called == written

    def test_no_letter_unless_asked(self, monkeypatch, claude):
        build = MagicMock()
        monkeypatch.setattr(apply_module, "build_cover_letter", build)

        run(FakePage(), jobs(1))

        build.assert_not_called()


class TestSubmitGuard:
    def button(self, label="", submit_attr=None, text=""):
        b = MagicMock(text=text)
        b.get_attribute.side_effect = lambda name: {
            "aria-label": label,
            "data-live-test-easy-apply-submit-button": submit_attr,
        }.get(name)
        return b

    def test_recognises_submit_buttons(self):
        assert apply_module.is_submit_button(self.button("Submit application"))
        assert apply_module.is_submit_button(self.button(submit_attr=""))
        assert not apply_module.is_submit_button(self.button("Continue to next step"))
        assert not apply_module.is_submit_button(self.button("Review your application"))

    def test_next_never_clicks_submit(self, browser):
        submit = self.button("Submit application")
        browser.driver.find_element.return_value.find_elements.return_value = [submit]

        with pytest.raises(RuntimeError):
            apply_module.LinkedInApplyPage().next()
        submit.click.assert_not_called()

    def test_a_covered_button_is_clicked_by_script(self, browser, monkeypatch):
        from selenium.common.exceptions import ElementClickInterceptedException

        monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)
        button = self.button("Continue to next step")
        button.click.side_effect = ElementClickInterceptedException("covered")
        browser.driver.find_element.return_value.find_elements.return_value = [button]

        apply_module.LinkedInApplyPage().next()

        browser.driver.execute_script.assert_called_with("arguments[0].click()", button)

    def test_discard_closes_the_visible_dialog_and_waits_for_its_question(
        self, browser, monkeypatch
    ):
        monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)
        hidden, dismiss, confirm = MagicMock(), MagicMock(), MagicMock()
        hidden.is_displayed.return_value = False
        browser.driver.find_elements.return_value = [hidden, dismiss]
        # "Discard this application?" shows up on the second look
        looks = iter([[], [confirm]])
        monkeypatch.setattr(apply_module, "visible_buttons", lambda *a: next(looks))

        apply_module.LinkedInApplyPage().discard()

        hidden.click.assert_not_called()
        dismiss.click.assert_called_once()
        confirm.click.assert_called_once()


class TestStuckSteps:
    def test_an_answer_the_page_dropped_is_given_again(self, claude):
        class Stuck(FakePage):
            fills = 0

            def fill(self, field, value):
                # The first click doesn't register, so the step doesn't move on
                self.fills += 1
                if self.fills > 1:
                    super().fill(field, value)

            def next(self):
                if self.filled.get("Commute?"):
                    self.step += 1

        field = Field(
            label="Commute?", kind="radio", options=["Yes", "No"], required=True
        )
        ask_user = MagicMock(return_value=["Yes"])
        page = Stuck([field], [])

        counts = run(page, jobs(1), ask_user=ask_user)

        assert counts["applied"] == 1
        ask_user.assert_called_once()

    def test_a_step_that_doesnt_move_asks_for_its_required_answers(self, claude):
        class Stuck(FakePage):
            fills = 0

            def fill(self, field, value):
                # Neither the answer nor the same answer again registers
                self.fills += 1
                if self.fills > 2:
                    super().fill(field, value)

            def next(self):
                # LinkedIn stays on the step until the question is answered
                if self.filled.get("Commute?"):
                    self.step += 1

        field = Field(
            label="Commute?", kind="radio", options=["Yes", "No"], required=True
        )
        ask_user = MagicMock(side_effect=[["Yes"], ["Yes"]])
        page = Stuck([field], [])

        counts = run(page, jobs(1), ask_user=ask_user)

        assert counts["applied"] == 1
        assert "required" in ask_user.call_args_list[1].args[0][0].question

    def test_a_step_redrawn_while_answering_is_filled_again(self, claude):
        known, _ = claude
        known["City?"] = "Barcelona"

        class Redrawn(FakePage):
            redrawn = False

            def fill(self, field, value):
                if not self.redrawn:
                    self.redrawn = True
                    raise apply_module.StaleElementReferenceException("redrawn")
                super().fill(field, value)

        page = Redrawn([Field(label="City?", kind="text", required=True)])

        counts = run(page, jobs(1))

        assert counts["applied"] == 1
        assert page.filled == {"City?": "Barcelona"}

    def test_a_step_that_never_moves_gives_up(self, claude):
        class Stuck(FakePage):
            def next(self):
                pass

        field = Field(
            label="Commute?", kind="radio", options=["Yes", "No"], required=True
        )
        page = Stuck([field], [])

        counts = run(
            page, jobs(1), ask_user=MagicMock(side_effect=lambda qs: [""] * len(qs))
        )

        assert counts["skipped"] == 1 and page.discarded == ["0"]


class TestAutomaticMode:
    def test_auto_submits_without_asking_and_skips_what_it_cant_answer(
        self, monkeypatch, claude
    ):
        from linkedin_spider.cli import commands

        monkeypatch.setattr(commands, "_require_me", make_me)
        monkeypatch.setattr(commands, "_jobs_from", lambda path: jobs(2))
        seen = {}

        def fake_apply(job_list, me, confirm, asker, pages, **options):
            seen.update(options)
            seen["confirm"] = confirm(job_list[0], {}, [CV])
            seen["asked"] = asker(
                [apply_module.Question(question="Salary?", options=[])]
            )
            return {"applied": 1}

        monkeypatch.setattr(commands, "apply_to_jobs", fake_apply)
        prompt = MagicMock()
        monkeypatch.setattr(commands.display, "prompt", prompt)

        commands.run_apply(None, auto=True)

        assert seen["confirm"] is True and seen["asked"] == [""]
        assert seen["approve"] is None
        prompt.assert_not_called()


class TestFaster:
    def test_jobs_without_easy_apply_get_no_cv(self, monkeypatch, claude):
        monkeypatch.setattr(apply_module, "find_cv", lambda job_id: None)
        monkeypatch.setattr(
            apply_module, "fetch_job", lambda job: setattr(job, "easy_apply", "no")
        )
        build = MagicMock(return_value=CV)
        monkeypatch.setattr(apply_module, "build_cv", build)
        page = FakePage()

        counts = run(page, jobs(1))

        assert counts["external"] == 1
        build.assert_not_called()
        assert page.opened == []

    def test_new_cvs_come_here_to_be_approved(self, monkeypatch, claude):
        import threading

        monkeypatch.setattr(apply_module, "find_cv", lambda job_id: None)
        monkeypatch.setattr(apply_module, "fetch_job", MagicMock())
        here = threading.current_thread()
        shown_on = []

        def build(me, job, pages, **options):
            assert threading.current_thread() is not here
            options["approve"](CV, "CV")
            return CV

        def approve(path, kind):
            shown_on.append(threading.current_thread())
            return "y"

        monkeypatch.setattr(apply_module, "build_cv", build)

        assert run(FakePage(), jobs(3), approve=approve)["applied"] == 3
        assert shown_on == [here] * 3

    def test_what_was_sent_is_kept(self, claude):
        known, _ = claude
        known["Years of Python?"] = "5"
        page = FakePage([Field(label="Years of Python?", kind="text", required=True)])

        run(page, jobs(1))

        sent = jobs_module.load_saved_job("0")["application"]
        assert sent["answers"] == {"Years of Python?": "5"}
        assert sent["documents"] == [str(CV)]


def test_a_turned_down_cv_costs_no_wait(monkeypatch, browser, claude):
    monkeypatch.setattr(apply_module, "find_cv", lambda job_id: None)
    monkeypatch.setattr(apply_module, "fetch_job", MagicMock())

    def build(me, job, pages, **options):
        raise apply_module.CVError("You turned down the CV")

    monkeypatch.setattr(apply_module, "build_cv", build)
    page = FakePage()

    assert run(page, jobs(2))["skipped"] == 2
    assert page.opened == []
    # One per posting read, none after the CVs were turned down
    assert browser.random_delay.call_count == 2


# LinkedIn's current Easy Apply choices: empty labels, the question as every
# radio's aria-label, the option written in a paragraph beside it, and
# checkboxes with no name
LINKEDIN_RADIOS = """<div><p>Do you know LangChain?*</p>
<fieldset role="radiogroup" aria-describedby="error-1"><div>
<div><div><div><input id="a" aria-label="Do you know LangChain?" type="radio" name="g">
<label for="a"></label></div><div><p>Yes</p></div></div></div>
<div><div><div><input id="b" aria-label="Do you know LangChain?" type="radio" name="g">
<label for="b"></label></div><div><p>No</p></div></div></div>
</div></fieldset></div>
<div><p>Your region*</p><fieldset><div>
<div><div><input id="c" type="checkbox"><label for="c"></label></div><p>US</p></div>
<div><div><input id="d" type="checkbox"><label for="d"></label></div><p>European</p></div>
<div><div><input id="e" type="checkbox"><label for="e"></label></div><p>Asia</p></div>
</div></fieldset></div>"""


@pytest.fixture(scope="module")
def chrome():
    try:
        driver = importlib.import_module(
            "linkedin_spider.core.browser"
        ).headless_chrome()
    except Exception as e:
        pytest.skip(f"Chrome isn't available: {e}")
    yield driver
    driver.quit()


def test_linkedin_options_are_read_from_beside_them(chrome, browser):
    browser.driver = chrome
    chrome.get("data:text/html;charset=utf-8," + quote(LINKEDIN_RADIOS))

    radios, boxes = apply_module.collect_fields(
        chrome.find_element(By.TAG_NAME, "body")
    )

    assert radios.label == "Do you know LangChain?"
    assert radios.options == ["Yes", "No"]
    assert radios.required
    apply_module.fill_field(radios, "No")
    assert [i.is_selected() for _, i in radios.element] == [False, True]

    # Checkboxes without a name are one question, by the box they're in
    assert boxes.label == "Your region"
    assert boxes.options == ["US", "European", "Asia"]
    apply_module.fill_field(boxes, "European")
    assert [i.is_selected() for _, i in boxes.element] == [False, True, False]


def test_a_question_with_a_note_under_it_is_read(chrome, browser):
    browser.driver = chrome
    page = (
        "<div><p>Were you referred by a client?*</p><div><p>(<em>Note: customers"
        " don't count</em>)</p></div>" + LINKEDIN_RADIOS.split("\n", 1)[1]
    )
    chrome.get("data:text/html;charset=utf-8," + quote(page))

    radios = apply_module.collect_fields(chrome.find_element(By.TAG_NAME, "body"))[0]

    assert radios.label == "Were you referred by a client?"
    assert radios.options == ["Yes", "No"]
    assert radios.required


def test_a_heading_before_a_question_is_not_its_label(chrome, browser):
    browser.driver = chrome
    page = (
        "<div><p>**Technical Questions**</p><div><label for='s'><div>Years in the"
        " role?*</div></label><div><select id='s' required><option value=''>Select"
        " an option</option><option value='1'>2-4 years</option></select></div>"
        "</div></div><div><p>Years of Python*</p><div><div><input id='y'"
        " aria-label='Years of Python'></div></div></div>"
    )
    chrome.get("data:text/html;charset=utf-8," + quote(page))

    select, years = apply_module.collect_fields(
        chrome.find_element(By.TAG_NAME, "body")
    )

    assert select.label == "Years in the role?"
    # A required marker beside the field, in a paragraph repeating its question
    assert years.label == "Years of Python" and years.required


def test_an_option_ending_in_a_non_breaking_space_is_picked(chrome, browser):
    browser.driver = chrome
    page = (
        "<label for='s'>Role category*</label><select id='s'><option value=''>"
        "Select an option</option><option value='1'>Engineering &amp; Dev&nbsp;"
        "</option><option value='2'>Sales&nbsp;</option></select>"
    )
    chrome.get("data:text/html;charset=utf-8," + quote(page))

    (select,) = apply_module.collect_fields(chrome.find_element(By.TAG_NAME, "body"))
    apply_module.fill_field(select, select.options[0])

    assert select.options == ["Engineering & Dev", "Sales"]
    assert select.element.get_attribute("value") == "1"


def test_linkedin_date_picker_gives_its_format(chrome, browser):
    browser.driver = chrome
    page = (
        "<label for='a'>Start date*</label><input id='a' required lang='en-US'"
        " data-testid='date-picker-input'><label for='b'>Fecha de inicio</label>"
        "<input id='b' lang='es-ES' data-testid='date-picker-input'>"
    )
    chrome.get("data:text/html;charset=utf-8," + quote(page))

    us, es = apply_module.collect_fields(chrome.find_element(By.TAG_NAME, "body"))

    assert (us.kind, us.format) == ("date", "MM/DD/YYYY")
    assert (es.kind, es.format) == ("date", "DD/MM/YYYY")


# What LinkedIn shows instead of the form once a day's applications are used up
LIMIT_REACHED = """
<main><a href="#" aria-label="Easy Apply to this job" data-view-name="job-apply-button"
   onclick="document.getElementById('d').show(); return false">Easy Apply</a></main>
<dialog id="d"><h2>You reached today's Easy Apply limit</h2><button>Got it</button></dialog>
"""


def test_the_daily_easy_apply_limit_stops_the_run(chrome, browser, monkeypatch):
    monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)
    browser.driver = chrome
    browser.current_url = "https://www.linkedin.com/jobs/view/0/"
    chrome.get("data:text/html;charset=utf-8," + quote(LIMIT_REACHED))

    with pytest.raises(apply_module.EasyApplyLimit):
        apply_module.LinkedInApplyPage().open(jobs(1)[0])


# LinkedIn's safety reminder before some forms: "Continue applying" goes on to
# the form, "Review job post" closes it
SAFETY_TIPS = """
<main><a href="#" aria-label="Easy Apply to this job" data-view-name="job-apply-button"
   onclick="document.getElementById('tips').show(); return false">Easy Apply</a></main>
<dialog id="tips"><div data-sdui-screen="com.linkedin.jobs.PreApplySafetyTipsModal">
<h2>Job search safety reminder</h2><button>Review job post</button>
<a href="/jobs/view/0/?applicantTrackingSystemName=LinkedIn"
   onclick="document.getElementById('tips').close();
            document.getElementById('form').show(); return false">Continue applying</a>
</div></dialog>
<dialog id="form"><label for="e">Email</label><input id="e"><button>Next</button></dialog>
"""


def test_the_safety_reminder_is_passed_on_to_the_form(chrome, browser, monkeypatch):
    monkeypatch.setattr(apply_module.time, "sleep", lambda seconds: None)
    browser.driver = chrome
    browser.current_url = "https://www.linkedin.com/jobs/view/0/"
    chrome.get("data:text/html;charset=utf-8," + quote(SAFETY_TIPS))
    page = apply_module.LinkedInApplyPage()

    assert page.open(jobs(1)[0]) == "easy"
    assert [f.label for f in page.fields()] == ["Email"]


# A text box that loses every fifth key, as busy pages do
DROPPING_KEYS = """
<textarea id="t"></textarea>
<script>
let keys = 0;
document.getElementById('t').addEventListener('keydown', e => {
  if (++keys % 5 === 0) e.preventDefault();
});
</script>
"""


def test_text_the_page_loses_keys_of_goes_in_whole(chrome, browser):
    browser.driver = chrome
    chrome.get("data:text/html;charset=utf-8," + quote(DROPPING_KEYS))
    box = chrome.find_element(By.ID, "t")
    text = "I designed and built an AI video search ecosystem."

    apply_module.fill_field(Field(label="Project", kind="textarea", element=box), text)

    assert box.get_attribute("value") == text


def test_documents_are_sent_under_the_owners_name(tmp_path):
    cv, letter = (
        tmp_path / "123-co-engineer.pdf",
        tmp_path / "letters" / "123-co-engineer.pdf",
    )
    letter.parent.mkdir()
    cv.write_bytes(b"cv")
    letter.write_bytes(b"letter")
    documents = apply_module.Documents(cv, letter, owner="Ana García")

    sent_cv = Path(documents.upload_path(cv))
    sent_letter = Path(documents.upload_path(letter))

    assert sent_cv.name == "Ana García - CV.pdf" and sent_cv.read_bytes() == b"cv"
    assert sent_letter.name == "Ana García - Cover letter.pdf"
    assert sent_letter.read_bytes() == b"letter"
    assert apply_module.Documents(cv).upload_path(cv) == str(cv.resolve())
