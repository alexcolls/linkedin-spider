"""First-run setup: write .env and config.yaml here, then check everything works."""

import getpass
import os
from importlib.resources import files
from pathlib import Path
from typing import Callable, List, Tuple

from rich.markup import escape
from rich.table import Table

from linkedin_spider.cli import display
from linkedin_spider.utils import config
from linkedin_spider.utils.export import create_private_file

OK, WARN, FAIL = "ok", "warn", "fail"
Check = Tuple[str, str, str]  # name, status, detail


def env_quote(value: str) -> str:
    """Quote a value so python-dotenv reads it back exactly as typed."""
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


def run_init(
    force: bool = False,
    ask: Callable[[str], str] = display.prompt,
    ask_secret: Callable[[str], str] = getpass.getpass,
) -> None:
    """Write config.yaml and .env to the current folder, keeping existing ones."""
    here = Path.cwd()

    config_path = here / "config.yaml"
    if config_path.exists() and not force:
        display.info(f"Kept your {config_path.name}")
    else:
        template = files("linkedin_spider").joinpath("assets/config.yaml")
        config_path.write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
        display.success(f"Wrote {config_path}")

    env_path = here / ".env"
    if env_path.exists() and not force:
        display.info(f"Kept your {env_path.name}")
    else:
        display.console.print(
            "\n[bold]Credentials[/bold] [dim](stored in .env, readable only by you; "
            "Enter skips one)[/dim]"
        )
        email = ask("LinkedIn email")
        password = ask_secret("LinkedIn password (hidden): ")
        api_key = ask_secret(
            "Anthropic API key for the job hunter (hidden; skip if you use "
            "`ant auth login`): "
        )

        lines = ["# Secrets for linkedin-spider. Settings live in config.yaml."]
        lines.append(
            f"LINKEDIN_EMAIL={env_quote(email)}" if email else "# LINKEDIN_EMAIL="
        )
        lines.append(
            f"LINKEDIN_PASSWORD={env_quote(password)}"
            if password
            else "# LINKEDIN_PASSWORD="
        )
        # An empty key would hide an `ant auth login` profile, so leave it out
        lines.append(
            f"ANTHROPIC_API_KEY={env_quote(api_key)}"
            if api_key
            else "# ANTHROPIC_API_KEY="
        )
        create_private_file(env_path).write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )
        display.success(f"Wrote {env_path}")

    display.console.print(
        "\nNext: [bold cyan]linkedin-spider doctor[/bold cyan] to check that "
        "everything works."
    )


def _check_chrome() -> Check:
    from linkedin_spider.core.browser import headless_chrome

    try:
        driver = headless_chrome()
    except Exception as e:
        first_line = (
            str(e).strip().splitlines()[0] if str(e).strip() else type(e).__name__
        )
        return (
            "Chrome",
            FAIL,
            f"Couldn't start Chrome: {first_line}\nInstall Google Chrome or Chromium. "
            "If it's installed, set browser.binary in config.yaml (e.g. "
            "/usr/bin/chromium) or update the chromedriver on your PATH.",
        )
    try:
        caps = driver.capabilities
        version = caps.get("browserVersion", "?")
        chromedriver = str(
            caps.get("chrome", {}).get("chromedriverVersion", "?")
        ).split()[0]
        return (
            "Chrome",
            OK,
            f"{caps.get('browserName', 'chrome')} {version}, chromedriver {chromedriver}",
        )
    finally:
        driver.quit()


def _check_linkedin() -> Check:
    profile = config.chrome_profile
    if profile and Path(profile, "Default").exists():
        return "LinkedIn login", OK, f"saved browser session in {profile}"
    if config.linkedin_email and config.linkedin_password:
        return "LinkedIn login", OK, f"{config.linkedin_email}"
    if profile:
        return (
            "LinkedIn login",
            OK,
            "log in once in the browser window when asked; the session is kept",
        )
    return (
        "LinkedIn login",
        WARN,
        "No saved session (browser.profile_dir is none) and no credentials. "
        "Needed to scrape profiles, capture yours (`me`) and apply. "
        "Run `linkedin-spider init`.",
    )


def _check_claude() -> Check:
    if os.getenv("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_AUTH_TOKEN"):
        return "Claude", OK, f"API key set, model {config.ai_model}"
    credentials = Path.home() / ".config" / "anthropic" / "credentials"
    if any(credentials.glob("*.json")):
        return "Claude", OK, f"`ant auth login` profile found, model {config.ai_model}"
    return (
        "Claude",
        WARN,
        "No credentials. Needed for jobs, cv and apply. Set ANTHROPIC_API_KEY "
        "in .env or run `ant auth login`.",
    )


def _check_files() -> List[Check]:
    checks = []
    here = Path.cwd()
    for name, why in ((".env", "credentials"), ("config.yaml", "settings")):
        if (here / name).exists():
            checks.append((name, OK, f"found in {here}"))
        else:
            checks.append(
                (name, WARN, f"no {why} file here; `linkedin-spider init` writes one")
            )

    folder = config.data_dir
    existing = next(p for p in (folder, *folder.parents) if p.exists())
    if os.access(existing, os.W_OK):
        checks.append(("Data folder", OK, str(folder)))
    else:
        checks.append(("Data folder", FAIL, f"{folder} isn't writable"))
    return checks


def run_doctor(chrome: bool = True) -> bool:
    """
    Check what linkedin-spider needs, without calling Claude or LinkedIn.

    Returns:
        False if something that every command needs is broken
    """
    checks = [*_check_files(), _check_linkedin(), _check_claude()]
    if chrome:
        display.info("Starting Chrome to check it works...")
        checks.append(_check_chrome())

    icons = {OK: "[green]✓[/green]", WARN: "[yellow]⚠[/yellow]", FAIL: "[red]✗[/red]"}
    table = Table(show_header=False, box=None, padding=(0, 1))
    table.add_column("")
    table.add_column("Check", style="bold")
    table.add_column("Details")
    for name, status, detail in checks:
        table.add_row(icons[status], escape(name), escape(detail))
    display.console.print(table)

    failed = [name for name, status, _ in checks if status == FAIL]
    if failed:
        display.error(f"Fix {', '.join(failed)} first")
    elif any(status == WARN for _, status, _ in checks):
        display.warning("Ready, but some features need the setup marked ⚠")
    else:
        display.success("All set")
    return not failed
