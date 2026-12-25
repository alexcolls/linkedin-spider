"""CLI commands for LinkedIn Spider."""

import os
import shlex
import shutil
import subprocess
import sys
import webbrowser
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import typer
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from linkedin_spider import ai
from linkedin_spider.cli import display
from linkedin_spider.core import browser, messages, outreach, people, questions
from linkedin_spider.core.applications import (
    applications,
    applied_job_ids,
    check_statuses,
)
from linkedin_spider.core.apply import MAX_APPLICATIONS_PER_RUN, apply_to_jobs
from linkedin_spider.core.cv import (
    NOTES_TEMPLATE,
    CVError,
    Me,
    TailoredCV,
    build_cover_letter,
    build_cv,
    capture_me,
    capture_photo,
    find_cover_letter,
    find_cv,
    load_me,
    notes_path,
    preferences_path,
    save_me,
    write_docx,
)
from linkedin_spider.core.jobs import (
    Job,
    Question,
    fetch_job,
    load_jobs,
    plan_search,
    posting_saved,
    rank_jobs,
    search_jobs,
    write_jobs_csv,
)
from linkedin_spider.core.profile_parser import SessionBlocked
from linkedin_spider.core.workers import Workers
from linkedin_spider.utils import config, logger
from linkedin_spider.utils.export import create_private_file, load_urls

# --- Lists of people and outreach ------------------------------------------------

STATUS_COLORS = {
    "found": "dim",
    "read": "cyan",
    "invited": "blue",
    "contacted": "green",
    "declined": "yellow",
    "failed": "red",
}


def run_search_people(
    name: str,
    audience: str = "",
    max_pages: Optional[int] = None,
    urls_file: Optional[Path] = None,
    confirm: bool = True,
) -> List[people.Entry]:
    """Find people for a list through Google (or add them from a file of URLs)."""
    path = people.list_path(name)
    if urls_file:
        new = people.add_urls(name, load_urls(urls_file), audience)
        display.success(f"Added {len(new)} new people to {path}")
    else:

        def check(plan: people.Queries) -> bool:
            lines = [f"[bold]{escape(plan.summary)}[/bold]", ""]
            lines += [f"🔍 {escape(query)}" for query in plan.queries]
            display.console.print(
                Panel("\n".join(lines), title="Google searches", border_style="cyan")
            )
            accepted.append(
                not confirm or display.confirm("Search with these?", default=True)
            )
            return accepted[-1]

        accepted: List[bool] = []
        new = people.search_people(name, audience, check, max_pages)
        if not accepted[-1]:
            display.info(
                f"Nothing searched. Run `linkedin-spider search {path.stem}` for new "
                "searches, or add a new description of who you're looking for."
            )
            return new
        likely = sum((e.fit or 0) >= 5 for e in new)
        display.success(
            f"Found {len(new)} new people, {likely} of them likely matches. "
            f"The list is {path}"
        )
    if new:
        display.info(f"Next, read their profiles: linkedin-spider scrape {path.stem}")
    return new


def run_scrape_people(
    name: str, max_profiles: int = 50, min_fit: int = 5
) -> Dict[str, int]:
    """Read the profiles a list has found, best fit first."""
    counts = people.scrape_people(name, max_profiles, min_fit)
    left = len(people.to_read(people.load_list(name), min_fit))
    display.success(
        f"Read {counts['read']} profiles ({counts['failed']} failed), {left} left "
        f"to read. The list is {people.list_path(name)}"
    )
    if counts["read"]:
        display.info(
            f"See it with `linkedin-spider people {people.list_name(name)}`, and "
            f"write to them with `linkedin-spider outreach {people.list_name(name)}`"
        )
    return counts


def _line(text: str) -> str:
    """Text other people wrote, on one line: it can't pass for more of a confirmation."""
    return " ".join(text.split())


def _review_outreach(
    entry: people.Entry, draft: outreach.Draft, channel: people.Channel
) -> str:
    """Show a drafted message, or a request without a note, and ask whether to send it."""
    person = entry.profile
    assert person is not None
    lines = [
        f"[dim]{display.cell(person.headline or person.role, 100)}[/dim]",
        f"[dim]Fit {entry.fit}/10: {display.cell(entry.fit_reason, 100)}[/dim]",
    ]
    sends = [
        f"To: {_line(person.name)}, {_line(person.headline or person.role)}",
        entry.url,
    ]
    if entry.fit is not None:
        sends.append(f"Fit {entry.fit}/10: {_line(entry.fit_reason)}")
    if not draft.text:
        display.console.print(
            Panel(
                "\n".join(lines),
                title=f"[bold]{escape(person.name)}[/bold] · connection request "
                "without a note (this month's notes are used up)",
                subtitle=escape(entry.url),
                border_style="yellow",
            )
        )
        return display.prompt(
            "Connect? [y]es / [n]o, never contact them",
            default="n",
            sends="\n".join([*sends, "As: connection request without a note"]),
        )

    how = {
        "message": "message",
        "inmail": "InMail (you aren't connected)",
        "invite": "connection request with this note",
    }[channel]
    lines.append(f"[dim]Uses: {display.cell(draft.hook, 100)}[/dim]")
    if draft.skip:
        lines.append(f"[yellow]Claude would skip them: {escape(draft.skip)}[/yellow]")
        sends.append(f"Claude would skip them: {_line(draft.skip)}")
    lines += ["", escape(draft.text)]
    sends += [f"As: {how}", "", draft.text]
    display.console.print(
        Panel(
            "\n".join(lines),
            title=f"[bold]{escape(person.name)}[/bold] · {how}",
            subtitle=f"{len(draft.text)} characters · {escape(entry.url)}",
            border_style="yellow",
        )
    )
    return display.prompt(
        "Send it? [y]es / [n]o, never contact them / or type what to change",
        default="n",
        sends="\n".join(sends),
    )


def _auto_review(
    entry: people.Entry, draft: outreach.Draft, channel: people.Channel
) -> str:
    """Automatic mode: send every draft, unless Claude would skip that person."""
    if draft.skip:
        who = entry.profile.name if entry.profile else entry.url
        logger.info(f"Not contacting {who}: {draft.skip}")
        return "no"
    return "yes"


def run_outreach(
    name: str,
    goal: str = "",
    min_fit: int = 6,
    most: int = outreach.MAX_OUTREACH_PER_RUN,
    auto: Optional[bool] = None,
) -> Dict[str, int]:
    """Write to the people in a list, one draft at a time for you to send."""
    me = _require_me()
    auto = config.auto_outreach if auto is None else auto
    shown = "without showing you" if auto else "and you see each one first"
    display.warning(
        "⚠️  This sends real messages, InMail and connection requests from your "
        f"LinkedIn account, {shown}: up to {most} this run and "
        f"{outreach.MAX_INVITES_PER_WEEK} connection requests a week."
    )
    review = _auto_review if auto else _review_outreach
    counts = outreach.reach_out(name, me, review, goal, min_fit, most)
    display.success(
        f"{counts['sent']} sent, {counts['declined']} you declined, "
        f"{counts['skipped']} left for later"
    )
    if counts.get("waiting"):
        display.info(
            f"{counts['waiting']} asked to connect haven't accepted yet. Run "
            "outreach again later: they get a message once they do."
        )
    display.info(
        f"Who was contacted, and what they were sent, is kept in "
        f"{people.list_path(name)}"
    )
    return counts


def run_campaign(
    kind: str,
    request: str = "",
    auto: Optional[bool] = None,
    most: int = outreach.MAX_OUTREACH_PER_RUN,
    list_name: Optional[str] = None,
    yes: bool = False,
) -> Dict[str, int]:
    """
    Find investors or clients and write to them: Claude asks what it needs to
    know, then the list is searched, read and contacted. Run again, it carries on:
    people who accepted get their message, and the next ones are contacted.
    """
    me = _require_me()
    auto = config.auto_outreach if auto is None else auto
    name = list_name or kind
    kept = people.load_list(name)
    if request.strip() or not (kept.audience and kept.goal):
        brief = people.plan_campaign(kind, request, me, ask_user)
        lines = [
            f"[bold]{escape(brief.summary)}[/bold]",
            "",
            f"[dim]Who:[/dim] {escape(brief.audience)}",
            f"[dim]What you ask them:[/dim] {escape(brief.goal)}",
        ]
        display.console.print(
            Panel("\n".join(lines), title=f"{kind}: {name}", border_style="cyan")
        )
        if not yes and not display.confirm("Look for them like this?", default=True):
            display.info("Nothing done. Run it again with more details.")
            return {}
        kept.audience, kept.goal = brief.audience, brief.goal
        people.save_list(name, kept)

    # Search only when the people found so far are running out
    left = len(outreach.to_contact(kept, 6))
    if left + len(people.to_read(kept, 5)) < most:
        run_search_people(name, kept.audience, confirm=not (auto or yes))
    if left < most:
        run_scrape_people(name, max_profiles=(most - left) * 2)

    counts = run_outreach(name, most=most, auto=auto)
    # cron starts in your home folder, with a short PATH and no screen for Chrome:
    # run it from here, where config.yaml and .env are read, by its full path
    command = shutil.which("linkedin-spider") or "linkedin-spider"
    again = (
        f"0 10 * * * cd {shlex.quote(str(Path.cwd()))} && "
        f"{shlex.quote(command)} {kind} --auto"
        + (f" --list {people.list_name(name)}" if list_name else "")
    )
    display.info(
        "Run it again tomorrow: whoever accepted gets their message, and the next "
        f"people are contacted. Every day at 10, with cron: {again}"
        + ("" if config.headless else " (and browser: headless: true in config.yaml)")
    )
    return counts


def run_people(name: Optional[str] = None) -> List[str]:
    """Show your lists, or the people in one."""
    if not name:
        names = people.list_names()
        if not names:
            display.info('No lists yet. Start one: linkedin-spider search doctors "…"')
            return names
        table = Table(title=f"Lists ({len(names)}) in {people.people_dir()}")
        table.add_column("List", style="cyan")
        table.add_column("Who", style="white")
        table.add_column("People", justify="right")
        table.add_column("Read", justify="right")
        table.add_column("Contacted", justify="right", style="green")
        for list_name in names:
            kept = people.load_list(list_name)
            statuses = Counter(e.status for e in kept.people.values())
            table.add_row(
                escape(list_name),
                display.cell(kept.audience, 60),
                str(len(kept.people)),
                str(len(kept.people) - statuses["found"] - statuses["failed"]),
                str(statuses["contacted"] + statuses["invited"]),
            )
        display.console.print(table)
        return names

    kept = people.load_list(name)
    if not kept.people:
        display.info(f"Nobody in {people.list_name(name)} yet")
        return []
    entries = sorted(
        kept.people.values(), key=lambda e: (e.fit or 0, e.status), reverse=True
    )
    table = Table(title=f"{people.list_name(name)}: {display.cell(kept.audience, 80)}")
    table.add_column("Fit", justify="right", style="bold")
    table.add_column("Name", style="cyan")
    table.add_column("Role", style="white")
    table.add_column("Company", style="green")
    table.add_column("Location", style="magenta")
    table.add_column("Status")
    for entry in entries:
        person = entry.profile
        color = STATUS_COLORS.get(entry.status, "")
        table.add_row(
            "" if entry.fit is None else str(entry.fit),
            # Unread: Google's result, which starts "Name - Headline"
            display.cell(
                person.name if person else entry.result.split(" - ")[0] or entry.url,
                40,
            ),
            display.cell(person.role if person else ""),
            display.cell(person.company if person else "", 30),
            display.cell(person.location if person else "", 30),
            f"[{color}]{entry.status}[/{color}]",
        )
    display.console.print(table)
    display.info(f"Everything kept about them is in {people.list_path(name)}")
    return [entry.url for entry in entries]


def _pick_list(question: str = "List name (e.g. doctors)") -> str:
    names = people.list_names()
    return display.prompt(question, default=names[0] if names else None)


def search_profiles_command():
    """Menu: find people for a list."""
    display.console.print("\n[bold cyan]🔍 Find People[/bold cyan]\n")

    def action():
        name = _pick_list()
        kept = people.load_list(name) if name else None
        audience = display.prompt(
            "Who are you looking for?", default=kept.audience if kept else None
        )
        pages = display.prompt(
            "Google result pages per search", default=str(config.max_search_pages)
        )
        run_search_people(name, audience, int(pages) if pages.isdigit() else None)

    run_safely(action)
    display.prompt("\nPress Enter to continue")


def scrape_profiles_command():
    """Menu: read the profiles a list has found."""
    display.console.print("\n[bold cyan]📊 Read Their Profiles[/bold cyan]\n")
    name = _pick_list()
    if name:
        run_safely(lambda: run_scrape_people(name))
    display.prompt("\nPress Enter to continue")


def outreach_command():
    """Menu: write to the people in a list."""
    display.console.print("\n[bold cyan]✉️  Outreach[/bold cyan]\n")

    def action():
        name = _pick_list()
        goal = display.prompt(
            "What do you need from them?",
            default=people.load_list(name).goal or None,
        )
        run_outreach(name, goal)

    run_safely(action)
    display.prompt("\nPress Enter to continue")


def view_lists_command():
    """Menu: your lists, and the people in one."""
    display.console.print("\n[bold cyan]📁 Your Lists[/bold cyan]\n")
    if run_safely(run_people) and people.list_names():
        name = display.prompt("Show a list (Enter to go back)", default="")
        if name:
            run_safely(lambda: run_people(name))
    display.prompt("\nPress Enter to continue")


def configure_settings_command():
    """Handle configure settings command."""
    display.console.print("\n[bold cyan]⚙️  Configure Settings[/bold cyan]\n")

    display.info("Current configuration:")
    display.console.print(f"  • Min Delay: {config.min_delay}s")
    display.console.print(f"  • Max Delay: {config.max_delay}s")
    display.console.print(f"  • Max Search Pages: {config.max_search_pages}")
    display.console.print(f"  • Headless: {config.headless}")
    display.console.print(f"  • VPN Enabled: {config.vpn_enabled}")
    display.console.print(f"  • Data Directory: {config.data_dir}")
    display.console.print(f"  • AI Model: {config.ai_model}")

    display.console.print(
        "\n[dim]To change settings, edit config.yaml and .env in this folder "
        "(`linkedin-spider init` writes both). `linkedin-spider doctor` checks "
        "your setup.[/dim]"
    )
    display.prompt("\nPress Enter to continue")


def help_command():
    """Handle help command."""
    display.show_help()
    display.prompt("\nPress Enter to continue")


# --- Job hunter ---------------------------------------------------------------------


def run_safely(action: Callable[[], Any]) -> bool:
    """Run a job-hunter action, reporting failures instead of crashing the menu."""
    try:
        action()
        return True
    except ai.AIError as e:
        display.error(str(e))
    except SessionBlocked as e:
        display.error(f"LinkedIn stopped the session ({e}). Check the browser window.")
    except (CVError, ValueError, FileNotFoundError) as e:
        display.error(str(e))
    except KeyboardInterrupt:
        # Ctrl+C also kills chromedriver, so don't let the next action reuse it
        browser.stop()
        display.warning("Interrupted")
    except Exception as e:
        logger.error(f"Failed: {e}", exc_info=True)
        display.error(f"Failed: {e}")
    return False


def ask_user(questions: List[Question]) -> List[str]:
    """Show questions one by one, like a chat, and collect an answer to each."""
    answers = []
    for q in questions:
        display.console.print(f"\n[bold cyan]?[/bold cyan] {escape(q.question)}")
        for i, option in enumerate(q.options, 1):
            display.console.print(f"  [cyan]{i}.[/cyan] {escape(option)}")

        hint = "Pick a number, or type your own answer" if q.options else "Answer"
        reply = display.prompt(hint)
        if reply.isdigit() and 1 <= int(reply) <= len(q.options):
            reply = q.options[int(reply) - 1]
        answers.append(reply)
    return answers


def show_jobs_table(jobs: List[Job], max_rows: int = 20):
    ranked = any(job.fit for job in jobs)
    table = Table(title=f"Jobs ({len(jobs)} total)")
    table.add_column("#", style="dim", width=4)
    if ranked:
        table.add_column("Fit", justify="right", style="bold")
    table.add_column("Title", style="cyan")
    table.add_column("Company", style="green")
    table.add_column("Location", style="magenta")
    table.add_column("Posted", style="dim")
    for i, job in enumerate(jobs[:max_rows], 1):
        fit = [escape(job.fit)] if ranked else []
        table.add_row(
            str(i),
            *fit,
            escape(job.title),
            escape(job.company),
            escape(job.location),
            escape(job.posted),
        )
    display.console.print(table)


def latest_jobs_file() -> Optional[Path]:
    files = sorted(config.data_dir.glob("jobs_*.csv"), key=lambda p: p.stat().st_mtime)
    return files[-1] if files else None


def run_find_jobs(
    request: str,
    max_results: Optional[int] = None,
    output: str = "jobs",
    rank: bool = True,
    min_fit: int = 4,
    confirm: bool = True,
) -> Optional[Path]:
    """Plan a search with Claude, run it, rank the results and save them as CSV."""
    plan = plan_search(request, ask_user)
    if max_results:
        plan.max_results = max_results

    filters = [
        ("Workplace", ", ".join(plan.workplace)),
        ("Experience", ", ".join(plan.experience)),
        ("Job type", ", ".join(plan.job_types)),
        (
            "Posted",
            f"last {plan.posted_within_days} days" if plan.posted_within_days else "",
        ),
        ("Easy Apply only", "yes" if plan.easy_apply_only else ""),
        ("Max results", str(plan.max_results)),
    ]
    lines = [f"[bold]{escape(plan.summary)}[/bold]", ""]
    lines += [
        f"🔍 {escape(s.keywords)}"
        + (f"  📍 {escape(s.location)}" if s.location else "")
        for s in plan.searches
    ]
    lines += [f"[dim]{name}:[/dim] {escape(value)}" for name, value in filters if value]
    display.console.print(
        Panel("\n".join(lines), title="Search plan", border_style="cyan")
    )

    if confirm and not display.confirm("Search with this plan?", default=True):
        return None

    jobs = search_jobs(plan)
    done = applied_job_ids()
    if any(job.job_id in done for job in jobs):
        display.info(
            f"Left out {sum(job.job_id in done for job in jobs)} jobs you applied to"
        )
        jobs = [job for job in jobs if job.job_id not in done]
    if not jobs:
        display.warning("No jobs found")
        return None

    if rank:
        me = load_me()
        jobs = rank_jobs(
            f"{request}\n\nAs clarified: {plan.summary}",
            jobs,
            me.model_dump_json() if me else "",
        )
        kept = [job for job in jobs if int(job.fit or 0) >= min_fit]
        if len(kept) < len(jobs):
            display.info(
                f"Dropped {len(jobs) - len(kept)} jobs that fit less than {min_fit}/10"
            )
        jobs = kept
        if not jobs:
            display.warning(
                "No job fits well enough. Try --min-fit 0 or a broader request"
            )
            return None

    show_jobs_table(jobs)
    path = write_jobs_csv(jobs, output)
    display.success(f"Saved {len(jobs)} jobs to {path}")
    return path


def run_capture_me(profile_url: Optional[str] = None, refresh: bool = False) -> Me:
    """Capture your profile once; later runs reuse data/me.json."""
    me = load_me()
    if me and not refresh:
        display.info(
            "Using your saved profile (data/me.json). Use --refresh to re-read it."
        )
        return me

    display.info("Reading your LinkedIn profile. This takes a few minutes, once.")
    me = capture_me(profile_url)

    # Contact details aren't on the profile pages
    display.console.print("\n[bold]Contact details for your CVs[/bold] (Enter to skip)")
    me.contact.email = me.contact.email or display.prompt("Email")
    me.contact.phone = me.contact.phone or display.prompt("Phone")
    links = display.prompt(
        "Links to print, comma separated", default=", ".join(me.contact.links) or None
    )
    me.contact.links = [link.strip() for link in links.split(",") if link.strip()]

    path = save_me(me)
    display.success(
        f"Saved your profile to {path}: {len(me.experience)} roles, "
        f"{len(me.education)} education entries, {len(me.skills)} skills"
    )
    display.warning("Review and edit it: every CV and form answer is built from it.")
    display.info(
        "Add what LinkedIn doesn't show (achievements, numbers, notice period, "
        "salary expectations) with `linkedin-spider notes`."
    )
    return me


def run_capture_photo(profile_url: Optional[str] = None) -> Optional[Path]:
    """Save your LinkedIn profile photo for your CVs."""
    path = capture_photo(profile_url)
    if path:
        display.success(f"Saved your profile photo to {path}")
    else:
        display.warning("No profile photo found. You can put one at data/photo.jpg")
    return path


def _require_me() -> Me:
    me = load_me()
    if me is None:
        raise CVError(
            "No profile yet. Run: linkedin-spider me <your LinkedIn profile URL>"
        )
    return me


def _jobs_from(path: Optional[Path]) -> List[Job]:
    path = path or latest_jobs_file()
    if path is None:
        raise FileNotFoundError(
            "No jobs file. Run `linkedin-spider jobs` or pass --jobs"
        )
    jobs = load_jobs(path)
    if not jobs:
        raise ValueError(f"No LinkedIn jobs in {path}")
    display.info(f"Loaded {len(jobs)} jobs from {path}")
    return jobs


def _approve_document(path: Path, kind: str) -> str:
    """Open a new CV or letter for you, and ask whether to use it."""
    webbrowser.open(path.resolve().as_uri())
    display.console.print(
        f"\n[bold]Your {kind} is open:[/bold] [dim]{escape(str(path))}[/dim]"
    )
    return display.prompt(
        f"Use this {kind}? [Y]es / [n]o / or type what to change", default="y"
    )


def _approver(auto: Optional[bool]) -> Any:
    """Who approves new documents: you, unless running without a human."""
    return None if (config.auto_apply if auto is None else auto) else _approve_document


def run_build_cvs(
    jobs_file: Optional[Path],
    pages: int = 2,
    rebuild: bool = False,
    docx: bool = False,
    cover_letters: bool = False,
    design: Optional[bool] = None,
    photo: Optional[bool] = None,
    review: Optional[bool] = None,
    auto: Optional[bool] = None,
    theme: Optional[str] = None,
) -> List[Path]:
    """
    Build a tailored CV (and cover letter) for each job that doesn't have one.

    The browser reads the postings one by one while several CVs are written at
    once. New documents still come to you one at a time to approve.
    """
    me = _require_me()
    jobs = _jobs_from(jobs_file)
    approve = _approver(auto)
    paths: List[Path] = []
    futures: Dict[str, Any] = {}

    with Workers() as workers:
        shown = (
            (lambda path, kind: workers.ask(approve, path, kind)) if approve else None
        )

        def build(job: Job, cv_path: Optional[Path], need_cover: bool) -> Path:
            if cv_path is None:
                cv_path = build_cv(
                    me,
                    job,
                    pages,
                    docx,
                    design=design,
                    photo=photo,
                    review=review,
                    approve=shown,
                    theme=theme,
                )
                display.success(str(cv_path))
            if need_cover:
                letter = build_cover_letter(
                    me, job, review=review, photo=photo, approve=shown
                )
                display.success(str(letter))
            return cv_path

        for i, job in enumerate(jobs, 1):
            step = f"[{i}/{len(jobs)}]"
            cv_path = None if rebuild else find_cv(job.job_id)
            cover = None if rebuild else find_cover_letter(job.job_id)
            need_cover = cover_letters and cover is None
            saved = True

            try:
                if cv_path and docx and not cv_path.with_suffix(".docx").exists():
                    done = TailoredCV.model_validate_json(
                        cv_path.with_suffix(".json").read_text(encoding="utf-8")
                    )
                    write_docx(done, me, cv_path.with_suffix(".docx"))

                if cv_path and not need_cover:
                    display.info(f"{step} Already built: {cv_path}")
                    paths.append(cv_path)
                    continue

                saved = posting_saved(job.job_id)
                fetch_job(job)
                what = "the CV" if cv_path is None else "the cover letter"
                display.info(f"{step} Writing {what} for {job.label}")
                futures[job.job_id] = (
                    job,
                    workers.submit(build, job, cv_path, need_cover),
                )
            except (CVError, ValueError) as e:
                display.error(f"{job.label or job.url}: {e}")

            workers.serve()
            # Only after reading the posting from LinkedIn
            if not saved and i < len(jobs):
                browser.random_delay()

        workers.wait(future for _, future in futures.values())

    for job, future in futures.values():
        try:
            paths.append(future.result())
        except (CVError, ValueError) as e:
            display.error(f"{job.label or job.url}: {e}")

    if not paths:
        # Fail the command (exit 1) and a chat task, so nothing goes on without CVs
        raise CVError("No CV could be built")
    display.success(
        f"{len(paths)} of {len(jobs)} CVs ready in {config.data_dir / 'cvs'}"
    )
    return paths


def _confirm_application(
    job: Job, answers: Dict[str, str], documents: List[Path]
) -> bool:
    """Show what's about to be sent, and ask before submitting it."""
    table = Table(show_header=False, box=None)
    table.add_column("Question", style="cyan")
    table.add_column("Answer")
    for question, answer in answers.items():
        table.add_row(escape(question), escape(answer))

    display.console.print(
        Panel(
            table,
            title=f"[bold]{escape(job.label or job.url)}[/bold]",
            subtitle=escape(" + ".join(d.name for d in documents)),
            border_style="yellow",
        )
    )
    display.console.print(f"[dim]{escape(job.apply_url or job.url)}[/dim]")
    for document in documents:
        display.console.print(f"[dim]  {escape(str(document))}[/dim]")

    sends = [f"Application: {_line(job.label or job.url)}", job.apply_url or job.url]
    sends += [f"Document: {document}" for document in documents]
    sends += ["", *(f"{_line(q)}: {answer}" for q, answer in answers.items())]
    while True:
        choice = display.prompt(
            "Submit this application? [y]es / [n]o / [v]iew documents",
            default="n",
            sends="\n".join(sends),
        ).lower()
        if choice in ("v", "view"):
            # The exact files being sent, in your default PDF viewer
            for document in documents:
                webbrowser.open(document.resolve().as_uri())
            continue
        return choice in ("y", "yes")


def run_apply(
    jobs_file: Optional[Path],
    pages: int = 2,
    cover_letters: Optional[bool] = None,
    external: bool = False,
    auto: Optional[bool] = None,
    design: Optional[bool] = None,
    photo: Optional[bool] = None,
    review: Optional[bool] = None,
    theme: Optional[str] = None,
    cv: Optional[Path] = None,
    ask_first: bool = True,
) -> Dict[str, int]:
    """
    Guided applications over a jobs file, or fully automatic ones.

    ask_first asks whether to start at all, unless you've said yes to a task already.
    """
    me = _require_me()
    jobs = _jobs_from(jobs_file)
    auto = config.auto_apply if auto is None else auto

    where = "your LinkedIn account" + (
        " and on Greenhouse and Lever company sites" if external else ""
    )
    if auto:
        display.warning(
            f"⚠️  Automatic mode: applications are sent from {where} without "
            f"previews or questions, up to {MAX_APPLICATIONS_PER_RUN} per run.\n"
            "   Jobs with questions your profile and saved answers can't answer "
            "are skipped."
        )

        def confirm(job: Job, answers: Dict[str, str], documents: List[Path]) -> bool:
            logger.info(f"Submitting {job.label or job.url} ({len(answers)} answers)")
            return True

        def asker(questions: List[Question]) -> List[str]:
            return [""] * len(questions)

        approve = None
    else:
        display.warning(
            f"⚠️  This sends real job applications from {where}.\n"
            "   New CVs and cover letters open for you to check, and you confirm "
            f"each application, up to {MAX_APPLICATIONS_PER_RUN} per run."
        )
        if ask_first and not display.confirm("Start?", default=False):
            return {}
        confirm, asker, approve = _confirm_application, ask_user, _approve_document

    counts = apply_to_jobs(
        jobs,
        me,
        confirm,
        asker,
        pages,
        cover_letters=cover_letters,
        external=external,
        approve=approve,
        design=design,
        photo=photo,
        review=review,
        theme=theme,
        cv=cv.resolve() if cv else None,
    )
    display.success(
        ", ".join(f"{n} {status}" for status, n in counts.items() if n)
        or "Nothing done"
    )
    display.info(f"Every outcome is logged in {config.data_dir / 'applications.csv'}")

    job_ids = [job.job_id for job in jobs]
    waiting = questions.waiting_jobs(job_ids)
    if waiting and auto:
        display.info(
            f"{len(waiting)} of these jobs wait on questions for you: "
            "run `linkedin-spider questions` to answer them once"
        )
    elif waiting:
        try:
            run_questions(job_ids)
        except ai.AIError as e:
            # The applications went out all the same
            display.warning(f"No questions for now: {e}")
    return counts


def run_questions(job_ids: Optional[List[str]] = None) -> int:
    """Ask what waiting applications need to know, once, and keep it in your notes."""
    me = _require_me()
    waiting = questions.waiting_jobs(job_ids)
    if waiting:
        display.info(f"Reading what {len(waiting)} waiting applications asked...")
    to_ask = questions.open_questions(me, waiting)
    if not to_ask:
        display.info("No application is waiting on an answer from you")
        return 0

    display.info(
        f"{len(to_ask)} questions your profile and notes don't answer. "
        "Press Enter to leave one out."
    )
    # One at a time: what you've answered is kept if you stop halfway
    kept = sum(questions.keep_answer(q, ask_user([q])[0]) for q in to_ask)
    if kept:
        display.success(
            f"{kept} answers kept in {notes_path()}. The next apply run tries "
            "those jobs again."
        )
    return kept


def _pick_jobs_file() -> Optional[Path]:
    latest = latest_jobs_file()
    name = display.prompt(
        "Jobs CSV or text file of job URLs", default=str(latest) if latest else None
    )
    return Path(name) if name else None


def _pick_pages() -> int:
    return 1 if display.prompt("Maximum CV pages (1 or 2)", default="2") == "1" else 2


def find_jobs_command():
    """Menu: find jobs from a request in your own words."""
    display.console.print("\n[bold cyan]💼 Find Jobs → CSV[/bold cyan]\n")
    request = display.prompt("What kind of job are you looking for?")
    if request:
        run_safely(lambda: run_find_jobs(request))
    display.prompt("\nPress Enter to continue")


def build_cvs_command():
    """Menu: build a tailored CV for each job in a file."""
    display.console.print("\n[bold cyan]📄 Build Tailored CVs[/bold cyan]\n")

    def action():
        if load_me() is None:
            url = display.prompt("Your LinkedIn profile URL (Enter to find it)")
            run_capture_me(url or None)
        run_build_cvs(
            _pick_jobs_file(),
            _pick_pages(),
            docx=display.confirm("Also save Word (.docx) versions?"),
            cover_letters=display.confirm("Also write cover letters?"),
        )

    run_safely(action)
    display.prompt("\nPress Enter to continue")


def apply_command():
    """Menu: guided applications."""
    display.console.print("\n[bold cyan]🚀 Guided Easy Apply[/bold cyan]\n")
    run_safely(
        lambda: run_apply(
            _pick_jobs_file(),
            _pick_pages(),
            external=display.confirm(
                "Also apply on Greenhouse and Lever company sites?"
            ),
            auto=display.confirm(
                "Fully automatic (no previews or questions, submits by itself)?",
                default=config.auto_apply,
            ),
        )
    )
    display.prompt("\nPress Enter to continue")


# --- Applications, messages and notes -------------------------------------------

STATUS_STYLES = {
    "viewed": "cyan",
    "downloaded": "green",
    "rejected": "red",
    "closed": "dim",
}


def run_applications(check: bool = False) -> List[Dict[str, str]]:
    """Show your applications and where each stands, after asking LinkedIn if check."""
    if check:
        counts = check_statuses()
        display.success(
            f"From LinkedIn: {counts['changed']} changed, {counts['new']} you applied "
            f"to elsewhere, {counts['unchanged']} unchanged"
        )
        display.info(
            "Applications on company sites (Greenhouse, Lever) aren't on LinkedIn's "
            "list: their news comes by email."
        )

    rows = applications()
    if not rows:
        display.info("No applications yet")
        return rows

    table = Table(title=f"Applications ({len(rows)})")
    table.add_column("Applied", style="dim")
    table.add_column("Title", style="cyan")
    table.add_column("Company", style="green")
    table.add_column("Status")
    table.add_column("Sent", style="dim")
    for row in rows:
        sent = ["CV"] if row["cv"] else []
        if find_cover_letter(row["job_id"]):
            sent.append("letter")
        style = STATUS_STYLES.get(row["status"], "")
        table.add_row(
            escape(row["applied"][:10]),
            escape(row["title"]),
            escape(row["company"]),
            f"[{style}]{escape(row['status'])}[/{style}]"
            if style
            else escape(row["status"]),
            " + ".join(sent),
        )
    display.console.print(table)
    display.info(
        f"Each job's posting and what its application sent are kept in "
        f"{config.data_dir / 'jobs'}"
    )
    return rows


def _review_reply(thread: messages.Thread, draft: messages.Draft) -> str:
    """Show a drafted reply and ask whether to send it."""
    lines = [f"[dim]{escape(draft.summary)}[/dim]", ""]
    lines.append(escape(draft.reply) if draft.reply else "[dim](no reply needed)[/dim]")
    display.console.print(
        Panel(
            "\n".join(lines),
            title=f"[bold]{escape(thread.name)}[/bold]",
            subtitle=escape(thread.url),
            border_style="yellow",
        )
    )
    if not draft.reply:
        return display.prompt(
            "Press Enter to leave it unanswered, or type what to say", default="n"
        )
    return display.prompt(
        "Send this reply? [y]es / [n]o / or type what to change",
        default="n",
        sends=f"To: {_line(thread.name)}\n{thread.url}\n"
        f"About: {_line(draft.summary)}\n\n{draft.reply}",
    )


def run_inbox(auto: Optional[bool] = None) -> Dict[str, List[str]]:
    """Draft replies to the LinkedIn messages waiting on you, and send them."""
    me = _require_me()
    auto = config.auto_reply if auto is None else auto
    limit = messages.MAX_REPLIES_PER_RUN
    if auto:
        display.warning(
            "⚠️  Automatic mode: replies that commit you to nothing are sent from "
            f"your LinkedIn account without asking, up to {limit} per run.\n"
            "   When Claude can't answer something (dates, money, offers, what only "
            "you know) it asks you, and shows you the reply before it's sent."
        )
    else:
        display.warning(
            "⚠️  This sends real messages from your LinkedIn account. You see each "
            f"draft first, up to {limit} replies per run, and Claude asks you what "
            "it can't answer."
        )

    done = messages.reply_to_messages(me, _review_reply, auto, ask_user)
    display.success(
        f"{len(done['sent'])} sent, {len(done['skipped'])} skipped, "
        f"{len(done['left'])} left for you"
    )
    for line in done["left"]:
        display.warning(f"Left for you: {line}")
    display.info(
        f"Every conversation is kept in {messages.conversations_path()} "
        "(`linkedin-spider inbox --list`), and the choices you told it to remember "
        f"in {messages.memory_path()}"
    )
    return done


CONVERSATION_STATUS = {
    "sent": "[green]answered[/green]",
    "skipped": "[dim]skipped[/dim]",
    "left": "[yellow]pending[/yellow]",
}


def run_conversations() -> List[Dict[str, Any]]:
    """Show the conversations kept: answered, skipped or pending, newest first."""
    kept = sorted(
        messages.load_conversations().values(),
        key=lambda c: c.get("updated", ""),
        reverse=True,
    )
    if not kept:
        display.info("No conversations kept yet: run `linkedin-spider inbox`")
        return kept

    table = Table(title=f"Conversations ({len(kept)})")
    table.add_column("Updated", style="dim")
    table.add_column("With", style="cyan")
    table.add_column("Status")
    table.add_column("What it asks, or the last reply")
    for c in kept:
        replies = c.get("replies") or []
        detail = "; ".join(c.get("questions") or []) or (
            replies[-1]["text"] if c["status"] == "sent" and replies else c["summary"]
        )
        table.add_row(
            escape(c["updated"][:16].replace("T", " ")),
            escape(c["with"]),
            CONVERSATION_STATUS.get(c["status"], escape(c["status"])),
            escape(" ".join(detail.split())[:160]),
        )
    display.console.print(table)
    display.info(
        f"Kept in {messages.conversations_path()}. The choices you told it to "
        f"remember are in {messages.memory_path()}: edit it to drop any."
    )
    return kept


def run_notes() -> Path:
    """Open your notes, the facts about you beyond your LinkedIn profile."""
    path = notes_path()
    if not path.exists():
        create_private_file(path).write_text(NOTES_TEMPLATE, encoding="utf-8")
    editor = os.environ.get("VISUAL") or os.environ.get("EDITOR")
    if editor:
        command = shlex.split(editor, posix=sys.platform != "win32")
        subprocess.run([*command, str(path)], check=False)
    else:
        # The system's app for text files
        typer.launch(str(path))
    display.success(
        f"Your notes are in {path}. CVs, cover letters, forms and message replies use them."
    )
    display.info(
        f"Changes you ask for on CVs and letters are kept in {preferences_path()}. "
        "Edit it to drop any."
    )
    return path
