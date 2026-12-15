"""LinkedIn Spider - A professional CLI tool for scraping LinkedIn profiles."""

from importlib.metadata import PackageNotFoundError, version

from linkedin_spider.models import Profile

try:
    __version__ = version("linkedin-spider-package")
except PackageNotFoundError:
    __version__ = "0.0.0+unknown"

__author__ = "quantium"
__description__ = (
    "Find LinkedIn jobs and people: tailored CVs, Easy Apply and personal outreach"
)

__all__ = ["Profile", "__version__"]
