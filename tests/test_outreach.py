"""
Tests for outreach: drafts, your say on each, the limits, and never contacting
anyone twice.
"""

import importlib
from datetime import date, datetime, timedelta
from unittest.mock import MagicMock

import pytest
from selenium.common.exceptions import StaleElementReferenceException

from tests.test_cv import make_me
from tests.test_people import person

outreach = importlib.import_module("linkedin_spider.core.outreach")
people = importlib.import_module("linkedin_spider.core.people")

Draft = outreach.Draft


def url(slug):
    return f"https://www.linkedin.com/in/{slug}"


def listed(name="doctors", goal="Feedback on my clinic app", **entries):
    """A list with these people read: slug=(fit, degree)."""
    kept = people.PeopleList(audience="Doctors", goal=goal)
    for slug, (fit, degree) in entries.items():
        kept.people[url(slug)] = people.Entry(
            url=url(slug),
            status="read",
            fit=fit,
            profile=person(slug.title(), degree),
        )
    people.save_list(name, kept)


def draft(text="Hola Ana, ¿15 minutos sobre tu clínica?", skip=""):
    return Draft(text=text, hook="Founded Clínica Sol", skip=skip)


@pytest.fixture
def run(monkeypatch):
    """
    Outreach with Claude, the browser and the profile pages replaced. Drafts
    come from `drafts`, your answers from `answers` (yes by default), and what
    goes out is recorded in `sent`.
    """
    state = MagicMock()
    state.drafts = []
    state.answers = []
    state.asked = []
    state.reviewed = []
    state.sent = []
    state.prepare_error = {}
    # A free account, known this month: no InMail is tried. Tests of InMail
    # delete the file, and set inmail for Premium.
    state.inmail = False
    outreach.create_private_file(outreach.inmail_limit_path()).write_text(
        date.today().isoformat()[:7]
    )

    def ask(schema, system, messages, effort="medium"):
        state.asked.append(messages[-1]["content"])
        messages.append({"role": "assistant", "content": "{}"})
        return state.drafts.pop(0) if state.drafts else draft()

    def review(entry, d, channel):
        state.reviewed.append((entry.url, d.text, channel))
        return state.answers.pop(0) if state.answers else "y"

    def prepare(profile_url, channel, text):
        error = state.prepare_error.pop(profile_url, None)
        if error:
            raise error
        if channel == "inmail" and not state.inmail:
            raise outreach.InMailLimit("LinkedIn says: Message Ana with Premium")
        return lambda: state.sent.append((profile_url, channel, text))

    browser = MagicMock()
    browser.login_linkedin.return_value = True
    monkeypatch.setattr(outreach, "browser", browser)
    monkeypatch.setattr(outreach.ai, "ask", ask)
    monkeypatch.setattr(outreach.ai, "client", lambda: None)
    monkeypatch.setattr(outreach, "prepare", prepare)
    # Your connections page: who accepted a request without a note
    state.connections = set()
    state.checked = 0

    def recent_connections():
        state.checked += 1
        return state.connections

    monkeypatch.setattr(outreach, "recent_connections", recent_connections)

    def go(name="doctors", goal="", min_fit=6, most=outreach.MAX_OUTREACH_PER_RUN):
        return outreach.reach_out(name, make_me(), review, goal, min_fit, most)

    state.go = go
    return state


def entry(slug, name="doctors"):
    return people.load_list(name).people[url(slug)]


class TestSending:
    def test_request_with_a_note_unless_connected(self, run):
        listed(ana=(9, "2nd"), bob=(8, "1st"))

        counts = run.go()

        assert counts == {"sent": 2, "declined": 0, "skipped": 0, "waiting": 0}
        assert run.sent == [
            (url("ana"), "invite", draft().text),
            (url("bob"), "message", draft().text),
        ]
        # Their message waits until they accept
        ana = entry("ana")
        assert ana.status == "invited"
        assert ana.invited and ana.note == draft().text
        assert ana.contacted is None

    def test_draft_gets_the_person_and_the_limit(self, run):
        listed(ana=(9, "2nd"))

        run.go()

        assert "Founded Clínica Sol" in run.asked[0]
        assert "at most 200 characters" in run.asked[0]

    def test_no_means_never_again(self, run):
        listed(ana=(9, "2nd"))
        run.answers = ["n"]

        assert run.go()["declined"] == 1
        assert run.sent == []
        assert entry("ana").status == "declined"

        run.go()
        assert len(run.reviewed) == 1

    def test_changes_are_redrafted_and_kept_for_later_drafts(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"))
        run.answers = ["more formal, use usted", "y", "y"]
        run.drafts = [draft("Hola Ana"), draft("Estimada Ana"), draft("Estimado Bob")]

        run.go()

        assert "more formal, use usted" in run.asked[1]
        assert run.sent[0][2] == "Estimada Ana"
        assert people.load_list("doctors").preferences == ["more formal, use usted"]
        # Bob's draft is asked with the preference
        assert "more formal, use usted" in run.asked[2]

    def test_goal_is_kept_and_needed(self, run):
        listed(goal="", ana=(9, "2nd"))

        with pytest.raises(ValueError, match="what you need"):
            run.go()

        run.go(goal="Pilot users for my app")
        assert people.load_list("doctors").goal == "Pilot users for my app"
        assert len(run.sent) == 1

    def test_poor_fits_and_unread_people_are_left_out(self, run):
        listed(ana=(9, "2nd"), bob=(4, "2nd"))
        kept = people.load_list("doctors")
        kept.people[url("cleo")] = people.Entry(url=url("cleo"), fit=10)
        people.save_list("doctors", kept)

        run.go()

        assert [s[0] for s in run.sent] == [url("ana")]


class TestLimits:
    def test_stops_at_the_limit_per_run(self, run):
        listed(**{f"p{i}": (9, "2nd") for i in range(12)})

        counts = run.go()

        assert counts["sent"] == outreach.MAX_OUTREACH_PER_RUN
        assert len(run.reviewed) == outreach.MAX_OUTREACH_PER_RUN

    def test_max_raises_the_limit_per_run(self, run):
        listed(**{f"p{i}": (9, "2nd") for i in range(12)})

        assert run.go(most=12)["sent"] == 12

    def test_declining_doesnt_use_up_the_limit(self, run):
        listed(**{f"p{i}": (9, "2nd") for i in range(12)})
        run.answers = ["n", "n"]

        assert run.go()["sent"] == outreach.MAX_OUTREACH_PER_RUN

    def test_contacted_from_another_list_is_left_out(self, run):
        listed(ana=(9, "2nd"))
        other = people.PeopleList(audience="Clinic owners")
        other.people[url("ana")] = people.Entry(url=url("ana"), status="contacted")
        people.save_list("clinic-owners", other)

        run.go()

        assert run.reviewed == []

    def test_too_long_drafts_are_shortened_or_skipped(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"))
        long = draft("x" * 201)
        run.drafts = [long, draft("short"), long, long, long]

        counts = run.go()

        assert "201 characters and the limit is 200" in run.asked[1]
        assert run.sent == [(url("ana"), "invite", "short")]
        assert counts["skipped"] == 1
        assert entry("bob").status == "read"
        assert "200 characters" in entry("bob").error

    def test_once_notes_are_used_up_requests_go_without_one(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"), cleo=(7, "1st"))
        run.prepare_error[url("ana")] = outreach.NoteLimit("LinkedIn says: Premium")

        counts = run.go()

        # Ana is asked again without a note; Bob's request needs no draft
        assert run.sent == [
            (url("bob"), "invite", ""),
            (url("cleo"), "message", draft().text),
            (url("ana"), "invite", ""),
        ]
        assert [r[1] for r in run.reviewed] == [draft().text, "", draft().text, ""]
        assert len(run.asked) == 2
        assert counts == {"sent": 3, "declined": 0, "skipped": 0, "waiting": 0}
        bob = entry("bob")
        assert bob.status == "invited"
        assert bob.invited and bob.contacted is None

    def test_no_to_a_request_without_a_note_is_never_again(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"))
        run.prepare_error[url("ana")] = outreach.NoteLimit("LinkedIn says: Premium")
        run.answers = ["y", "n", "later please"]

        counts = run.go()

        assert entry("bob").status == "declined"
        assert entry("ana").status == "read"
        assert counts == {"sent": 0, "declined": 1, "skipped": 1, "waiting": 0}

    def test_linkedins_request_limit_leaves_messages_going(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"), cleo=(7, "1st"))
        run.prepare_error[url("ana")] = outreach.InviteLimit("LinkedIn says: limit")

        counts = run.go()

        assert run.sent == [(url("cleo"), "message", draft().text)]
        assert [r[0] for r in run.reviewed] == [url("ana"), url("cleo")]
        assert counts == {"sent": 1, "declined": 0, "skipped": 2, "waiting": 0}
        assert entry("ana").status == "read"

    def test_requests_stop_at_the_weekly_limit_across_lists(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"), cleo=(7, "1st"))
        other = people.PeopleList(audience="Clinic owners")
        now = datetime.now()
        for i in range(outreach.MAX_INVITES_PER_WEEK):
            # One of them was more than a week ago
            days = 8 if i == 0 else 1
            other.people[url(f"x{i}")] = people.Entry(
                url=url(f"x{i}"),
                status="contacted",
                contacted=people.Contacted(
                    time=(now - timedelta(days=days)).isoformat(timespec="seconds"),
                    channel="invite",
                    text="",
                ),
            )
        people.save_list("clinic-owners", other)

        counts = run.go()

        assert run.sent == [
            (url("ana"), "invite", draft().text),
            (url("cleo"), "message", draft().text),
        ]
        assert counts == {"sent": 2, "declined": 0, "skipped": 1, "waiting": 0}
        assert outreach.invites_this_week() == outreach.MAX_INVITES_PER_WEEK


class TestInMail:
    @pytest.fixture(autouse=True)
    def untried(self, run):
        outreach.inmail_limit_path().unlink()

    def test_people_not_connected_get_inmail_with_premium(self, run):
        listed(ana=(9, "2nd"), bob=(8, "1st"))
        run.inmail = True

        run.go()

        assert run.sent == [
            (url("ana"), "inmail", draft().text),
            (url("bob"), "message", draft().text),
        ]
        assert "InMail" in run.asked[0] and "at most 400 characters" in run.asked[0]
        assert entry("ana").status == "contacted"
        assert entry("ana").contacted.channel == "inmail"

    def test_without_premium_requests_go_instead_and_not_again_this_month(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"))

        counts = run.go()

        # Ana is asked again, as a connection request
        assert run.sent == [
            (url("bob"), "invite", draft().text),
            (url("ana"), "invite", draft().text),
        ]
        assert counts["sent"] == 2
        listed("nurses", cleo=(9, "2nd"))
        run.asked.clear()
        run.go("nurses")

        assert run.sent[-1] == (url("cleo"), "invite", draft().text)
        assert not any("InMail" in asked for asked in run.asked)

    def test_no_message_button_asks_only_them_to_connect(self, run):
        listed(ana=(9, "2nd"), bob=(8, "2nd"))
        run.inmail = True
        run.prepare_error[url("ana")] = outreach.NoMessageButton("No Message button")

        run.go()

        assert run.sent == [
            (url("bob"), "inmail", draft().text),
            (url("ana"), "invite", draft().text),
        ]


class TestOnceTheyAccept:
    def invite(self, *slugs):
        kept = people.load_list("doctors")
        for slug in slugs:
            kept.people[url(slug)].status = "invited"
            kept.people[url(slug)].invited = "2026-12-01T10:00:00"
        people.save_list("doctors", kept)

    def test_who_accepted_gets_a_message_first(self, run):
        listed(ana=(7, "2nd"), bob=(8, "3rd"), cleo=(9, "2nd"))
        self.invite("ana", "bob")
        run.connections = {url("ana")}

        counts = run.go()

        assert run.sent == [
            (url("ana"), "message", draft().text),
            (url("cleo"), "invite", draft().text),
        ]
        assert "They accepted your connection request" in run.asked[0]
        assert "at most 400 characters" in run.asked[0]
        assert counts == {"sent": 2, "declined": 0, "skipped": 0, "waiting": 1}
        ana = entry("ana")
        assert ana.status == "contacted" and ana.contacted.channel == "message"
        # The request is still counted toward the week
        assert ana.invited == "2026-12-01T10:00:00"
        assert entry("bob").status == "invited"

    def test_a_note_is_followed_up_once_they_accept(self, run):
        listed(ana=(9, "2nd"))
        run.go()
        assert entry("ana").status == "invited"
        run.connections = {url("ana")}
        run.asked.clear()

        counts = run.go()

        assert run.sent[-1] == (url("ana"), "message", draft().text)
        assert f'with this note: "{draft().text}"' in run.asked[0]
        assert counts["sent"] == 1
        assert entry("ana").status == "contacted"

    def test_accepted_is_remembered_until_theyve_had_a_message(self, run):
        listed(ana=(7, "2nd"))
        self.invite("ana")
        run.connections = {url("ana")}
        run.answers = ["later please"]

        run.go()
        run.connections = set()
        run.go()

        assert run.sent == [(url("ana"), "message", draft().text)]
        # Asked about twice, the connections page opened only the first time
        assert len(run.reviewed) == 2
        assert run.checked == 1

    def test_waiting_people_are_checked_without_anyone_else_to_contact(self, run):
        listed(ana=(7, "2nd"))
        self.invite("ana")

        counts = run.go()

        assert run.checked == 1
        assert counts["waiting"] == 1
        assert run.reviewed == []

    def test_invited_people_are_left_out_of_other_lists(self, run):
        listed(ana=(7, "2nd"))
        self.invite("ana")
        listed("clinic-owners", ana=(9, "2nd"))

        run.go("clinic-owners")

        assert run.reviewed == []

    def test_requests_without_a_note_count_toward_the_week(self):
        listed(ana=(7, "2nd"))
        kept = people.load_list("doctors")
        kept.people[url("ana")].status = "invited"
        kept.people[url("ana")].invited = datetime.now().isoformat(timespec="seconds")
        people.save_list("doctors", kept)

        assert outreach.invites_this_week() == 1


class TestNeverTwice:
    def test_a_failed_send_still_counts_as_contacted(self, run, monkeypatch):
        listed(ana=(9, "2nd"))
        monkeypatch.setattr(
            outreach,
            "prepare",
            lambda *a: MagicMock(side_effect=RuntimeError("didn't show up")),
        )

        run.go()

        ana = entry("ana")
        assert ana.status == "invited"
        assert "Not confirmed" in ana.error

    def test_interrupted_at_the_click_counts_as_contacted(self, run, monkeypatch):
        listed(ana=(9, "2nd"))
        monkeypatch.setattr(
            outreach, "prepare", lambda *a: MagicMock(side_effect=KeyboardInterrupt)
        )

        with pytest.raises(KeyboardInterrupt):
            run.go()

        assert entry("ana").status == "invited"

    def test_nothing_sent_leaves_them_for_next_time(self, run):
        listed(ana=(9, "2nd"))
        run.prepare_error[url("ana")] = outreach.NotSent("No Connect button for Ana")

        assert run.go()["skipped"] == 1

        ana = entry("ana")
        assert ana.status == "read"
        assert ana.error == "No Connect button for Ana"

    def test_a_pending_invitation_counts_as_contacted(self, run):
        listed(ana=(9, "2nd"))
        run.prepare_error[url("ana")] = outreach.AlreadyContacted("pending")

        run.go()

        assert entry("ana").status == "contacted"
        assert run.sent == []

    def test_login_wall_stops(self, run):
        listed(ana=(9, "2nd"))
        run.prepare_error[url("ana")] = people.SessionBlocked("authwall")

        with pytest.raises(people.SessionBlocked):
            run.go()

        assert entry("ana").status == "read"


class Page:
    """A profile page: its name, the controls shown and the dialog's elements."""

    def __init__(self, monkeypatch, name="Ana García", controls=()):
        self.name = name
        self.controls = {label: MagicMock(name=label) for label in controls}
        self.elements = {}
        self.dialog = ""
        self.link = ""
        browser = MagicMock()
        browser.current_url = url("ana")
        browser.cancelled.wait.return_value = False
        browser.driver.execute_script.side_effect = self.script
        browser.driver.find_elements.side_effect = lambda by, s: self.elements.get(
            s, []
        )
        self.browser = browser
        monkeypatch.setattr(outreach, "browser", browser)

    def script(self, script, *args):
        if script == outreach.NAME_JS:
            return self.name
        if script == outreach.DIALOG_JS:
            return self.dialog
        if script == outreach.MESSAGE_LINK_JS:
            return self.link
        label, prefix, _ = args
        found = [
            e
            for name, e in self.controls.items()
            if (name.startswith(label) if prefix else name == label)
        ]
        return found[0] if len(found) == 1 else None

    def element(self, selector, maxlength=None):
        element = MagicMock(name=selector)
        element.get_attribute.return_value = maxlength
        self.elements[selector] = [element]
        return element


class TestOnTheProfile:
    def test_recent_connections_are_their_profiles(self, monkeypatch):
        browser = MagicMock()
        browser.current_url = outreach.CONNECTIONS
        browser.driver.execute_script.return_value = [
            "https://es.linkedin.com/in/ana/",
            "https://www.linkedin.com/in/ana?miniProfileUrn=x",
            "https://www.linkedin.com/company/clinica-sol",
            "https://evil.example/in/bob",
        ]
        monkeypatch.setattr(outreach, "browser", browser)

        assert outreach.recent_connections() == {url("ana")}
        browser.get.assert_called_once_with(outreach.CONNECTIONS)

    def test_message_waits_for_the_last_click(self, monkeypatch):
        page = Page(monkeypatch, controls=["Message Ana García"])
        page.element(outreach.COMPOSE_BOX)
        send_reply = MagicMock()
        monkeypatch.setattr(outreach, "send_reply", send_reply)

        send = outreach.prepare(url("ana"), "message", "Hola")

        page.controls["Message Ana García"].click.assert_called_once()
        send_reply.assert_not_called()
        send()
        send_reply.assert_called_once_with("Hola")

    def test_a_message_link_opens_the_compose_page(self, monkeypatch):
        page = Page(monkeypatch, controls=["Message"])
        page.link = "https://www.linkedin.com/messaging/compose/?recipient=ana"
        page.element(outreach.COMPOSE_BOX)

        outreach.prepare(url("ana"), "message", "Hola")

        page.browser.get.assert_called_with(page.link)
        page.controls["Message"].click.assert_not_called()

    def test_premium_offered_instead_of_a_message_box_is_no_inmail(self, monkeypatch):
        page = Page(monkeypatch, controls=["Message"])
        page.dialog = "Message Ana with Premium. Try Premium for €0"

        with pytest.raises(outreach.InMailLimit):
            outreach.prepare(url("ana"), "inmail", "Hola")

    def test_no_message_button_for_inmail(self, monkeypatch):
        Page(monkeypatch, controls=["Invite Ana García to connect"])

        with pytest.raises(outreach.NoMessageButton):
            outreach.prepare(url("ana"), "inmail", "Hola")

    def test_a_button_redrawn_as_its_clicked_is_found_again(self, monkeypatch):
        page = Page(monkeypatch, controls=["Message Ana García"])
        page.element(outreach.COMPOSE_BOX)
        page.controls["Message Ana García"].click.side_effect = [
            StaleElementReferenceException(),
            None,
        ]

        outreach.prepare(url("ana"), "message", "Hola")

        assert page.controls["Message Ana García"].click.call_count == 2

    def test_a_message_button_named_only_by_its_text(self, monkeypatch):
        page = Page(monkeypatch, controls=["Message", "Message with Premium"])
        page.element(outreach.COMPOSE_BOX)

        outreach.prepare(url("ana"), "message", "Hola")

        page.controls["Message"].click.assert_called_once()
        page.controls["Message with Premium"].click.assert_not_called()

    def test_request_with_a_note_from_the_more_menu(self, monkeypatch):
        page = Page(monkeypatch, controls=["More"])
        connect = MagicMock(name="connect")
        page.controls["More"].click.side_effect = lambda: page.controls.update(
            {"Invite Ana García to connect": connect}
        )
        add_note = page.element(outreach.ADD_NOTE)
        box = page.element(outreach.NOTE_BOX, maxlength="200")
        button = page.element(outreach.SEND_INVITE)

        send = outreach.prepare(url("ana"), "invite", "Hola Ana")

        connect.click.assert_called_once()
        add_note.click.assert_called_once()
        box.send_keys.assert_called_once_with("Hola Ana")
        button.click.assert_not_called()
        send()
        button.click.assert_called_once()

    def test_no_box_for_a_note_means_notes_are_used_up(self, monkeypatch):
        page = Page(monkeypatch, controls=["Invite Ana García to connect"])
        page.element(outreach.ADD_NOTE)
        page.dialog = "You've used all your personalized invitations. Try Premium"

        with pytest.raises(outreach.NoteLimit):
            outreach.prepare(url("ana"), "invite", "Hola")

    def test_no_dialog_is_linkedins_weekly_limit(self, monkeypatch):
        Page(
            monkeypatch, controls=["Invite Ana García to connect"]
        ).dialog = "You've reached the weekly invitation limit"

        with pytest.raises(outreach.InviteLimit):
            outreach.prepare(url("ana"), "invite", "")

    def test_request_without_a_note(self, monkeypatch):
        page = Page(monkeypatch, controls=["Invite Ana García to connect"])
        add_note = page.element(outreach.ADD_NOTE)
        button = page.element(outreach.SEND_WITHOUT_NOTE)

        send = outreach.prepare(url("ana"), "invite", "")

        page.controls["Invite Ana García to connect"].click.assert_called_once()
        add_note.click.assert_not_called()
        button.click.assert_not_called()
        send()
        button.click.assert_called_once()

    def test_note_longer_than_the_box_takes_is_not_typed(self, monkeypatch):
        page = Page(monkeypatch, controls=["Invite Ana García to connect"])
        page.element(outreach.ADD_NOTE)
        box = page.element(outreach.NOTE_BOX, maxlength="100")

        with pytest.raises(outreach.NotSent, match="100 characters"):
            outreach.prepare(url("ana"), "invite", "x" * 150)

        box.send_keys.assert_not_called()

    def test_pending_invitation(self, monkeypatch):
        Page(
            monkeypatch,
            controls=["Pending, click to withdraw invitation sent to Ana García"],
        )

        with pytest.raises(outreach.AlreadyContacted):
            outreach.prepare(url("ana"), "invite", "Hola")

    def test_someone_elses_button_is_never_clicked(self, monkeypatch):
        page = Page(
            monkeypatch, name="Ana García", controls=["Invite Bob Smith to connect"]
        )

        with pytest.raises(outreach.NotSent):
            outreach.prepare(url("ana"), "invite", "Hola")

        page.controls["Invite Bob Smith to connect"].click.assert_not_called()

    def test_login_wall_raises(self, monkeypatch):
        page = Page(monkeypatch)
        page.browser.current_url = "https://www.linkedin.com/authwall"

        with pytest.raises(people.SessionBlocked):
            outreach.prepare(url("ana"), "message", "Hola")
