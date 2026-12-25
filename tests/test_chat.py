"""Tests for the chat: the agent's tools, background tasks and their questions."""

import threading
import time
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from typer.testing import CliRunner

from linkedin_spider import ai
from linkedin_spider.cli import chat, display
from linkedin_spider.cli.main import app
from linkedin_spider.core import browser


@pytest.fixture(autouse=True)
def fresh_chat(monkeypatch):
    monkeypatch.setattr(chat, "_task", None)
    monkeypatch.setattr(chat, "_count", 0)
    monkeypatch.setattr(chat, "_updates", [])
    yield
    if chat._task:
        chat._task.thread.join(timeout=5)
    browser.cancelled.clear()


def answer(monkeypatch, reply):
    monkeypatch.setattr(display, "prompt", lambda *_, **__: reply)


def fake_runners(monkeypatch, fail_on=None):
    ran = []

    def runner(step):
        ran.append(step.action)
        if step.action == fail_on:
            raise ValueError("boom")
        return f"{step.action} ok"

    monkeypatch.setattr(chat, "RUNNERS", {a: runner for a in chat.RUNNERS})
    return ran


STEPS = [
    {"action": "me"},
    {"action": "find_jobs", "request": "python"},
    {"action": "build_cvs"},
]


class TestStartTask:
    def test_declined_runs_nothing(self, monkeypatch):
        ran = fake_runners(monkeypatch)
        answer(monkeypatch, "n")

        result = chat.tools()["start_task"].call({"title": "Hunt", "steps": STEPS})

        assert "doesn't want" in result
        assert chat._task is None and ran == []

    def test_a_change_request_goes_back_to_the_agent(self, monkeypatch):
        fake_runners(monkeypatch)
        answer(monkeypatch, "only 1 page CVs")

        result = chat.tools()["start_task"].call({"title": "Hunt", "steps": STEPS})

        assert "only 1 page CVs" in result
        assert chat._task is None

    def test_find_jobs_needs_a_request(self, monkeypatch):
        answer(monkeypatch, "y")

        result = chat.tools()["start_task"].call(
            {"title": "Hunt", "steps": [{"action": "find_jobs"}]}
        )

        assert "needs a request" in result and chat._task is None

    def test_runs_every_step_in_order_in_the_background(self, monkeypatch):
        ran = fake_runners(monkeypatch)
        answer(monkeypatch, "y")

        chat.tools()["start_task"].call({"title": "Hunt", "steps": STEPS})
        chat._task.thread.join(timeout=5)

        assert chat._task.thread is not threading.current_thread()
        assert ran == ["me", "find_jobs", "build_cvs"]
        assert chat._task.state == "done"
        assert chat._task.path.exists()
        assert "build_cvs ok" in chat._updates[0]

    def test_stops_at_the_first_failed_step(self, monkeypatch):
        ran = fake_runners(monkeypatch, fail_on="find_jobs")
        answer(monkeypatch, "y")

        chat.tools()["start_task"].call({"title": "Hunt", "steps": STEPS})
        chat._task.thread.join(timeout=5)

        assert ran == ["me", "find_jobs"]
        assert chat._task.state == "failed"
        assert chat._task.results[0] == "me: me ok"
        assert chat._task.results[1].startswith("find_jobs: failed")

    def test_one_task_at_a_time(self, monkeypatch):
        chat._task = MagicMock(state="running", number=1)

        result = chat.tools()["start_task"].call({"title": "Again", "steps": STEPS})

        assert "still running" in result


class TestQuestionsFromATask:
    def ask_from_thread(self, monkeypatch):
        """Start a task whose thread asks a question, and wait until it's asked."""
        monkeypatch.setattr(display, "task_prompt", chat._ask_in_chat)
        monkeypatch.setattr(chat, "notify", lambda *_: None)
        got = []
        task = chat.Task(1, "Ask", [])
        task.thread = threading.Thread(
            target=lambda: got.append(
                _catch(lambda: display.prompt("Submit?", default="n"))
            ),
            daemon=True,
        )
        chat._task = task
        task.thread.start()
        for _ in range(100):
            if task.question:
                break
            time.sleep(0.01)
        return task, got

    def test_go_to_the_chat_and_come_back_with_your_answer(self, monkeypatch):
        task, got = self.ask_from_thread(monkeypatch)
        assert task.question == "Submit? [n]"

        chat.Chat(menu=lambda: None, tty=False)._handle("y")
        task.thread.join(timeout=5)

        assert got == ["y"]
        assert task.question is None

    def test_stopping_unwinds_like_ctrl_c(self, monkeypatch):
        task, got = self.ask_from_thread(monkeypatch)

        task.stop()
        task.thread.join(timeout=5)

        assert got == ["KeyboardInterrupt"]

    def test_main_thread_prompts_stay_on_the_console(self, monkeypatch):
        monkeypatch.setattr(display, "task_prompt", MagicMock())
        monkeypatch.setattr(display.console, "input", lambda *_: "typed")

        assert display.prompt("Name") == "typed"
        display.task_prompt.assert_not_called()


def _catch(fn):
    try:
        return fn()
    except KeyboardInterrupt:
        return "KeyboardInterrupt"


def test_stopping_makes_the_next_page_load_act_like_ctrl_c():
    browser.cancelled.set()

    with pytest.raises(KeyboardInterrupt):
        browser.get("https://www.linkedin.com/feed/")
    with pytest.raises(KeyboardInterrupt):
        browser.random_delay(5, 5)


def reply(*blocks, stop="end_turn"):
    return SimpleNamespace(content=list(blocks), stop_reason=stop)


def text(t):
    return SimpleNamespace(type="text", text=t)


class TestAgentTurn:
    def test_runs_tools_and_sends_their_results_back(self, monkeypatch):
        tool_use = SimpleNamespace(type="tool_use", id="t1", name="status", input={})
        create = MagicMock(
            side_effect=[reply(tool_use, stop="tool_use"), reply(text("All set"))]
        )
        client = SimpleNamespace(
            beta=SimpleNamespace(messages=SimpleNamespace(create=create))
        )
        monkeypatch.setattr(ai, "client", lambda: client)
        history = []

        chat.agent_turn(history, "what do I have?")

        sent = create.call_args_list[1].kwargs["messages"]
        result = sent[2]["content"][0]
        assert result["type"] == "tool_result" and result["tool_use_id"] == "t1"
        assert '"profile": null' in result["content"]
        assert len(history) == 4

    def test_a_failed_turn_is_forgotten_and_task_news_kept(self, monkeypatch):
        def fail():
            raise ai.AIError("no key")

        monkeypatch.setattr(ai, "client", fail)
        chat._updates.append("<task_update>done</task_update>")
        history = []

        chat.agent_turn(history, "hi")

        assert history == []
        assert chat._updates == ["<task_update>done</task_update>"]


def test_no_arguments_opens_the_chat_and_exit_leaves(monkeypatch):
    monkeypatch.setattr(ai, "client", MagicMock(side_effect=AssertionError))

    result = CliRunner().invoke(app, [], input="/help\n/exit\n")

    assert result.exit_code == 0, result.output
    assert "Welcome to LinkedIn Spider" in result.output
    assert "/menu" in result.output


class TestRemembering:
    @pytest.fixture
    def claude(self, monkeypatch):
        from anthropic.types.beta import BetaTextBlock

        create = MagicMock(
            return_value=reply(BetaTextBlock(type="text", text="Hello Ana"))
        )
        client = SimpleNamespace(
            beta=SimpleNamespace(messages=SimpleNamespace(create=create))
        )
        monkeypatch.setattr(ai, "client", lambda: client)
        return create

    def test_the_next_chat_continues_the_conversation(self, claude):
        first = chat.Chat(menu=lambda: None, tty=False)
        first._handle("hi")

        later = chat.Chat(menu=lambda: None, tty=False)
        later.resume()

        assert later.path == first.path
        assert later.history == [
            {"role": "user", "content": [{"type": "text", "text": "hi"}]},
            {"role": "assistant", "content": [{"type": "text", "text": "Hello Ana"}]},
        ]
        later._handle("and now?")
        news = claude.call_args.kwargs["messages"][2]["content"]
        assert "restarted" in news[0]["text"] and news[-1]["text"] == "and now?"

    def test_clear_starts_a_new_conversation(self, claude):
        talk = chat.Chat(menu=lambda: None, tty=False)
        talk._handle("hi")
        old = talk.path

        talk._command("/clear")
        talk._handle("hello again")

        assert talk.path != old
        assert len(list(old.parent.glob("*.json"))) == 2

    def test_nothing_to_continue(self):
        talk = chat.Chat(menu=lambda: None, tty=False)
        talk.resume()

        assert talk.history == [] and chat._updates == []


def test_a_tasks_workers_write_to_its_log(monkeypatch):
    import io

    task = SimpleNamespace(
        thread=SimpleNamespace(name="task-1", join=lambda timeout=None: None),
        write=MagicMock(),
        state="running",
    )
    monkeypatch.setattr(chat, "_task", task)
    screen = io.StringIO()
    out = chat._Output(screen)

    for name in ("task-1", "task-1_worker", "task-12_worker", "other"):
        writer = threading.Thread(target=out.write, args=(name,), name=name)
        writer.start()
        writer.join()

    assert [c.args[0] for c in task.write.call_args_list] == ["task-1", "task-1_worker"]
    assert screen.getvalue() == "task-12_workerother"


def test_new_steps_check_applications_and_answer_messages(monkeypatch):
    monkeypatch.setattr(
        chat.commands,
        "run_applications",
        MagicMock(return_value=[{"status": "viewed"}, {"status": "applied"}]),
    )
    inbox = MagicMock(
        return_value={"sent": ["A: hi"], "skipped": [], "left": ["B: call"]}
    )
    monkeypatch.setattr(chat.commands, "run_inbox", inbox)

    checked = chat.RUNNERS["check_applications"](chat.Step(action="check_applications"))
    replied = chat.RUNNERS["messages"](chat.Step(action="messages", auto=True))

    assert checked == "2 applications: 1 viewed, 1 applied"
    assert replied == "1 sent, 1 left; left for the user: B: call"
    inbox.assert_called_once_with(True)
    assert "sends real messages" in chat.describe(chat.Step(action="messages"))


def test_outreach_can_be_automatic(monkeypatch):
    outreach = MagicMock(return_value={"sent": 2})
    monkeypatch.setattr(chat.commands, "run_outreach", outreach)

    done = chat.RUNNERS["outreach"](
        chat.Step(action="outreach", list_name="investors", auto=True)
    )

    outreach.assert_called_once_with("investors", "", 6, auto=True)
    assert done.startswith("2 sent")
