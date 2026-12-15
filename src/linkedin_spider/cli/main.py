"""Main CLI application for LinkedIn Spider."""

import shutil
import sys
from enum import Enum
from pathlib import Path
from typing import Optional

import typer

from linkedin_spider import __version__
from linkedin_spider.cli import commands, display, update
from linkedin_spider.core import scraper
from linkedin_spider.utils import config, exporter, logger
from linkedin_spider.utils.export import load_urls, save_urls
from linkedin_spider.utils.logger import add_file_handler, enable_debug


class ExportFormat(str, Enum):
    """Formats profiles can be exported to."""

    csv = "csv"
    json = "json"
    excel = "excel"


app = typer.Typer(
    name="linkedin-spider",
    help="Find LinkedIn profiles and jobs, build tailored CVs and apply with Easy Apply",
    add_completion=False,
    no_args_is_help=False,  # Don't show help when no args provided
)


def interactive_menu():
    """Run the interactive menu."""
    while True:
        choice = display.interactive_menu_select()

        if choice == "1":
            commands.search_profiles_command()
        elif choice == "2":
            commands.scrape_profiles_command()
        elif choice == "3":
            commands.connect_to_profiles_command()
        elif choice == "4":
            commands.view_export_results_command()
        elif choice == "5":
            commands.find_jobs_command()
        elif choice == "6":
            commands.build_cvs_command()
        elif choice == "7":
            commands.apply_command()
        elif choice == "8":
            commands.configure_settings_command()
        elif choice == "9":
            commands.help_command()
        elif choice == "0":
            break
        else:
            display.warning(f"Invalid option: {choice}")
            display.prompt("\nPress Enter to continue")


def adopt_local_data():
    """
    Bring data from before it had one folder: it used to be ./data, wherever you ran
    linkedin-spider. The first time, that's copied over; the original stays.
    """
    local = Path.cwd() / "data"
    if local.resolve() == config.data_dir.resolve() or not any(
        (local / name).exists() for name in ("me.json", "applications.csv", "cvs")
    ):
        return
    if config.data_dir.exists():
        display.warning(
            f"{local} isn't used any more: your data is in {config.data_dir}. "
            "Copy over anything you still need, then delete it."
        )
        return
    shutil.copytree(local, config.data_dir)
    display.success(
        f"Copied your data from {local} to {config.data_dir}. It's kept there now, "
        "whichever folder you run linkedin-spider from."
    )


@app.callback(invoke_without_command=True)
def callback(
    ctx: typer.Context,
):
    """
    LinkedIn Spider - Professional profile scraping tool.

    By default, opens a chat: say what you want and confirm the task it sets up.
    Use subcommands for specific operations.
    """
    update.update()

    # These write nothing but what they're asked to, not even a log
    if ctx.invoked_subcommand not in ("version", "init", "doctor"):
        add_file_handler()
        adopt_local_data()

    # If a subcommand is provided, don't run the interactive menu
    if ctx.invoked_subcommand is not None:
        return

    # No subcommand: the intro, then the chat (the classic menu is behind /menu)
    try:
        from linkedin_spider.cli import chat

        chat.run(menu=interactive_menu)

    except KeyboardInterrupt:
        display.console.print("\n\n[yellow]⚠️  Interrupted by user[/yellow]")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        display.error(f"An error occurred: {e}")
        sys.exit(1)
    finally:
        # Cleanup
        try:
            scraper.close_browser()
        except Exception:
            pass


@app.command()
def search(
    keywords: list[str] = typer.Argument(..., help="Keywords to search for"),
    max_pages: int = typer.Option(
        10, "--max-pages", "-n", help="Maximum pages to scrape"
    ),
    save: bool = typer.Option(True, "--save/--no-save", help="Save URLs to file"),
):
    """Search for LinkedIn profiles using keywords."""
    try:
        display.info(f"Searching for profiles with keywords: {', '.join(keywords)}")
        urls = scraper.search_profiles(keywords, max_pages)

        display.success(f"Found {len(urls)} profile URLs")

        if save and urls:
            filepath = config.data_dir / "profile_urls.txt"
            total = save_urls(filepath, urls)

            display.success(f"URLs saved to {filepath} ({total} total)")

    except KeyboardInterrupt:
        display.warning("Interrupted by user")
    except Exception as e:
        logger.error(f"Search failed: {e}", exc_info=True)
        display.error(f"Search failed: {e}")
        sys.exit(1)
    finally:
        scraper.close_browser()


@app.command()
def scrape(
    url_file: Optional[str] = typer.Option(
        None,
        "--urls",
        "-u",
        help="File containing profile URLs, one per line (default: profile_urls.txt in the data directory)",
    ),
    output: str = typer.Option(
        "profiles",
        "--output",
        "-o",
        help="Output filename (without extension)",
    ),
    format: Optional[ExportFormat] = typer.Option(
        None,
        "--format",
        "-f",
        help="Export format (default: from config, otherwise csv)",
    ),
    resume: str = typer.Option(
        None,
        "--resume",
        "-r",
        help="Resume from previous session (session name)",
    ),
    dry_run: bool = typer.Option(
        False,
        "--dry-run",
        help="Preview URLs without scraping",
    ),
    session_name: str = typer.Option(
        None,
        "--session",
        "-s",
        help="Custom session name for progress tracking",
    ),
    debug: bool = typer.Option(
        False,
        "--debug",
        help="Enable debug logging",
    ),
):
    """Scrape profile data from URLs with resume and dry-run support."""
    try:
        # Enable debug logging if requested
        if debug:
            enable_debug()
            display.info("Debug logging enabled")

        # Catch an export problem now, not after hours of scraping
        export_format = exporter.check_format(format.value if format else None)

        # Handle resume mode
        if resume:
            display.info(f"Resuming session: {resume}")
            urls = None  # Will be loaded from session
        else:
            # Load URLs from file
            url_path = (
                Path(url_file) if url_file else config.data_dir / "profile_urls.txt"
            )
            if not url_path.exists():
                display.error(f"URL file not found: {url_path}")
                sys.exit(1)

            urls = load_urls(url_path)

            display.info(f"Loaded {len(urls)} URLs from {url_path}")

        # Scrape
        profiles = scraper.scrape_profiles(
            urls,
            login_first=True,
            resume_session=resume,
            dry_run=dry_run,
            session_name=session_name,
        )

        if dry_run:
            # Dry run complete - no export needed
            return

        if profiles:
            display.success(f"Scraped {len(profiles)} profiles")

            # Export
            filepath = exporter.export(profiles, format=export_format, filename=output)
            display.success(f"Exported to {filepath}")
            scraper.finish_session()
        else:
            display.warning("No profiles scraped")

    except KeyboardInterrupt:
        display.warning("Interrupted by user")
    except Exception as e:
        logger.error(f"Scraping failed: {e}", exc_info=True)
        display.error(f"Scraping failed: {e}")
        sys.exit(1)
    finally:
        scraper.close_browser()


@app.command()
def init(
    force: bool = typer.Option(
        False, "--force", help="Overwrite an existing .env and config.yaml"
    ),
):
    """Set up this folder: write config.yaml and a private .env with your credentials."""
    from linkedin_spider.cli.setup import run_init

    run_init(force)


@app.command()
def login():
    """Sign in to Claude in your browser, or save an API key for every folder."""
    from linkedin_spider.cli.setup import run_login

    if not run_login():
        raise typer.Exit(1)


@app.command()
def doctor(
    chrome: bool = typer.Option(
        True, "--chrome/--no-chrome", help="Also check that Chrome starts"
    ),
):
    """Check Chrome, credentials and settings, without calling LinkedIn or Claude."""
    from linkedin_spider.cli.setup import run_doctor

    if not run_doctor(chrome):
        raise typer.Exit(1)


JOBS_FILE_HELP = (
    "Jobs CSV from `jobs`, or a text file with one job URL per line "
    "(default: the newest data/jobs_*.csv)"
)


def _run(action) -> None:
    """Run a job-hunter command, then close the browser; exit 1 if it failed."""
    try:
        ok = commands.run_safely(action)
    finally:
        scraper.close_browser()
    if not ok:
        raise typer.Exit(1)


@app.command()
def jobs(
    request: str = typer.Argument(
        ..., help="What you're looking for, in your own words"
    ),
    max_results: Optional[int] = typer.Option(
        None, "--max", "-n", min=1, help="Maximum jobs to collect"
    ),
    output: str = typer.Option(
        "jobs", "--output", "-o", help="Output filename (without extension)"
    ),
    rank: bool = typer.Option(
        True, "--rank/--no-rank", help="Have Claude rank the jobs by how well they fit"
    ),
    min_fit: int = typer.Option(
        4, "--min-fit", min=0, max=10, help="Drop ranked jobs that fit less (0-10)"
    ),
):
    """Find open jobs from a plain-language request and save them as CSV. Claude asks if anything is unclear."""
    _run(lambda: commands.run_find_jobs(request, max_results, output, rank, min_fit))


@app.command()
def me(
    profile_url: Optional[str] = typer.Argument(
        None, help="Your LinkedIn profile URL (default: found from your login)"
    ),
    refresh: bool = typer.Option(False, "--refresh", help="Re-read it from LinkedIn"),
    photo_only: bool = typer.Option(
        False, "--photo-only", help="Only save your profile photo for your CVs"
    ),
):
    """Read your LinkedIn profile into data/me.json, the source of every CV."""
    if photo_only:
        _run(lambda: commands.run_capture_photo(profile_url))
    else:
        _run(lambda: commands.run_capture_me(profile_url, refresh))


DESIGN_HELP = "Let the design agent restyle CVs (default: cv.design in config)"
PHOTO_HELP = "Put your LinkedIn photo on CVs and letters (default: cv.photo)"
REVIEW_HELP = "Have the review agent check CVs and letters (default: cv.review)"
THEME_HELP = (
    "Print CVs with this linkedin-cv theme instead of designing them, e.g. modern; "
    "'' for our own design (default: cv.theme)"
)


@app.command()
def cv(
    jobs_file: Optional[Path] = typer.Option(None, "--jobs", "-j", help=JOBS_FILE_HELP),
    pages: int = typer.Option(2, "--pages", "-p", min=1, max=2, help="Maximum pages"),
    rebuild: bool = typer.Option(
        False, "--rebuild", help="Write new ones even for jobs that have them"
    ),
    docx: bool = typer.Option(False, "--docx", help="Also save Word versions"),
    cover_letters: bool = typer.Option(
        False, "--cover-letters", help="Also write a one-page cover letter per job"
    ),
    design: Optional[bool] = typer.Option(
        None, "--design/--no-design", help=DESIGN_HELP
    ),
    photo: Optional[bool] = typer.Option(None, "--photo/--no-photo", help=PHOTO_HELP),
    review: Optional[bool] = typer.Option(
        None, "--review/--no-review", help=REVIEW_HELP
    ),
    auto: Optional[bool] = typer.Option(
        None, "--auto/--no-auto", help="Don't open each document for your approval"
    ),
    theme: Optional[str] = typer.Option(None, "--theme", help=THEME_HELP),
):
    """Build a CV for each job: written, reviewed and designed by agents, then shown to you."""
    _run(
        lambda: commands.run_build_cvs(
            jobs_file,
            pages,
            rebuild,
            docx,
            cover_letters,
            design,
            photo,
            review,
            auto,
            theme,
        )
    )


@app.command()
def apply(
    jobs_file: Optional[Path] = typer.Option(None, "--jobs", "-j", help=JOBS_FILE_HELP),
    pages: int = typer.Option(
        2, "--pages", "-p", min=1, max=2, help="Maximum pages for CVs built on the way"
    ),
    cover_letters: Optional[bool] = typer.Option(
        None,
        "--cover-letters/--no-cover-letters",
        help="Write a cover letter when a form takes one (default: apply.cover_letters)",
    ),
    external: bool = typer.Option(
        False,
        "--external",
        help="Also apply on Greenhouse and Lever company sites for jobs without Easy Apply",
    ),
    auto: Optional[bool] = typer.Option(
        None,
        "--auto/--no-auto",
        help="No human in the loop: no previews or questions, submits by itself "
        "(default: apply.auto)",
    ),
    design: Optional[bool] = typer.Option(
        None, "--design/--no-design", help=DESIGN_HELP
    ),
    photo: Optional[bool] = typer.Option(None, "--photo/--no-photo", help=PHOTO_HELP),
    review: Optional[bool] = typer.Option(
        None, "--review/--no-review", help=REVIEW_HELP
    ),
    theme: Optional[str] = typer.Option(None, "--theme", help=THEME_HELP),
):
    """Apply with Easy Apply: fills each form with the job's CV and letter, you confirm every Submit."""
    _run(
        lambda: commands.run_apply(
            jobs_file,
            pages,
            cover_letters,
            external,
            auto,
            design,
            photo,
            review,
            theme,
        )
    )


@app.command()
def applications(
    check: bool = typer.Option(
        False, "--check", help="Ask LinkedIn first where each application stands"
    ),
):
    """List your applications and their status; --check updates them from LinkedIn."""
    _run(lambda: commands.run_applications(check))


@app.command()
def inbox(
    auto: Optional[bool] = typer.Option(
        None,
        "--auto/--no-auto",
        help="Send the replies that commit you to nothing without showing them; "
        "you're still asked what Claude can't answer (default: messages.auto)",
    ),
    list_only: bool = typer.Option(
        False,
        "--list",
        help="Only list the conversations kept: answered, skipped or pending",
    ),
):
    """Answer the LinkedIn messages waiting on you: Claude drafts and asks what it can't answer, you send."""
    _run(commands.run_conversations if list_only else lambda: commands.run_inbox(auto))


@app.command()
def notes():
    """Edit your notes: facts beyond your LinkedIn profile for CVs, forms and replies."""
    _run(commands.run_notes)


@app.command()
def worker():
    """Run in distributed worker mode (unsupported and not working, see docs/distributed/README-K8S.md)."""
    from linkedin_spider.core.worker import start_worker

    try:
        logger.info("🕷️  Starting LinkedIn Spider in WORKER MODE")
        start_worker()
    except KeyboardInterrupt:
        logger.info("Worker interrupted")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Worker failed: {e}", exc_info=True)
        sys.exit(1)


@app.command()
def sessions(
    cleanup: bool = typer.Option(False, "--cleanup", help="Clean up all session files"),
):
    """List and manage progress sessions."""
    from rich.table import Table

    from linkedin_spider.utils.progress import ProgressTracker

    trackers = []
    for session in ProgressTracker.list_sessions():
        try:
            tracker = ProgressTracker.load_session(session)
        except ValueError as e:
            display.warning(str(e))
            continue
        if tracker:
            trackers.append(tracker)

    if cleanup:
        for tracker in trackers:
            tracker.cleanup()
        display.success(f"Cleaned up {len(trackers)} session(s)")
        return

    if not trackers:
        display.info("No active sessions found")
        return

    display.console.print("\n[bold cyan]📂 Active Progress Sessions[/bold cyan]\n")

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Session Name", style="yellow")
    table.add_column("Total", justify="right")
    table.add_column("Completed", justify="right", style="green")
    table.add_column("Failed", justify="right", style="red")
    table.add_column("Remaining", justify="right", style="blue")
    table.add_column("Progress", justify="right")
    table.add_column("Updated", style="dim")

    for tracker in trackers:
        stats = tracker.get_stats()
        table.add_row(
            stats["session_name"],
            str(stats["total_urls"]),
            str(stats["completed"]),
            str(stats["failed"]),
            str(stats["remaining"]),
            f"{stats['progress_percent']:.1f}%",
            stats["updated_at"].split("T")[0],
        )

    display.console.print(table)
    display.console.print(
        "\n[dim]Resume with: linkedin-spider scrape --resume <session_name>[/dim]\n"
    )


@app.command()
def version():
    """Show version information."""
    display.console.print(f"[bold cyan]LinkedIn Spider v{__version__}[/bold cyan]")
    display.console.print(
        "[dim]Find LinkedIn profiles and jobs, build tailored CVs and apply[/dim]"
    )


if __name__ == "__main__":
    app()
