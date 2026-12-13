"""Display utilities for CLI interface."""

import math
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from rich.align import Align
from rich.color import Color, blend_rgb
from rich.console import Console, Group
from rich.live import Live
from rich.markup import escape
from rich.panel import Panel
from rich.style import Style
from rich.table import Table
from rich.text import Text

from linkedin_spider.cli import spider3d
from linkedin_spider.models import Profile

console = Console()

# Set by the chat: a background task's questions are asked there instead
task_prompt: Optional[Callable[[str], str]] = None


def load_ascii_art(filename: str) -> str:
    """
    Load ASCII art from file.

    Args:
        filename: Name of ASCII art file

    Returns:
        ASCII art content
    """
    try:
        assets_dir = Path(__file__).parent.parent / "assets"
        filepath = assets_dir / filename

        with open(filepath, encoding="utf-8") as f:
            return f.read()
    except Exception:
        return ""


CYAN = Color.parse("#00d7ff").get_truecolor()
BLUE = Color.parse("#1e50dc").get_truecolor()
FPS = 20


def play_intro():
    """
    The spider drops down its thread, spinning, and settles facing you with its
    legs paddling. Then the banner appears. Ctrl+C skips it.
    """
    if not console.is_terminal:
        return
    banner = load_ascii_art("banner.txt").rstrip("\n").split("\n")

    console.clear()
    try:
        with Live(console=console, auto_refresh=False) as live:
            # Timed by the clock: a slow terminal drops frames, not speed
            start = time.monotonic()
            while (t := time.monotonic() - start) < 2.4:
                ease = 1 - (1 - min(t / 1.6, 1)) ** 3
                spider = spider3d.frame(
                    40,
                    14,
                    yaw=-math.pi / 2 + 0.5 + (1 - ease) * 3 * math.pi,
                    step=t * 7,
                    drop=(ease - 1) * 1.2,
                    thread=True,
                )
                live.update(Align.center(spider), refresh=True)
                time.sleep(1 / FPS)
        for i, line in enumerate(banner):
            colour = blend_rgb(CYAN, BLUE, i / max(len(banner) - 1, 1))
            style = Style(color=Color.from_triplet(colour), bold=True)
            console.print(Text(line, style=style), justify="center")
            time.sleep(0.03)
    except KeyboardInterrupt:
        pass


EXAMPLES = [
    "Read my LinkedIn profile",
    "Find remote Python backend jobs in Spain posted this week",
    "Build CVs and cover letters for the best 5 jobs, then apply",
    "Check my applications and answer my LinkedIn messages",
]
SLASH_COMMANDS = {
    "/status": "what's saved: profile, jobs, CVs, applications",
    "/task": "the running or last task, with its log",
    "/stop": "stop the running task",
    "/menu": "the classic menu",
    "/login": "sign in to Claude, or save an API key",
    "/clear": "start a new conversation (the last one is kept and continued)",
    "/help": "this list",
    "/exit": "leave",
}


def show_commands():
    table = Table(show_header=False, box=None, padding=(0, 2))
    for command, description in SLASH_COMMANDS.items():
        table.add_row(f"[bold cyan]{command}[/bold cyan]", description)
    console.print(table)


def show_chat_welcome(status: Dict[str, Any]):
    """Greet, show what's set up, and what you can ask or type."""
    profile = status.get("profile")
    name = profile["name"].split()[0] if profile and profile.get("name") else ""
    greeting = (
        f"Welcome back, {escape(name)}!" if name else "Welcome to LinkedIn Spider!"
    )

    jobs = status.get("jobs_file")
    checks = [
        ("profile", bool(profile)),
        (f"{jobs['count']} jobs" if jobs else "no jobs yet", bool(jobs)),
        (f"{status.get('cvs', 0)} CVs", bool(status.get("cvs"))),
        (f"{status.get('applications', 0)} applications", True),
    ]
    row = "  ".join(
        f"[green]✓[/green] {label}" if ok else f"[dim]○ {label}[/dim]"
        for label, ok in checks
    )
    first = [] if profile else ["[yellow]Start with: read my LinkedIn profile[/yellow]"]
    examples = "\n".join(f'  [dim]›[/dim] "{e}"' for e in EXAMPLES)
    commands = "  ".join(f"[cyan]{c}[/cyan]" for c in SLASH_COMMANDS)

    console.print(
        Panel(
            Group(
                f"[bold]{greeting}[/bold] Tell me what you're after and I'll "
                "set up a task for you to confirm.",
                "",
                row + f"  [dim]· {escape(str(status.get('model', '')))}[/dim]",
                *first,
                "",
                "[bold]Try[/bold]",
                examples,
                "",
                commands,
            ),
            title="[bold red]🕷  LinkedIn Spider[/bold red]",
            border_style="red",
            padding=(1, 2),
        )
    )


def menu_panel(selected_index: int, t: float) -> Panel:
    """The menu with the selection highlighted, and the spider walking beside it.

    Args:
        selected_index: Currently selected menu item index
        t: Seconds into the animation
    """
    menu_items = [
        ("1", "🔍  Search & Collect Profile URLs"),
        ("2", "📊  Scrape Profile Data"),
        ("3", "🤝  Auto-Connect to Profiles"),
        ("4", "📁  View/Export Results"),
        ("5", "💼  Find Jobs → CSV"),
        ("6", "📄  Build Tailored CVs"),
        ("7", "🚀  Guided Easy Apply"),
        ("8", "⚙   Configure Settings"),  # no U+FE0F: terminals disagree on its width
        ("9", "❓  Help"),
        ("0", "💬  Back to chat"),
    ]

    menu_table = Table(show_header=False, box=None, padding=(0, 2))
    menu_table.add_column("Selector", style="dim", width=2)
    menu_table.add_column("Option", style="bold cyan", width=4)
    menu_table.add_column("Description", style="white")

    for i, (option, description) in enumerate(menu_items):
        if i == selected_index:
            # Highlight selected item
            menu_table.add_row(
                "▶",
                f"[bold yellow]{option}[/bold yellow]",
                f"[bold yellow]{description}[/bold yellow]",
            )
        else:
            menu_table.add_row(" ", option, description)

    layout = Table.grid(padding=(0, 2))
    layout.add_column()
    layout.add_column(no_wrap=True, overflow="crop", vertical="middle")
    layout.add_row(menu_table, spider3d.frame(22, 10, yaw=0.8 * t, step=5 * t))
    return Panel(
        layout,
        title="[bold yellow]Main Menu[/bold yellow] [dim](Use ↑↓ arrows and Enter, or type number)[/dim]",
        border_style="yellow",
    )


def _cell(text: str, limit: Optional[int] = None) -> str:
    """Format scraped text for a table: it's untrusted, so it can't carry markup."""
    if not text:
        return "[dim]-[/dim]"
    if limit and len(text) > limit:
        text = text[:limit] + "..."
    return escape(text)


def show_profiles_table(profiles: List[Profile], max_rows: Optional[int] = 20):
    """
    Display profiles in a formatted table.

    Args:
        profiles: List of profiles to display
        max_rows: Maximum number of rows to display
    """
    if not profiles:
        console.print("[yellow]No profiles to display[/yellow]")
        return

    table = Table(title=f"LinkedIn Profiles ({len(profiles)} total)")

    table.add_column("#", style="dim", width=4)
    table.add_column("Name", style="cyan", no_wrap=False)
    table.add_column("Title", style="green", no_wrap=False)
    table.add_column("Company", style="blue", no_wrap=False)
    table.add_column("Location", style="magenta", no_wrap=False)
    table.add_column("Followers", justify="right", style="yellow")

    # Show limited rows
    display_profiles = profiles[:max_rows] if max_rows else profiles

    for i, profile in enumerate(display_profiles, 1):
        table.add_row(
            str(i),
            _cell(profile.name),
            _cell(profile.title, limit=50),
            _cell(profile.company, limit=30),
            _cell(profile.location),
            str(profile.followers) if profile.followers > 0 else "[dim]-[/dim]",
        )

    console.print(table)

    if max_rows and len(profiles) > max_rows:
        console.print(
            f"\n[dim]Showing {max_rows} of {len(profiles)} profiles. "
            f"Export to see all.[/dim]"
        )


def show_urls_list(urls: List[str], max_rows: Optional[int] = 20):
    """
    Display URLs in a formatted list.

    Args:
        urls: List of URLs to display
        max_rows: Maximum number of URLs to display
    """
    if not urls:
        console.print("[yellow]No URLs to display[/yellow]")
        return

    table = Table(title=f"Profile URLs ({len(urls)} total)")
    table.add_column("#", style="dim", width=4)
    table.add_column("URL", style="cyan")

    display_urls = urls[:max_rows] if max_rows else urls

    for i, url in enumerate(display_urls, 1):
        table.add_row(str(i), escape(url))

    console.print(table)

    if max_rows and len(urls) > max_rows:
        console.print(
            f"\n[dim]Showing {max_rows} of {len(urls)} URLs. "
            f"Use scrape command to process all.[/dim]"
        )


def show_help():
    """Display help information."""
    console.print()
    console.print(
        Panel(
            """[bold]LinkedIn Spider Help[/bold]

[cyan]1. Search & Collect Profile URLs[/cyan]
   Use Google Search to find LinkedIn profiles matching your keywords.
   Example: Enter keywords like "Python Developer", "San Francisco"

[cyan]2. Scrape Profile Data[/cyan]
   Extract detailed information from collected profile URLs.
   Requires LinkedIn login credentials in .env file.

[cyan]3. Auto-Connect to Profiles[/cyan]
   Go through collected profiles and send connection requests.
   You confirm each person, and each run has a limit.
   Requires LinkedIn login. Use responsibly!

[cyan]4. View/Export Results[/cyan]
   View scraped profiles or export them to CSV, JSON, or Excel.

[cyan]5. Find Jobs → CSV[/cyan]
   Describe the job you want in your own words. Claude asks about anything
   unclear, searches LinkedIn and saves the open jobs as a CSV.

[cyan]6. Build Tailored CVs[/cyan]
   A 1-2 page PDF per job, written only from your LinkedIn profile
   (data/me.json) and focused on that job. Needs `linkedin-spider login`.

[cyan]7. Guided Easy Apply[/cyan]
   Fills each Easy Apply form with the job's CV and your answers, asks you
   what it can't answer, and waits for your yes before every Submit.

[cyan]8. Configure Settings[/cyan]
   Shows the current settings. Edit config.yaml and .env in this folder;
   `linkedin-spider init` writes both, `linkedin-spider doctor` checks them.

[yellow]⚠️  Important Notes:[/yellow]
• LinkedIn's terms prohibit automated access, and it can restrict your account
• Scraped profiles are personal data: GDPR and CCPA may apply
• Keep the delays: they limit the load you put on the site
• Keep your credentials secure

[blue]For more info, visit the documentation[/blue]
""",
            title="[bold green]Help[/bold green]",
            border_style="green",
        )
    )


def interactive_menu_select() -> str:
    """Interactive menu selection with arrow keys.

    Returns:
        Selected option as string ("1", "2", etc.)
    """
    menu_items = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"]
    selected_index = 0

    # Unix only. On Windows, or without a terminal, fall back to typed input
    if sys.platform == "win32":
        return prompt("Select an option")
    import select
    import termios
    import tty

    try:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
    except Exception:
        return prompt("Select an option")

    console.clear()
    console.print(load_ascii_art("banner.txt"), style="bold blue", justify="center")
    # cbreak, not raw: output newlines still work, and Ctrl+C still interrupts
    tty.setcbreak(fd)
    try:
        with Live(console=console, auto_refresh=False) as live:
            while True:
                live.update(menu_panel(selected_index, time.monotonic()), refresh=True)
                if not select.select([fd], [], [], 1 / FPS)[0]:
                    continue
                # os.read, not sys.stdin: a buffered read would hide keys from select
                key = os.read(fd, 3).decode(errors="ignore")
                if key == "\x1b[A":  # Up arrow
                    selected_index = (selected_index - 1) % len(menu_items)
                elif key == "\x1b[B":  # Down arrow
                    selected_index = (selected_index + 1) % len(menu_items)
                elif key in ("\r", "\n"):
                    return menu_items[selected_index]
                elif key in menu_items:
                    return key
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def prompt(message: str, default: Optional[str] = None) -> str:
    """
    Prompt user for input.

    Args:
        message: Prompt message
        default: Default value

    Returns:
        User input
    """
    if default:
        message = f"{message} [{default}]"

    if task_prompt and threading.current_thread() is not threading.main_thread():
        reply = task_prompt(message)
    else:
        reply = console.input(f"[bold cyan]➤[/bold cyan] {escape(message)}: ")
    return reply.strip() or default or ""


def confirm(message: str, default: bool = False) -> bool:
    """
    Prompt user for yes/no confirmation.

    Args:
        message: Confirmation message
        default: Default value

    Returns:
        True if confirmed, False otherwise
    """
    suffix = " [Y/n]" if default else " [y/N]"
    response = prompt(message + suffix).lower()

    if not response:
        return default

    return response in ("y", "yes")


def success(message: str):
    """Display success message."""
    console.print(f"[green]✓[/green] {escape(message)}")


def error(message: str):
    """Display error message."""
    console.print(f"[red]✗[/red] {escape(message)}")


def warning(message: str):
    """Display warning message."""
    console.print(f"[yellow]⚠[/yellow] {escape(message)}")


def info(message: str):
    """Display info message."""
    console.print(f"[blue]ℹ[/blue] {escape(message)}")
