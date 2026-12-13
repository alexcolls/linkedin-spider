"""Tests for answering LinkedIn messages: drafts, your say, automatic mode and limits."""

import csv
import importlib
from unittest.mock import MagicMock

import pytest

from tests.test_cv import make_me

msg = importlib.import_module("linkedin_spider.core.messages")
Draft = msg.Draft


def thread(n):
    return msg.Thread(name=f"P{n}", last_message=f"Hello {n}")


def draft(reply="Thanks!", needs_you=False, reason=""):
    return Draft(summary="A recruiter", reply=reply, needs_you=needs_you, reason=reason)


@pytest.fixture
def inbox(monkeypatch):
    """Three conversations waiting; what's sent is recorded."""
    browser = MagicMock()
    browser.login_linkedin.return_value = True
    monkeypatch.setattr(msg, "browser", browser)
    monkeypatch.setattr(
        msg, "waiting_threads", lambda: [thread(1), thread(2), thread(3)]
    )
    monkeypatch.setattr(msg, "read_conversation", lambda t: "Hi, are you free?")
    sent = []
    monkeypatch.setattr(msg, "send_reply", sent.append)
    return sent


def drafts(monkeypatch, *items):
    replies = list(items)
    told = []

    def ask(schema, system, messages, effort="medium"):
        told.append(messages[-1]["content"])
        messages.append({"role": "assistant", "content": "{}"})
        return replies.pop(0)

    monkeypatch.setattr(msg.ai, "ask", ask)
    return told


def logged():
    with open(msg.log_path(), encoding="utf-8", newline="") as f:
        return [(row["with"], row["action"]) for row in csv.DictReader(f)]


class TestYouDecide:
    def test_send_revise_and_skip(self, monkeypatch, inbox):
        told = drafts(
            monkeypatch,
            draft("Thanks!"),
            draft("Sure"),
            draft("Sure, Tuesday works"),
            draft("No thanks"),
        )
        answers = iter(["y", "Say Tuesday works", "y", "n"])

        done = msg.reply_to_messages(make_me(), lambda t, d: next(answers))

        assert inbox == ["Thanks!", "Sure, Tuesday works"]
        assert "Say Tuesday works" in told[2]
        assert [len(done[k]) for k in ("sent", "skipped", "left")] == [2, 1, 0]
        assert logged() == [("P1", "sent"), ("P2", "sent"), ("P3", "skipped")]

    def test_handled_conversations_are_not_asked_about_again(self, monkeypatch, inbox):
        drafts(monkeypatch, draft(), draft(), draft())
        msg.reply_to_messages(make_me(), lambda t, d: "n")
        review = MagicMock()

        msg.reply_to_messages(make_me(), review)

        review.assert_not_called()

    def test_someone_has_to_review(self, inbox):
        with pytest.raises(ValueError):
            msg.reply_to_messages(make_me())


class TestAutomatic:
    def test_only_replies_that_commit_you_to_nothing_are_sent(self, monkeypatch, inbox):
        drafts(
            monkeypatch,
            draft("Thanks, glad to connect!"),
            draft("Tuesday at 10 works", needs_you=True, reason="Schedules a call"),
            draft("Write to me at ANA@example.com"),
        )

        done = msg.reply_to_messages(make_me(), auto=True)

        assert inbox == ["Thanks, glad to connect!"]
        assert len(done["left"]) == 2
        assert logged() == [("P1", "sent"), ("P2", "left"), ("P3", "left")]

    def test_what_was_left_for_you_isnt_drafted_again(self, monkeypatch, inbox):
        drafts(monkeypatch, *[draft("Call me", needs_you=True)] * 3)
        msg.reply_to_messages(make_me(), auto=True)
        told = drafts(monkeypatch)

        msg.reply_to_messages(make_me(), auto=True)

        assert told == []

    def test_no_reply_needed_is_skipped(self, monkeypatch, inbox):
        drafts(monkeypatch, draft(""), draft(""), draft(""))

        done = msg.reply_to_messages(make_me(), auto=True)

        assert inbox == [] and len(done["skipped"]) == 3

    def test_stops_at_the_limit(self, monkeypatch, inbox):
        monkeypatch.setattr(msg, "MAX_REPLIES_PER_RUN", 2)
        drafts(monkeypatch, draft(), draft(), draft())

        done = msg.reply_to_messages(make_me(), auto=True)

        assert len(inbox) == 2 and len(done["sent"]) == 2


def test_contact_details_are_spotted():
    me = make_me()
    me.contact.phone = "+34 600 123 456"

    assert msg.shares_contact("mail ana@EXAMPLE.com", me)
    assert msg.shares_contact("call 600-123-456", me)
    assert not msg.shares_contact("call 600-12", me)
    assert not msg.shares_contact("Thanks!", me)


def test_a_reply_is_typed_line_by_line_and_checked(monkeypatch):
    browser = MagicMock()
    box, button = MagicMock(), MagicMock()
    browser.driver.find_elements.side_effect = lambda by, selector: (
        [box] if "contenteditable" in selector else [button]
    )
    browser.driver.execute_script.return_value = "Hi\nThanks!\nSee you"
    monkeypatch.setattr(msg, "browser", browser)
    monkeypatch.setattr(msg.time, "sleep", lambda s: None)

    msg.send_reply("Thanks!\nSee you")

    typed = [c.args for c in box.send_keys.call_args_list]
    assert typed == [("Thanks!",), (msg.Keys.SHIFT, msg.Keys.ENTER), ("See you",)]
    button.click.assert_called_once()


def test_a_reply_that_never_shows_up_is_an_error(monkeypatch):
    browser = MagicMock()
    browser.driver.find_elements.return_value = [MagicMock()]
    browser.driver.execute_script.return_value = "Hi"
    monkeypatch.setattr(msg, "browser", browser)
    monkeypatch.setattr(msg.time, "sleep", lambda s: None)
    clock = iter(range(0, 100, 5))
    monkeypatch.setattr(msg.time, "time", lambda: next(clock))

    with pytest.raises(RuntimeError):
        msg.send_reply("Thanks!")


def test_the_conversations_waiting_are_picked_from_the_list(monkeypatch):
    browser = MagicMock(current_url=msg.MESSAGING_URL)
    browser.driver.execute_script.return_value = [
        ["Ana", "Are you free?", "Ana\nDec 10\nAre you free?"],
        ["Bo", "You: thanks", "Bo\nDec 9\nYou: thanks"],
    ]
    monkeypatch.setattr(msg, "browser", browser)
    ask = MagicMock(return_value=msg.Inbox(waiting=[0, 0, 7]))
    monkeypatch.setattr(msg.ai, "ask", ask)

    threads = msg.waiting_threads()

    assert threads == [msg.Thread("Ana", "Are you free?")]
    assert '<item number="1">' in ask.call_args.args[2][0]["content"]


def test_a_conversation_is_opened_from_the_list_and_read(monkeypatch):
    browser = MagicMock(current_url="https://www.linkedin.com/messaging/thread/x/")
    browser.driver.execute_script.side_effect = lambda script, *args: (
        script == msg.OPEN_JS or (args == ("P1",) and "P1: Hello")
    )
    monkeypatch.setattr(msg, "browser", browser)
    t = thread(1)

    assert msg.read_conversation(t) == "P1: Hello"
    assert t.url == "https://www.linkedin.com/messaging/thread/x/"


def test_a_conversation_no_longer_in_the_list_is_skipped(monkeypatch):
    browser = MagicMock()
    browser.driver.execute_script.return_value = False
    monkeypatch.setattr(msg, "browser", browser)

    with pytest.raises(ValueError):
        msg.read_conversation(thread(1))
