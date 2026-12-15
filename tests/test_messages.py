"""
Tests for answering LinkedIn messages: drafts, your say, questions and what's
remembered, automatic mode and limits.
"""

import csv
import importlib
from unittest.mock import MagicMock

import pytest

from linkedin_spider.core.jobs import Question
from tests.conftest import private
from tests.test_cv import make_me

msg = importlib.import_module("linkedin_spider.core.messages")
Draft = msg.Draft


def thread(n):
    return msg.Thread(name=f"P{n}", last_message=f"Hello {n}")


def draft(reply="Thanks!", questions=(), remember=()):
    return Draft(
        summary="A recruiter",
        reply=reply,
        questions=[Question(question=q, options=[]) for q in questions],
        remember=list(remember),
    )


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


def drafts(monkeypatch, *items, systems=None):
    replies = list(items)
    told = []

    def ask(schema, system, messages, effort="medium"):
        told.append(messages[-1]["content"])
        if systems is not None:
            systems.append(system)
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
            draft("Tuesday at 10 works", questions=["Is Tuesday at 10 OK?"]),
            draft("Write to me at ANA@example.com"),
        )

        done = msg.reply_to_messages(make_me(), auto=True)

        assert inbox == ["Thanks, glad to connect!"]
        assert len(done["left"]) == 2
        assert logged() == [("P1", "sent"), ("P2", "left"), ("P3", "left")]

    def test_what_was_left_for_you_isnt_drafted_again(self, monkeypatch, inbox):
        drafts(monkeypatch, *[draft("Call me", questions=["Call when?"])] * 3)
        msg.reply_to_messages(make_me(), auto=True)
        told = drafts(monkeypatch)

        msg.reply_to_messages(make_me(), auto=True)

        assert told == []

    def test_no_reply_needed_is_skipped(self, monkeypatch, inbox):
        drafts(monkeypatch, draft(""), draft(""), draft(""))

        done = msg.reply_to_messages(make_me(), auto=True)

        assert inbox == [] and len(done["skipped"]) == 3

    def test_a_closed_browser_stops_the_run(self, monkeypatch, inbox):
        opened = []

        def closed(t):
            opened.append(t.name)
            raise msg.BROWSER_GONE[0]("browser has closed")

        monkeypatch.setattr(msg, "read_conversation", closed)

        done = msg.reply_to_messages(make_me(), review=lambda *_: "n")

        assert opened == ["P1"] and done == {"sent": [], "skipped": [], "left": []}

    def test_stops_at_the_limit(self, monkeypatch, inbox):
        monkeypatch.setattr(msg, "MAX_REPLIES_PER_RUN", 2)
        drafts(monkeypatch, draft(), draft(), draft())

        done = msg.reply_to_messages(make_me(), auto=True)

        assert len(inbox) == 2 and len(done["sent"]) == 2


class TestQuestionsAndMemory:
    def test_what_it_cant_answer_is_asked_and_remembered(self, monkeypatch, inbox):
        systems = []
        told = drafts(
            monkeypatch,
            draft("Happy to talk", questions=["What salary should I give P1?"]),
            draft("I'm after 60-70k", remember=["Wants 60-70k EUR"]),
            draft("Thanks!"),
            draft("Thanks!"),
            systems=systems,
        )
        asked = []

        def ask(questions):
            asked.append([q.question for q in questions])
            return ["60-70k EUR"]

        msg.reply_to_messages(make_me(), lambda t, d: "y", ask=ask)

        assert asked == [["What salary should I give P1?"]]
        assert "60-70k EUR" in told[1]
        assert inbox == ["I'm after 60-70k", "Thanks!", "Thanks!"]
        assert "- Wants 60-70k EUR" in msg.load_memory()
        assert private(msg.memory_path())
        # The next conversations, and every later run, are drafted with it
        assert "Wants 60-70k" not in systems[0]
        assert "Wants 60-70k EUR" in systems[2]

    def test_auto_mode_asks_then_shows_you_the_reply(self, monkeypatch, inbox):
        drafts(
            monkeypatch,
            draft("Sure", questions=["Is Tuesday OK?"]),
            draft("Tuesday works"),
            draft("Thanks!"),
            draft("Thanks!"),
        )
        shown = []

        def review(t, d):
            shown.append(d.reply)
            return "y"

        msg.reply_to_messages(make_me(), review, auto=True, ask=lambda qs: ["yes"])

        assert shown == ["Tuesday works"]
        assert inbox == ["Tuesday works", "Thanks!", "Thanks!"]

    def test_unanswered_questions_stay_pending_until_you_answer(
        self, monkeypatch, inbox
    ):
        drafts(
            monkeypatch,
            draft("Sure", questions=["Is Tuesday OK?"]),
            draft(""),
            draft(""),
        )

        done = msg.reply_to_messages(make_me(), lambda t, d: "y", ask=lambda qs: [""])

        assert inbox == [] and logged()[0] == ("P1", "left")
        assert "Is Tuesday OK?" in done["left"][0]
        kept = msg.load_conversations()["P1"]
        assert (kept["status"], kept["questions"]) == ("left", ["Is Tuesday OK?"])

        told = drafts(monkeypatch, draft("Sure", questions=["Is Tuesday OK?"]))
        msg.reply_to_messages(make_me(), lambda t, d: "y", ask=lambda qs: [""])

        assert len(told) == 1  # Only the pending one comes back

    def test_conversations_are_kept_with_your_answers(self, monkeypatch, inbox):
        def read(t):
            t.url = f"https://www.linkedin.com/messaging/thread/{t.name}/"
            t.text = "Hi, are you free on Tuesday?"
            return t.text

        monkeypatch.setattr(msg, "read_conversation", read)
        drafts(
            monkeypatch,
            draft("Sure", questions=["Free on Tuesday?"]),
            draft("Tuesday works"),
            draft(""),
            draft(""),
        )
        msg.reply_to_messages(make_me(), lambda t, d: "y", ask=lambda qs: ["After 10"])

        p1 = msg.load_conversations()["https://www.linkedin.com/messaging/thread/P1/"]
        assert (p1["status"], p1["text"]) == ("sent", "Hi, are you free on Tuesday?")
        assert p1["answers"] == [{"question": "Free on Tuesday?", "answer": "After 10"}]
        assert [r["text"] for r in p1["replies"]] == ["Tuesday works"]
        assert private(msg.conversations_path())

        # A new message there: what you answered before goes with it
        monkeypatch.setattr(
            msg, "waiting_threads", lambda: [msg.Thread("P1", "And Wednesday?")]
        )
        told = drafts(monkeypatch, draft("Wednesday too"))
        msg.reply_to_messages(make_me(), lambda t, d: "y", ask=lambda qs: [])

        assert "After 10" in told[0]

    def test_unattended_auto_runs_leave_questions_for_you(self, monkeypatch, inbox):
        drafts(monkeypatch, *[draft("Sure", questions=["Which day?"])] * 3)

        done = msg.reply_to_messages(make_me(), auto=True)

        assert inbox == [] and len(done["left"]) == 3
        assert msg.load_conversations()["P2"]["draft"] == "Sure"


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
    browser.cancelled.wait.return_value = False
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


def test_the_whole_inbox_is_read_by_scrolling(monkeypatch):
    screens = iter(
        [
            [["Ana", "Hi", "Ana\nHi"], ["Bo", "Yo", "Bo\nYo"]],
            [["Bo", "Yo", "Bo\nYo"], ["Cy", "Hey", "Cy\nHey"]],
        ]
    )
    browser = MagicMock(current_url=msg.MESSAGING_URL)
    browser.cancelled.wait.return_value = False
    browser.driver.execute_script.side_effect = lambda script, *args: (
        next(screens, [["Cy", "Hey", "Cy\nHey"]]) if script == msg.THREADS_JS else None
    )
    monkeypatch.setattr(msg, "browser", browser)
    ask = MagicMock(return_value=msg.Inbox(waiting=[0, 2]))
    monkeypatch.setattr(msg.ai, "ask", ask)

    threads = msg.waiting_threads()

    assert [t.name for t in threads] == ["Ana", "Cy"]
    assert ask.call_args.args[2][0]["content"].count("<item") == 3
    scrolls = [
        c
        for c in browser.driver.execute_script.call_args_list
        if c.args[0] == msg.SCROLL_JS
    ]
    assert len(scrolls) == 4  # Then three looks with nothing new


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
