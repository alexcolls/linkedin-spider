"""First-run setup: write .env and config.yaml here, sign in to Claude, check it all works."""

import getpass
import os
import shutil
import subprocess
from importlib.resources import files
from pathlib import Path
from typing import Callable, List, Tuple

from rich.markup import escape
from rich.table import Table

from linkedin_spider import ai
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
            "Anthropic API key for the chat and job hunter (hidden; skip to use "
            "`linkedin-spider login` later): "
        ).strip()

        lines = ["# Secrets for linkedin-spider. Settings live in config.yaml."]
        lines.append(
            f"LINKEDIN_EMAIL={env_quote(email)}" if email else "# LINKEDIN_EMAIL="
        )
        lines.append(
            f"LINKEDIN_PASSWORD={env_quote(password)}"
            if password
            else "# LINKEDIN_PASSWORD="
        )
        create_private_file(env_path).write_text(
            "\n".join(lines) + "\n", encoding="utf-8"
        )
        display.success(f"Wrote {env_path}")
        # The key goes with your user, not this folder, so any folder can use it
        if api_key:
            save_api_key(api_key)

    display.console.print(
        "\nNext: [bold cyan]linkedin-spider doctor[/bold cyan] to check that "
        "everything works."
    )


def _warn_env_key(instead_of: str) -> None:
    if os.getenv("ANTHROPIC_API_KEY"):
        display.warning(
            "ANTHROPIC_API_KEY is set in your environment or a .env, and it's used "
            f"instead of the {instead_of}. Remove it to use the {instead_of}."
        )


def save_api_key(key: str) -> bool:
    """Check an Anthropic API key with Claude, then save it where only you can read it."""
    import anthropic

    try:
        # Listing models is free, and fails on a key Claude won't take
        anthropic.Anthropic(api_key=key).models.list(limit=1)
    except anthropic.AuthenticationError:
        display.error("Claude rejected that key. Nothing saved.")
        return False
    except anthropic.AnthropicError as e:
        display.error(f"Couldn't check the key: {e}. Nothing saved.")
        return False

    path = config.api_key_file
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    create_private_file(path).write_text(key + "\n", encoding="utf-8")
    ai._client = None  # the next request uses the new key
    display.success(f"Saved your API key to {path} (readable only by you)")
    _warn_env_key("saved key")
    return True


def run_login(ask_secret: Callable[[str], str] = getpass.getpass) -> bool:
    """Sign in to Claude in the browser with the `ant` CLI, or save a pasted API key."""
    ant = shutil.which("ant")
    if ant and display.confirm(
        "Sign in with your browser (`ant auth login`)? No to paste an API key",
        default=True,
    ):
        if subprocess.run([ant, "auth", "login"]).returncode == 0:
            # A saved key would win over the sign-in
            config.api_key_file.unlink(missing_ok=True)
            ai._client = None
            display.success("Signed in to Claude")
            _warn_env_key("sign-in")
            return True
        display.warning("The browser sign-in didn't finish. Paste an API key instead.")
    elif not ant:
        display.info(
            "Create a key at https://platform.claude.com/keys/api-keys. To sign in "
            "with your browser instead, install the `ant` CLI "
            "(https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart) "
            "and run this again."
        )

    key = ask_secret("Anthropic API key (hidden, Enter cancels): ").strip()
    if not key:
        display.info("Nothing saved")
        return False
    return save_api_key(key)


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
    if config.anthropic_api_key or os.getenv("ANTHROPIC_AUTH_TOKEN"):
        return "Claude", OK, f"API key set, model {config.ai_model}"
    credentials = Path.home() / ".config" / "anthropic" / "credentials"
    if any(credentials.glob("*.json")):
        return "Claude", OK, f"`ant auth login` profile found, model {config.ai_model}"
    return (
        "Claude",
        WARN,
        "Not signed in. Needed for the chat, jobs, cv and apply. "
        "Run `linkedin-spider login`.",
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
