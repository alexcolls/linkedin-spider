"""Update linkedin-spider to the latest GitHub release before it runs."""

import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path
from typing import Optional, Tuple

from linkedin_spider import __version__
from linkedin_spider.cli import display
from linkedin_spider.utils import logger

GITHUB = "https://github.com/alexcolls/linkedin-spider"
LATEST = "https://api.github.com/repos/alexcolls/linkedin-spider/releases/latest"
# Set for the restarted process, so a release with the wrong version can't loop
RESTARTED = "LINKEDIN_SPIDER_UPDATED"


def parse_version(text: str) -> Tuple[int, ...]:
    """(0, 4, 0) from "v0.4.0" or "0.4.0+local"."""
    return tuple(int(n) for n in re.findall(r"\d+", text.split("+")[0])[:3])


def installer() -> Optional[str]:
    """The tool, uv or pipx, that installed this copy from a release, if any."""
    prefix = Path(sys.prefix)
    receipt = prefix / "uv-receipt.toml"
    if receipt.is_file():
        tool = tomllib.loads(receipt.read_text(encoding="utf-8"))["tool"]
        # Installed from a checkout: that checkout is what they want to run
        local = any("directory" in r or "editable" in r for r in tool["requirements"])
        return None if local else "uv"
    metadata = prefix / "pipx_metadata.json"
    if metadata.is_file():
        package = json.loads(metadata.read_text(encoding="utf-8"))["main_package"]
        return None if Path(package["package_or_url"]).is_dir() else "pipx"
    return None


def latest_tag() -> str:
    with urllib.request.urlopen(LATEST, timeout=3) as response:
        return json.load(response)["tag_name"]


def update() -> None:
    """Install the latest release, as the installers do, and restart on it."""
    if os.environ.get(RESTARTED):
        return
    try:
        tool = installer()
        if tool is None or shutil.which(tool) is None:
            return
        tag = latest_tag()
    except Exception as e:  # Never keep anyone from running what they have
        logger.debug(f"Couldn't check for updates: {e}")
        return
    if parse_version(tag) <= parse_version(__version__):
        return

    new = tag.lstrip("v")
    # ponytail: Windows can't replace the running interpreter's files; updating
    # there needs a helper process that waits for this one to exit
    if sys.platform == "win32":
        display.warning(
            f"linkedin-spider {new} is out. Update with: "
            'powershell -ExecutionPolicy ByPass -c "irm https://raw.githubusercontent.com'
            '/alexcolls/linkedin-spider/main/install.ps1 | iex"'
        )
        return

    display.info(f"Updating linkedin-spider {__version__} → {new}")
    package = f"linkedin-spider-package[excel] @ {GITHUB}/archive/refs/tags/{tag}.zip"
    command = ["pipx", "install", "--force", package]
    if tool == "uv":
        command = ["uv", "tool", "install", "--force", "--python", ">=3.11.5", package]
    if subprocess.run(command).returncode != 0:
        display.warning(f"The update failed. Carrying on with {__version__}")
        return

    os.environ[RESTARTED] = "1"
    sys.stdout.flush()
    os.execv(sys.executable, [sys.executable, "-m", "linkedin_spider", *sys.argv[1:]])
