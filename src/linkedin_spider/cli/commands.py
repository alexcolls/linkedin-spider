"""CLI commands for LinkedIn Spider."""

import os
import shlex
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import typer
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from linkedin_spider import ai
from linkedin_spider.cli import display
from linkedin_spider.core import browser, google_scraper, messages, scraper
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
from linkedin_spider.core.scraper import MAX_CONNECTS_PER_RUN
from linkedin_spider.core.workers import Workers
from linkedin_spider.utils import config, exporter, logger
from linkedin_spider.utils.export import create_private_file, load_urls, save_urls


def search_profiles_command():
    """Handle search & collect URLs command."""
    display.console.print("\n[bold cyan]🔍 Search & Collect Profile URLs[/bold cyan]\n")

    # Get keywords
    keywords = google_scraper.interactive_keywords()

    if not keywords:
        display.error("No keywords provided")
        return

    # Ask for max pages
    max_pages_str = display.prompt(
        "Maximum Google result pages to scrape",
        default=str(config.max_search_pages),
    )

    try:
        max_pages = int(max_pages_str)
    except ValueError:
        max_pages = config.max_search_pages

    # Perform search
    display.info(f"Searching with keywords: {', '.join(keywords)}")
    urls = scraper.search_profiles(keywords, max_pages)

    if urls:
        display.success(f"Found {len(urls)} profile URLs")

        # Show some URLs
        display.show_urls_list(urls, max_rows=10)

        # Ask to save
        if display.confirm("Save URLs to file?", default=True):
            filename = display.prompt(
                "Filename (without extension)", default="profile_urls"
            )
            filepath = config.data_dir / f"{filename}.txt"
            total = save_urls(filepath, urls)

            display.success(f"URLs saved to {filepath} ({total} total)")
    else:
        display.warning("No URLs found")

    display.prompt("\nPress Enter to continue")


def scrape_profiles_command():
    """Handle scrape profile data command."""
    display.console.print("\n[bold cyan]📊 Scrape Profile Data[/bold cyan]\n")

    # Check if we have URLs
    if not scraper.profile_urls:
        display.warning("No URLs collected yet")

        # Ask to load from file
        if display.confirm("Load URLs from file?", default=True):
            filename = display.prompt("Filename", default="profile_urls.txt")
            filepath = Path(filename)

            if not filepath.exists():
                filepath = config.data_dir / filename

            if filepath.exists():
                urls = load_urls(filepath)
                scraper.profile_urls = urls
                display.success(f"Loaded {len(urls)} URLs from {filepath}")
            else:
                display.error(f"File not found: {filepath}")
                display.prompt("\nPress Enter to continue")
                return
        else:
            display.prompt("\nPress Enter to continue")
            return

    # Confirm scraping
    display.info(f"Ready to scrape {len(scraper.profile_urls)} profiles")

    if not display.confirm("Start scraping?", default=True):
        return

    # Scrape profiles
    profiles = scraper.scrape_profiles(login_first=True)

    if profiles:
        display.success(f"Successfully scraped {len(profiles)} profiles")

        # Show profiles
        display.show_profiles_table(profiles, max_rows=10)

        # Ask to export
        if display.confirm("Export profiles now?", default=True):
            export_results_command()
    else:
        display.warning("No profiles scraped")

    display.prompt("\nPress Enter to continue")


def _confirm_connection(name: str, url: str) -> bool:
    """Ask whether to send a connection request to this person."""
    return display.confirm(f"Send request to {name} ({url})?", default=False)


def connect_to_profiles_command():
    """Handle auto-connect to profiles command."""
    display.console.print("\n[bold cyan]🤝 Auto-Connect to Profiles[/bold cyan]\n")

    display.warning(
        "⚠️  This sends real connection requests on LinkedIn.\n"
        f"   You'll confirm each person, up to {MAX_CONNECTS_PER_RUN} requests per run.\n"
        "   Use this feature responsibly and in accordance with LinkedIn's Terms of Service."
    )

    if not display.confirm("Do you understand and want to continue?", default=False):
        return

    # Check if we have URLs
    if not scraper.profile_urls:
        display.error("No profile URLs available. Search for profiles first.")
        display.prompt("\nPress Enter to continue")
        return

    # Confirm
    display.info(f"{len(scraper.profile_urls)} profiles to go through")

    if not display.confirm("Start?", default=False):
        return

    # Connect
    counts = scraper.connect_to_profiles(
        scraper.profile_urls, _confirm_connection, login_first=True
    )

    display.success(
        f"Sent {counts['sent']} connection requests "
        f"({counts['declined']} declined, {counts['skipped']} skipped)"
    )
    display.prompt("\nPress Enter to continue")


def view_export_results_command():
    """Handle view/export results command."""
    display.console.print("\n[bold cyan]📁 View/Export Results[/bold cyan]\n")

    profiles = scraper.get_profiles()

    if not profiles:
        display.warning("No profiles available. Scrape profiles first.")
        display.prompt("\nPress Enter to continue")
        return

    # Show profiles
    display.show_profiles_table(profiles, max_rows=20)

    # Ask to export
    if display.confirm("\nExport profiles?", default=True):
        export_results_command()

    display.prompt("\nPress Enter to continue")


def export_results_command():
    """Handle export logic."""
    profiles = scraper.get_profiles()

    if not profiles:
        display.warning("No profiles to export")
        return

    # Get export format
    display.console.print("\n[bold]Export Format:[/bold]")
    display.console.print("  1. CSV")
    display.console.print("  2. JSON")
    display.console.print("  3. Excel")

    default_choice = {"json": "2", "excel": "3", "xlsx": "3"}.get(
        str(config.default_export_format).lower(), "1"
    )
    format_choice = display.prompt("Choose format", default=default_choice)

    format_map = {
        "1": "csv",
        "2": "json",
        "3": "excel",
        "csv": "csv",
        "json": "json",
        "excel": "excel",
        "xlsx": "excel",
    }

    export_format = format_map.get(format_choice.lower(), "csv")

    # Get filename
    filename = display.prompt("Filename (without extension)", default="profiles")

    # Export
    try:
        filepath = exporter.export(profiles, format=export_format, filename=filename)
        display.success(f"Exported {len(profiles)} profiles to {filepath}")
        scraper.finish_session()
    except ImportError as e:
        display.error(str(e))
    except Exception as e:
        display.error(f"Export failed: {e}")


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
    display.console.print(f"  • Export Format: {config.default_export_format}")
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

    while True:
        choice = display.prompt(
            "Submit this application? [y]es / [n]o / [v]iew documents", default="n"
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
) -> Dict[str, int]:
    """Guided applications over a jobs file, or fully automatic ones."""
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
        if not display.confirm("Start?", default=False):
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
    )
    display.success(
        ", ".join(f"{n} {status}" for status, n in counts.items() if n)
        or "Nothing done"
    )
    display.info(f"Every outcome is logged in {config.data_dir / 'applications.csv'}")
    return counts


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
    return display.prompt(
        "Send this reply? [y]es / [n]o / or type what to change", default="n"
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
