"""Tests for asking once what waiting applications need to know."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from linkedin_spider import ai
from linkedin_spider.cli import commands
from linkedin_spider.core import questions as q
from linkedin_spider.core.applications import log_outcome
from linkedin_spider.core.cv import add_note, load_notes
from linkedin_spider.core.jobs import Job, Question
from tests.test_cv import make_me


def wait(job_id, *asked, days=0):
    path = Path("data/jobs") / f"{job_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    since = datetime.now() - timedelta(days=days)
    left = {"time": since.isoformat(), "questions": list(asked)}
    path.write_text(
        json.dumps({"job_id": job_id, "title": f"Job {job_id}", "unanswered": left})
    )


@pytest.fixture
def claude(monkeypatch):
    """Claude's questions, and what it was sent."""
    sent = []
    to_ask = [
        Question(question="Years with Kubernetes and Bash?", options=[]),
        Question(question="Do you freelance?", options=["Yes", "No"]),
    ]

    def ask(schema, system, messages, effort="medium"):
        sent.append((system, messages[0]["content"]))
        return schema(questions=to_ask)

    monkeypatch.setattr(ai, "ask", ask)
    monkeypatch.setattr(commands, "_require_me", make_me)
    return sent


def test_answers_go_in_the_notes_and_empty_ones_are_left_out(claude, monkeypatch):
    add_note("Salary: 50000")
    wait("1", "Years with Kubernetes?")
    wait("2", "How long have you used Bash?", "Are you a freelancer?")
    monkeypatch.setattr(commands, "ask_user", lambda qs: [replies.pop(0)])
    replies = ["2 and 8", ""]

    assert commands.run_questions() == 1

    system, asked = claude[0]
    # Claude leaves out what the notes say, so it needs to see them
    assert "Salary: 50000" in system
    assert "- Job 2: How long have you used Bash?; Are you a freelancer?" in asked
    assert "- Years with Kubernetes and Bash? 2 and 8" in load_notes()
    assert "freelance" not in load_notes()


def test_only_recent_jobs_still_waiting_count(claude):
    wait("1", "Kubernetes?")
    wait("2", "Bash?")
    wait("3", "Cobol?", days=q.MAX_AGE_DAYS + 1)
    log_outcome(Job(job_id="2", title="Job 2"), "applied", None)

    assert [job["job_id"] for job in q.waiting_jobs()] == ["1"]
    assert q.waiting_jobs(["2", "3"]) == []


def test_nothing_waiting_asks_nothing(claude):
    assert commands.run_questions() == 0
    assert claude == []


def test_notes_keep_what_you_wrote(claude):
    path = Path("data/notes.md")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("## Salary\n- 50000\n")

    add_note("Bash: 8 years")
    path.write_text(path.read_text() + "\n## Travel\n- Yes\n")
    add_note("Kubernetes:\n2 years")

    assert path.read_text() == (
        "## Salary\n- 50000\n\n## Answers to application questions\n"
        "- Kubernetes: 2 years\n- Bash: 8 years\n\n## Travel\n- Yes\n"
    )


@pytest.mark.parametrize("auto", [True, False])
def test_apply_ends_with_the_questions_unless_automatic(monkeypatch, claude, auto):
    wait("1", "Kubernetes?")
    wait("9", "From another file?")
    monkeypatch.setattr(commands, "_jobs_from", lambda path: [Job(job_id="1")])
    monkeypatch.setattr(commands, "apply_to_jobs", lambda *a, **k: {"skipped": 1})
    monkeypatch.setattr(commands.display, "confirm", lambda *a, **k: True)
    ask_user = MagicMock(return_value=["Yes"])
    monkeypatch.setattr(commands, "ask_user", ask_user)

    assert commands.run_apply(None, auto=auto) == {"skipped": 1}

    assert ask_user.call_count == (0 if auto else 2)
    if not auto:
        assert "another file" not in claude[0][1]


def test_an_apply_run_survives_claude_being_out(monkeypatch, claude):
    wait("1", "Kubernetes?")
    monkeypatch.setattr(commands, "_jobs_from", lambda path: [Job(job_id="1")])
    monkeypatch.setattr(commands, "apply_to_jobs", lambda *a, **k: {"skipped": 1})
    monkeypatch.setattr(commands.display, "confirm", lambda *a, **k: True)
    monkeypatch.setattr(ai, "ask", MagicMock(side_effect=ai.AIError("limit reached")))

    assert commands.run_apply(None, auto=False) == {"skipped": 1}
