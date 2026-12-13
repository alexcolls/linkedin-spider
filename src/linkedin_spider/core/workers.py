"""Write documents on a few threads while this one keeps the browser and the prompts."""

import queue
import threading
from concurrent.futures import Future
from typing import Any, Callable, Iterable, Tuple

from linkedin_spider import ai
from linkedin_spider.core.browser import browser

# Documents Claude writes at once. LinkedIn isn't involved: the browser stays on
# the thread that owns the workers, at its usual pace.
CV_WORKERS = 3

Ask = Tuple[Callable[..., Any], Tuple[Any, ...], "Future[Any]"]


class Workers:
    """
    Runs work on daemon threads, a few at a time.

    A worker never prompts you itself: `ask` hands the prompt to the thread that
    owns the workers, which shows it in `serve` or `wait`. Prompts come one at a
    time, from the same thread as always.
    """

    def __init__(self, count: int = CV_WORKERS):
        self._owner = threading.current_thread()
        self._slots = threading.Semaphore(count)
        self._stop = threading.Event()
        self._asks: "queue.Queue[Ask]" = queue.Queue()

    def __enter__(self) -> "Workers":
        return self

    def __exit__(self, *exc: Any) -> None:
        # ponytail: a Claude call already under way finishes in the background and
        # its result is dropped; the worker stops at its next call
        self._stop.set()
        while True:
            try:
                _, _, answer = self._asks.get_nowait()
            except queue.Empty:
                return
            answer.set_exception(KeyboardInterrupt())

    def submit(self, fn: Callable[..., Any], *args: Any) -> "Future[Any]":
        """Run fn(*args) on a worker as soon as one is free."""
        future: "Future[Any]" = Future()

        def run() -> None:
            ai.stop_with(self._stop)
            with self._slots:
                if self._stop.is_set():
                    future.set_exception(KeyboardInterrupt())
                    return
                try:
                    future.set_result(fn(*args))
                except BaseException as e:
                    future.set_exception(e)

        # Named after the owner, so the chat sends their output to the task's log
        name = f"{self._owner.name}_worker"
        threading.Thread(target=run, name=name, daemon=True).start()
        return future

    def ask(self, fn: Callable[..., Any], *args: Any) -> Any:
        """From a worker: run fn (a prompt) on the owning thread and wait for it."""
        if threading.current_thread() is self._owner:
            return fn(*args)
        answer: "Future[Any]" = Future()
        self._asks.put((fn, args, answer))
        while True:
            if self._stop.is_set() and not answer.done():
                raise KeyboardInterrupt
            try:
                return answer.result(timeout=0.5)
            except TimeoutError:
                continue

    def _answer(self, item: Ask) -> None:
        fn, args, answer = item
        try:
            answer.set_result(fn(*args))
        except BaseException as e:
            answer.set_exception(e)
            if not isinstance(e, Exception):
                raise  # Ctrl+C at a prompt stops everything

    def serve(self) -> None:
        """Show the prompts workers are waiting on, without waiting for more."""
        while True:
            try:
                item = self._asks.get_nowait()
            except queue.Empty:
                return
            self._answer(item)

    def wait(self, futures: Iterable["Future[Any]"]) -> None:
        """Show workers' prompts until every future is done."""
        pending = list(futures)
        while any(not f.done() for f in pending):
            if browser.cancelled.is_set():
                raise KeyboardInterrupt
            try:
                item = self._asks.get(timeout=0.2)
            except queue.Empty:
                continue
            self._answer(item)
