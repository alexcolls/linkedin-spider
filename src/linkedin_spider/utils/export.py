"""Files that hold personal data, and the URL lists people give the tool."""

from datetime import datetime
from pathlib import Path
from typing import Any, List

from linkedin_spider.models import unique_profile_urls
from linkedin_spider.utils.config import config
from linkedin_spider.utils.logger import logger

# Text a spreadsheet would treat as a formula when it opens the file.
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n")


def neutralize_formula(value: Any) -> Any:
    """Stop spreadsheets running scraped text as a formula."""
    if isinstance(value, str) and value.startswith(FORMULA_PREFIXES):
        return "'" + value
    return value


def create_private_file(path: Path) -> Path:
    """Create a file only the owner can read: these files hold personal data."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(mode=0o600)
    path.chmod(0o600)
    return path


def load_urls(path: Path) -> List[str]:
    """
    Read profile URLs from a file with one URL per line.

    Args:
        path: File to read

    Returns:
        Canonical URLs without duplicates. Lines that aren't LinkedIn profile
        URLs are dropped, so a bad file can't send the logged-in browser elsewhere.
    """
    lines = [line.strip() for line in path.read_text(encoding="utf-8").splitlines()]
    urls = unique_profile_urls(line for line in lines if line)

    ignored = sum(1 for line in lines if line) - len(urls)
    if ignored:
        logger.warning(f"Ignored {ignored} duplicate or non-profile lines in {path}")

    return urls


def timestamped(base_name: str, extension: str) -> Path:
    """A file name in the data folder, with a timestamp unless config turns it off."""
    if config.timestamp_filenames:
        base_name += datetime.now().strftime("_%Y%m%d_%H%M%S")
    return config.data_dir / f"{base_name}.{extension}"
