"""Display utilities for CLI interface."""

import math
import os
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, Optional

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

console = Console()

# Set by the chat and the MCP server: a background task's questions go there instead
task_prompt: Optional[Callable[[str, str], str]] = None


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
        ("1", "🔍  Find People for a List"),
        ("2", "📊  Read Their Profiles"),
        ("3", "✉   Outreach"),  # no U+FE0F: terminals disagree on its width
        ("4", "📁  Your Lists"),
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


def cell(text: Optional[str], limit: Optional[int] = None) -> str:
    """Format scraped text for a table: it's untrusted, so it can't carry markup."""
    text = " ".join((text or "").split())
    if not text:
        return "[dim]-[/dim]"
    if limit and len(text) > limit:
        text = text[:limit] + "..."
    return escape(text)


def show_help():
    """Display help information."""
    console.print()
    console.print(
        Panel(
            """[bold]LinkedIn Spider Help[/bold]

[cyan]1. Find People for a List[/cyan]
   Say who you're looking for, e.g. "doctors in Barcelona who run a clinic".
   Claude writes Google searches and screens the results into a list,
   kept in data/people/<list>.json.

[cyan]2. Read Their Profiles[/cyan]
   Opens the likely matches on LinkedIn, best first. Claude keeps what
   matters about each person and how well they fit. Needs a LinkedIn login.

[cyan]3. Outreach[/cyan]
   Say what you need from them. Claude writes each person a short message:
   a message to your connections, a connection request with a note to
   others. You send, change or decline each one, up to 10 per run.

[cyan]4. Your Lists[/cyan]
   Your lists, and who's in each: fit, role, and who was contacted.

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


def prompt(message: str, default: Optional[str] = None, sends: str = "") -> str:
    """
    Prompt user for input.

    Args:
        message: Prompt message
        default: Default value
        sends: When a yes sends something real, all of what goes out, as plain text.
            An AI app shows it to you (cli/mcp_server.py), and only a confirmation
            can answer it.

    Returns:
        User input
    """
    if default:
        message = f"{message} [{default}]"

    if task_prompt and threading.current_thread() is not threading.main_thread():
        reply = task_prompt(message, sends)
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
