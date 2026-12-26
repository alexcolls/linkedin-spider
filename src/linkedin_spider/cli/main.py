"""Main CLI application for LinkedIn Spider."""

import shutil
import sys
from pathlib import Path
from typing import Optional

import typer

from linkedin_spider import __version__
from linkedin_spider.cli import commands, display, update
from linkedin_spider.core import browser
from linkedin_spider.utils import config, logger
from linkedin_spider.utils.logger import add_file_handler

app = typer.Typer(
    name="linkedin-spider",
    help="Find LinkedIn jobs and people: tailored CVs, Easy Apply and personal outreach",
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
            commands.outreach_command()
        elif choice == "4":
            commands.view_lists_command()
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
    if ctx.invoked_subcommand == "mcp":
        return  # Its stdout is the AI app's, which won't wait for an update either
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
            browser.stop()
        except Exception:
            pass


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
        browser.stop()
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
    cv: Optional[Path] = typer.Option(
        None,
        "--cv",
        exists=True,
        dir_okay=False,
        help="Send this CV to every job instead of writing one for each; cover "
        "letters are then written only when a form requires one",
    ),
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
            cv,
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
def questions():
    """Answer once what your waiting applications ask; it's kept in your notes."""
    _run(commands.run_questions)


LIST_HELP = "The list, e.g. doctors: kept in data/people/<list>.json"
AUTO_OUTREACH_HELP = (
    "No human in the loop: sends each draft without showing it, unless Claude "
    "would skip that person (default: outreach.auto)"
)


@app.command()
def search(
    name: str = typer.Argument(..., help=LIST_HELP),
    audience: str = typer.Argument(
        "", help="Who you're looking for, in your own words (kept with the list)"
    ),
    max_pages: Optional[int] = typer.Option(
        None,
        "--max-pages",
        "-n",
        min=1,
        help="Google result pages per search (default: scraper.max_search_pages)",
    ),
    urls: Optional[Path] = typer.Option(
        None,
        "--urls",
        "-u",
        help="Add the profile URLs in this file (one per line) instead of searching",
    ),
    yes: bool = typer.Option(
        False, "--yes", "-y", help="Run Claude's searches without asking"
    ),
):
    """Find people for a list through Google: Claude writes the searches and screens what they find."""
    _run(lambda: commands.run_search_people(name, audience, max_pages, urls, not yes))


@app.command()
def scrape(
    name: str = typer.Argument(..., help=LIST_HELP),
    max_profiles: int = typer.Option(
        50, "--max", "-n", min=1, help="Profiles to read in this run"
    ),
    min_fit: int = typer.Option(
        5, "--min-fit", min=0, max=10, help="Leave out search results that fit less"
    ),
):
    """Read the profiles a list has found, best fit first: Claude keeps what matters about each person."""
    _run(lambda: commands.run_scrape_people(name, max_profiles, min_fit))


@app.command()
def outreach(
    name: str = typer.Argument(..., help=LIST_HELP),
    goal: str = typer.Argument(
        "", help="What you need from them, in your own words (kept with the list)"
    ),
    min_fit: int = typer.Option(
        6, "--min-fit", min=0, max=10, help="Leave out people who fit the list less"
    ),
    most: int = typer.Option(
        10,
        "--max",
        "-n",
        min=1,
        max=100,
        help="Most to send this run. Connection requests stop at 100 a week anyway.",
    ),
    auto: Optional[bool] = typer.Option(
        None, "--auto/--no-auto", help=AUTO_OUTREACH_HELP
    ),
):
    """Write to the people in a list: a message to connections, InMail or a request with a note to others. You confirm each one."""
    _run(lambda: commands.run_outreach(name, goal, min_fit, most, auto))


def _campaign(kind: str):
    """The investors and clients commands: the same steps, asked about differently."""

    def command(
        request: str = typer.Argument(
            "", help="What you need, in your own words; Claude asks about the rest"
        ),
        auto: Optional[bool] = typer.Option(
            None, "--auto/--no-auto", help=AUTO_OUTREACH_HELP
        ),
        most: int = typer.Option(
            10, "--max", "-n", min=1, max=100, help="Most to contact this run"
        ),
        list_name: Optional[str] = typer.Option(
            None, "--list", "-l", help=f"The list (default: {kind})"
        ),
        yes: bool = typer.Option(
            False, "--yes", "-y", help="Search without asking you first"
        ),
    ):
        _run(lambda: commands.run_campaign(kind, request, auto, most, list_name, yes))

    return command


app.command(
    "investors",
    help="Find investors and write to them: Claude asks what you're raising, finds "
    "them, reads their profiles and drafts each message. Run it again to message "
    "who accepted.",
)(_campaign("investors"))
app.command(
    "clients",
    help="Find clients and write to them: Claude asks what you sell and to whom, "
    "finds them, reads their profiles and drafts each message. Run it again to "
    "message who accepted.",
)(_campaign("clients"))


@app.command()
def people(
    name: Optional[str] = typer.Argument(
        None, help="A list to show (default: all your lists)"
    ),
):
    """Show your lists of people, or the people in one."""
    _run(lambda: commands.run_people(name))


@app.command()
def mcp(
    folder: Optional[Path] = typer.Option(
        None,
        "--folder",
        exists=True,
        file_okay=False,
        resolve_path=True,
        help="The folder with your config.yaml and .env (default: the app's own, "
        "~/.local/share/linkedin-spider)",
    ),
):
    """Let AI apps use linkedin-spider: Claude Code, Cursor, VS Code, Codex... They start this themselves; run it to see how to add it to each."""
    from linkedin_spider.cli import mcp_server

    mcp_server.serve(folder)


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
def version():
    """Show version information."""
    display.console.print(f"[bold cyan]LinkedIn Spider v{__version__}[/bold cyan]")
    display.console.print(
        "[dim]Find LinkedIn jobs and people: tailored CVs, Easy Apply and outreach[/dim]"
    )


if __name__ == "__main__":
    app()
