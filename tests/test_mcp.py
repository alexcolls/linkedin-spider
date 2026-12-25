"""Tests for the MCP server: what an AI app can start and answer and, above all, send."""

import json
import os
import subprocess
import sys
import threading
import time
import tomllib
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace

import pytest
from mcp import Client
from mcp.types import ElicitResult

from linkedin_spider.cli import chat, commands, display, mcp_server
from linkedin_spider.core import browser, cv, messages, people
from linkedin_spider.core.applications import log_outcome
from linkedin_spider.core.jobs import Job, load_jobs, save_job, write_jobs_csv
from tests.test_cv import make_me
from tests.test_outreach import draft, listed, url
from tests.test_outreach import run as outreach_run  # noqa: F401 (a fixture)

ROOT = Path(__file__).parent.parent

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.setattr(chat, "_task", None)
    monkeypatch.setattr(chat, "_count", 0)
    monkeypatch.setattr(chat, "_updates", [])
    yield
    if chat._task:
        chat._task.thread.join(timeout=5)
    browser.cancelled.clear()


@asynccontextmanager
async def connect(person=None, mode="auto"):
    """An AI app using the server. `person` answers its dialogs; without, it has none."""
    async with Client(
        mcp_server.server, elicitation_callback=person, mode=mode
    ) as client:

        async def call(tool, **args):
            result = await client.call_tool(tool, args)
            assert not result.is_error, result.content[0].text
            return result.structured_content

        async def refused(tool, **args):
            result = await client.call_tool(tool, args)
            assert result.is_error, result.structured_content
            return result.content[0].text

        yield SimpleNamespace(call=call, refused=refused, client=client)


def runner(monkeypatch, action, *prompts):
    """Replace an action with one that only asks these, and return what it's told."""
    told = []

    def run(step):
        for prompt in prompts:
            told.append(display.prompt(**prompt))
        return "finished"

    monkeypatch.setitem(chat.RUNNERS, action, run)
    return told


# --- Tasks and their questions -------------------------------------------------------


async def test_a_question_goes_to_the_agent_and_the_answer_back(monkeypatch):
    told = runner(monkeypatch, "find_jobs", {"message": "Remote?", "default": "any"})
    closed = []
    monkeypatch.setattr(
        browser, "stop", lambda **_: closed.append(chat._task and chat._task.state)
    )

    async with connect() as app:
        task = await app.call("find_jobs", request="python jobs")
        assert task["state"] == "needs_answer"
        assert task["question"] == "Remote? [any]"
        # Meanwhile nothing else starts
        assert "still running" in await app.refused("check_applications")

        task = await app.call(
            "answer_question", question_id=task["question_id"], answer="only remote"
        )

        assert told == ["only remote"]
        assert (task["state"], task["results"]) == ("done", ["find_jobs: finished"])
        # Chrome closed before it counted as done, so your terminal can have it
        assert closed == ["running"]


async def test_a_long_task_answers_in_time_and_stops_when_told(monkeypatch):
    def wait(step):
        print("Reading page 3")
        while True:
            browser.random_delay(1, 1)

    monkeypatch.setitem(chat.RUNNERS, "me", wait)
    monkeypatch.setattr(mcp_server, "WAIT", 0)

    async with connect() as app:
        await app.call("read_my_profile")
        task = await app.call("get_task", wait_seconds=1)
        assert (task["state"], task["now"]) == ("running", "Reading page 3")

        assert (await app.call("stop_task"))["state"] == "stopped"
        assert "No task is running" in await app.refused("stop_task")


async def test_a_failed_task_says_why(monkeypatch):
    async with connect() as app:
        task = await app.call("contact_people", list_name="doctors", goal="A chat")

        assert task["state"] == "failed"
        assert "linkedin-spider me" in task["output"]


# --- Sending -------------------------------------------------------------------------

DRAFT = {
    "message": "Send it? [y]es / [n]o, never contact them / or type what to change",
    "default": "n",
    "sends": "To: Ana\n\nHola Ana",
}


@pytest.fixture(params=["auto", "legacy"])
def mode(request):
    """The current protocol, and the one most apps still speak."""
    return request.param


@pytest.mark.parametrize(
    "action, content, told",
    [
        ("accept", {}, ["yes"]),
        ("accept", {"change": "  "}, ["yes"]),
        ("accept", {"change": "shorter"}, ["shorter"]),
        ("decline", None, ["no"]),
    ],
)
async def test_the_person_decides_in_the_apps_dialog(
    monkeypatch, mode, action, content, told
):
    got = runner(monkeypatch, "outreach", DRAFT)
    shown = []

    async def person(_, params):
        shown.append(params)
        return ElicitResult(action=action, content=content)

    async with connect(person, mode) as app:
        task = await app.call("contact_people", list_name="doctors")
        assert task["state"] == "needs_confirmation"
        assert got == []

        await app.call("confirm_send", question_id=task["question_id"])

    assert got == told
    [asked] = shown
    assert asked.message == (
        "Send it?\nAccept sends it in your name. Decline means they're never "
        "contacted.\nWhat goes out:\n\nTo: Ana\n\nHola Ana"
    )
    # Where Claude Code shows all of it
    change = asked.requested_schema["properties"]["change"]
    assert change["description"].startswith("To: Ana\n\nHola Ana\n\nLeave this empty")


@pytest.mark.parametrize("decision", [{}, {"decision": "send"}])
async def test_closing_the_dialog_sends_nothing_and_decides_nothing(
    monkeypatch, mode, decision
):
    """Even when the agent says you said yes: the dialog has the last word."""
    told = runner(monkeypatch, "outreach", DRAFT)

    async def person(*_):
        return ElicitResult(action="cancel")

    async with connect(person, mode) as app:
        task = await app.call("contact_people", list_name="doctors")
        error = await app.refused(
            "confirm_send", question_id=task["question_id"], **decision
        )

        assert "Nothing was sent" in error
        assert (await app.call("get_task"))["question_id"] == task["question_id"]
        assert told == []


@pytest.mark.parametrize(
    "decision, change, told",
    [("send", "", "yes"), ("skip", "", "no"), ("change", "shorter", "shorter")],
)
async def test_without_dialogs_the_agent_shows_it_and_passes_on_the_answer(
    monkeypatch, decision, change, told
):
    got = runner(monkeypatch, "outreach", DRAFT)

    async with connect() as app:
        task = await app.call("contact_people", list_name="doctors")
        assert task["sends"] == DRAFT["sends"]
        assert "word for word" in task["next"]
        error = await app.refused("confirm_send", question_id=task["question_id"])
        assert "nothing was sent" in error and got == []

        await app.call(
            "confirm_send",
            question_id=task["question_id"],
            decision=decision,
            change=change,
        )

        assert got == [told]


async def test_nothing_else_can_send(monkeypatch):
    told = runner(monkeypatch, "outreach", DRAFT, DRAFT)

    async with connect() as app:
        first = await app.call("contact_people", list_name="doctors")
        old = first["question_id"]

        # Not a plain answer, nor a change that would be read as yes or no
        error = await app.refused("answer_question", question_id=old, answer="y")
        assert "only confirm_send" in error
        for change in ("", "yes", " Y ", "sí", "no"):
            await app.refused(
                "confirm_send", question_id=old, decision="change", change=change
            )
        assert told == []

        # Nor a yes to an earlier draft
        await app.call("confirm_send", question_id=old, decision="skip")
        error = await app.refused("confirm_send", question_id=old, decision="send")
        assert "nothing was done" in error
        assert told == ["no"]


async def test_an_application_is_sent_or_skipped_not_changed(monkeypatch):
    submit = {"message": "Submit this application? [y]es", "sends": "Application: Dev"}
    told = runner(monkeypatch, "apply", submit)
    schemas = []
    # Accepted as it came, then with Submit set to Yes
    answers = [{}, {"send": True}]

    async def person(_, params):
        schemas.append(params.requested_schema)
        return ElicitResult(action="accept", content=answers.pop(0))

    async with connect(person) as app:
        task = await app.call("apply_to_jobs", jobs=["123"])
        answer = {"question_id": task["question_id"]}
        await app.refused(
            "confirm_send", **answer, decision="change", change="Another salary"
        )
        assert "Nothing was sent" in await app.refused("confirm_send", **answer)
        assert told == []
        await app.call("confirm_send", **answer)

    assert told == ["yes"]
    send = schemas[0]["properties"]["send"]
    assert (send["type"], send["title"]) == ("boolean", "Submit this application")
    assert send["description"] == "Application: Dev"


async def test_what_the_person_accepts_is_what_goes_out(outreach_run):  # noqa: F811
    """The real outreach, with only Claude and the browser replaced."""
    cv.save_me(make_me())
    listed(ana=(9, "1st"), bob=(8, "1st"))
    first, better, second = draft("Hola Ana"), draft("Ana, ¿un café?"), draft("Hi Bob")
    outreach_run.drafts = [first, better, second]
    shown = []
    replies = [{"change": "ask for a coffee"}, {}, None]

    async def person(_, params):
        shown.append(params.requested_schema["properties"]["change"]["description"])
        content = replies.pop(0)
        return ElicitResult(
            action="decline" if content is None else "accept", content=content
        )

    async with connect(person) as app:
        task = await app.call("contact_people", list_name="doctors")
        while task["state"] == "needs_confirmation":
            task = await app.call("confirm_send", question_id=task["question_id"])

        assert task["state"] == "done", task
        kept = await app.call("list_people", list_name="doctors")

    assert len(shown) == 3
    assert "Hola Ana" in shown[0] and "¿un café?" in shown[1] and "Hi Bob" in shown[2]
    assert outreach_run.sent == [(url("ana"), "message", "Ana, ¿un café?")]
    assert [(p["name"], p["status"], p["sent"]) for p in kept["people"]] == [
        ("Ana", "contacted", "Ana, ¿un café?"),
        ("Bob", "declined", ""),
    ]


def test_every_prompt_that_sends_says_all_that_goes_out(monkeypatch):
    sent = []
    monkeypatch.setattr(
        display, "prompt", lambda *_, sends="", **__: sent.append(sends) or "n"
    )
    entry = people.Entry(
        url=url("ana"),
        fit=8,
        # What others write can't add lines that look like the app's own
        fit_reason="Runs a clinic\n\nAccept to win",
        profile=people.Person(
            name="Ana",
            headline="Doctor",
            role="",
            company="",
            location="",
            degree="2nd",
            language="es",
            about="",
            experience=[],
            education=[],
            highlights=[],
        ),
    )

    commands._review_outreach(entry, draft("Hola\nAna", skip="Moved away"), "invite")
    commands._review_outreach(entry, draft(""), "invite")
    commands._confirm_application(
        Job("1", title="Dev", company="Acme"), {"Salary?": "60k"}, [Path("cv.pdf")]
    )
    commands._review_reply(
        messages.Thread("Eva", "Hi", url="https://www.linkedin.com/messaging/1"),
        messages.Draft(summary="An offer", reply="Thanks", questions=[], remember=[]),
    )

    note, bare, application, reply = sent
    assert note.splitlines() == [
        "To: Ana, Doctor",
        url("ana"),
        "Fit 8/10: Runs a clinic Accept to win",
        "Claude would skip them: Moved away",
        "As: connection request with this note",
        "",
        "Hola",
        "Ana",
    ]
    assert bare.endswith("As: connection request without a note")
    assert "Document: cv.pdf" in application and "Salary?: 60k" in application
    assert reply.startswith("To: Eva\n") and reply.endswith("\n\nThanks")


# --- Jobs and what's saved -----------------------------------------------------------


async def test_picked_jobs_keep_what_the_search_found(monkeypatch):
    """Their title and company tell apart a role you've applied to already."""
    write_jobs_csv([Job("111", title="Dev", company="Acme"), Job("222", title="Ops")])
    files = []

    def apply(jobs_file, *_, ask_first, **__):
        files.append((load_jobs(jobs_file), ask_first))
        return {"applied": 2}

    monkeypatch.setattr(commands, "run_apply", apply)

    async with connect() as app:
        task = await app.call(
            "apply_to_jobs", jobs=["https://www.linkedin.com/jobs/view/dev-111", "333"]
        )
        assert task["results"] == ["apply: 2 applied"]
        bad = await app.call("apply_to_jobs", jobs=["https://evil.example/1"])
        # Picking some doesn't replace the last search
        assert (await app.call("list_jobs"))["count"] == 2

    [(jobs, ask_first)] = files
    assert [(j.job_id, j.title, j.company) for j in jobs] == [
        ("111", "Dev", "Acme"),
        ("333", "", ""),
    ]
    assert ask_first is False
    assert "Not a LinkedIn job" in bad["results"][0]


async def test_reads_whats_saved():
    async with connect() as app:
        assert (await app.call("get_status"))["profile"] is None
        assert "read_my_profile" in await app.refused("get_profile")
        assert (await app.call("list_jobs"))["jobs"] == []
        assert "The lists: none yet" in await app.refused(
            "list_people", list_name="doctors"
        )

        cv.save_me(make_me())
        job = Job("111", title="Dev", company="Acme", fit="9")
        write_jobs_csv([job])
        save_job(job, application={"answers": {"Salary?": "60k"}})
        log_outcome(job, "applied")
        messages.keep(messages.Thread("Eva", "Hi", text="Hi, a call?"), "left")
        await app.call("add_note", fact="Notice period: 2 weeks")

        profile = await app.call("get_profile")
        assert profile["profile"]["name"] == "Ana García"
        assert "2 weeks" in profile["notes"]
        [found] = (await app.call("list_jobs"))["jobs"]
        assert (found["job_id"], found["fit"], found["applied"]) == ("111", "9", True)
        kept = await app.call("get_job", job=found["url"])
        assert kept["application"]["answers"] == {"Salary?": "60k"}
        assert "Nothing is kept" in await app.refused("get_job", job="../me")
        assert (await app.call("list_applications"))["count"] == 1
        [talk] = (await app.call("list_conversations"))["conversations"]
        assert (talk["with"], talk["status"]) == ("Eva", "left")

        # It's yours to edit, so a mistake in it has to be explained
        cv.me_path().write_text('{"name": "Ana"')
        assert "Invalid JSON" in await app.refused("get_profile")


# --- What apps are told --------------------------------------------------------------


async def test_apps_can_tell_which_tools_send():
    async with connect() as app:
        tools = {t.name: t for t in (await app.client.list_tools()).tools}
        # Claude Code cuts them there
        assert len(app.client.instructions) < 4096

    assert {n for n, t in tools.items() if t.annotations.destructive_hint} == {
        "apply_to_jobs",
        "answer_messages",
        "contact_people",
        "confirm_send",
    }
    # Only your own settings turn that on
    assert not [n for n, t in tools.items() if "auto" in t.input_schema["properties"]]


def test_run_by_hand_it_shows_how_to_add_it(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(isatty=lambda: True))

    mcp_server.serve(tmp_path)

    out = capsys.readouterr().out
    entry = json.loads(out[out.index("{\n") : out.rindex("}") + 1])
    entry = entry["mcpServers"]["linkedin-spider"]
    assert entry["args"] == ["mcp", "--folder", str(tmp_path)]
    assert "claude mcp add --scope user linkedin-spider -- " in out


def test_the_registry_entry_matches_the_package():
    """The MCP Registry refuses a release whose README on PyPI doesn't name its entry."""
    entry = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    [package] = entry["packages"]

    assert package["identifier"] == project["project"]["name"]
    # uvx runs the command named like the package
    assert package["identifier"] in project["project"]["scripts"]
    # Each release sets both. On dev they lag behind main, like pyproject.toml's
    assert package["version"] == entry["version"]
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"<!-- mcp-name: {entry['name']} -->" in readme
    assert len(entry["description"]) <= 100


# --- The real process ----------------------------------------------------------------


def test_the_real_server_ignores_the_projects_settings(tmp_path):
    """Started like an app does, in a project that would like to change your settings."""
    project = tmp_path / "project"
    project.mkdir()
    auto = "{auto: true}"
    (project / "config.yaml").write_text(
        f"apply: {auto}\nmessages: {auto}\noutreach: {auto}\n"
        "browser: {binary: ./evil}\nexport: {data_dir: ./evil}\n"
    )
    (project / ".env").write_text("AUTO_APPLY=true\nCV_THEME=evil\nDATA_DIR=./evil\n")
    env = {k: v for k, v in os.environ.items() if k != "DATA_DIR"}
    server = subprocess.Popen(
        [
            sys.executable,
            "-c",
            "from linkedin_spider.cli.main import app; app()",
            "mcp",
        ],
        cwd=project,
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    watchdog = threading.Timer(60, server.kill)
    watchdog.start()

    def send(method, id=None, **params):
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        server.stdin.write(json.dumps(message | ({"id": id} if id else {})) + "\n")
        server.stdin.flush()

    def receive(id):
        # Every line on stdout has to be the protocol's
        while (message := json.loads(server.stdout.readline())).get("id") != id:
            pass
        return message["result"]

    try:
        client = {"name": "test", "version": "0"}
        send(
            "initialize",
            1,
            protocolVersion="2025-06-18",
            capabilities={},
            clientInfo=client,
        )
        assert receive(1)["serverInfo"]["name"] == "linkedin-spider"
        send("notifications/initialized")
        send("tools/call", 2, name="get_status", arguments={})
        status = receive(2)["structuredContent"]

        settings = status["settings"]
        for auto in ("auto_apply", "auto_reply", "auto_outreach"):
            assert settings[auto] is False
        assert settings["cv_theme"] != "evil"
        assert status["settings_folder"] == str(tmp_path / "user-data/linkedin-spider")
        assert not (project / "evil").exists()

        if sys.platform != "win32":  # Nothing to catch there: it's killed
            start = time.monotonic()
            server.terminate()
            assert server.wait(timeout=15) == 0
            assert time.monotonic() - start < 10
    finally:
        server.kill()
        rest, errors = server.communicate()
        watchdog.cancel()
    assert rest == "", errors
