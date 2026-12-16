"""Tests for writing documents on worker threads while this one keeps the prompts."""

import threading
import time
from types import SimpleNamespace

import pytest

from linkedin_spider import ai
from linkedin_spider.core import browser
from linkedin_spider.core.workers import Workers


def test_work_runs_at_once_and_results_come_back_in_order():
    started = []
    release = threading.Event()

    def slow(n):
        started.append(n)
        release.wait(5)
        return n * 10

    with Workers(3) as workers:
        futures = [workers.submit(slow, n) for n in range(3)]
        deadline = time.time() + 5
        while len(started) < 3 and time.time() < deadline:
            time.sleep(0.01)
        release.set()
        workers.wait(futures)

    assert sorted(started) == [0, 1, 2]
    assert [f.result() for f in futures] == [0, 10, 20]


def test_a_workers_prompt_is_shown_on_the_owning_thread():
    asked_on = []

    def prompt(text):
        asked_on.append(threading.current_thread())
        return text.upper()

    with Workers() as workers:
        future = workers.submit(lambda: workers.ask(prompt, "yes"))
        workers.wait([future])

    assert future.result() == "YES"
    assert asked_on == [threading.current_thread()]


def test_an_error_in_a_worker_comes_back_with_its_result():
    with Workers() as workers:
        future = workers.submit(lambda: 1 / 0)
        workers.wait([future])

    with pytest.raises(ZeroDivisionError):
        future.result()


def test_stopping_makes_a_workers_next_claude_call_stop_it(monkeypatch):
    called = []
    monkeypatch.setattr(ai, "client", lambda: called.append(1))
    go_on = threading.Event()

    def work():
        go_on.wait(5)
        return ai.ask(SimpleNamespace, "system", [])

    with Workers() as workers:
        future = workers.submit(work)
    go_on.set()

    with pytest.raises(KeyboardInterrupt):
        future.result(timeout=5)
    assert called == []


def test_stopping_a_task_stops_the_wait():
    browser.cancelled.set()
    try:
        with Workers() as workers:
            future = workers.submit(threading.Event().wait, 5)
            with pytest.raises(KeyboardInterrupt):
                workers.wait([future])
    finally:
        browser.cancelled.clear()


def test_workers_starting_together_share_one_claude_client(monkeypatch):
    # Each client refreshes an expired sign-in on its own: a second one would
    # spend the same single-use refresh token and fail
    import anthropic

    made = []

    def slow_client(**kwargs):
        time.sleep(0.05)
        made.append(kwargs)
        return SimpleNamespace()

    monkeypatch.setattr(anthropic, "Anthropic", slow_client)
    monkeypatch.setattr(ai, "_client", None)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    threads = [threading.Thread(target=ai.client) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(made) == 1
