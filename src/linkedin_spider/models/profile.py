"""Data models for LinkedIn profiles."""

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Dict, Iterable, List, Optional
from urllib.parse import urlparse


def is_linkedin_url(url: str) -> bool:
    """Check that a URL is an http(s) page on linkedin.com, judged by its host."""
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
    except ValueError:
        return False
    return parsed.scheme in ("http", "https") and (
        host == "linkedin.com" or host.endswith(".linkedin.com")
    )


def _profile_slug(url: str) -> Optional[str]:
    """Return the /in/<slug> slug of a LinkedIn profile URL, or None if it isn't one."""
    if not is_linkedin_url(url):
        return None

    parts = [part for part in urlparse(url).path.split("/") if part]
    if len(parts) >= 2 and parts[0] == "in":
        return parts[1]
    return None


def is_profile_url(url: str) -> bool:
    """Check that a URL really is a LinkedIn profile, judged by host and path."""
    return _profile_slug(url) is not None


def normalize_profile_url(url: str) -> str:
    """
    Reduce a profile URL to https://www.linkedin.com/in/<slug>.

    Search results link the same person through country subdomains (es.linkedin.com),
    language suffixes (/in/foo/en) and tracking parameters.

    Raises:
        ValueError: If the URL is not a LinkedIn profile
    """
    slug = _profile_slug(url)
    if slug is None:
        raise ValueError(f"Not a LinkedIn profile URL: {url!r}")
    return f"https://www.linkedin.com/in/{slug}"


def unique_profile_urls(urls: Iterable[str]) -> List[str]:
    """Canonicalize profile URLs and remove duplicates, dropping anything else."""
    return list(
        dict.fromkeys(normalize_profile_url(url) for url in urls if is_profile_url(url))
    )


@dataclass
class Profile:
    """Represents a LinkedIn profile."""

    url: str
    name: str = ""
    title: str = ""
    company: str = ""
    location: str = ""
    about: str = ""
    followers: int = 0
    scraped_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        """Validate and normalize data after initialization."""
        self.url = normalize_profile_url(self.url)

        # Clean text fields
        self.name = self._clean_text(self.name)
        self.title = self._clean_text(self.title)
        self.company = self._clean_text(self.company)
        self.location = self._clean_text(self.location)
        self.about = self._clean_text(self.about)

        # Ensure followers is non-negative
        if self.followers < 0:
            self.followers = 0

    @staticmethod
    def _clean_text(text: str) -> str:
        """
        Clean and normalize text.

        Args:
            text: Raw text

        Returns:
            Cleaned text
        """
        if not text:
            return ""

        # Remove excess whitespace
        cleaned = " ".join(text.split())

        # Remove common artifacts
        cleaned = cleaned.replace("\\n", " ")
        cleaned = cleaned.replace("\\t", " ")

        return cleaned.strip()

    def to_dict(self) -> Dict:
        """
        Convert profile to dictionary.

        Returns:
            Dictionary representation
        """
        data = asdict(self)
        # Convert datetime to ISO format string
        data["scraped_at"] = self.scraped_at.isoformat()
        return data

    @classmethod
    def from_dict(cls, data: Dict) -> "Profile":
        """
        Create profile from dictionary.

        Args:
            data: Dictionary with profile data

        Returns:
            Profile instance
        """
        data = dict(data)

        # Parse datetime if it's a string
        if isinstance(data.get("scraped_at"), str):
            data["scraped_at"] = datetime.fromisoformat(data["scraped_at"])

        return cls(**data)

    def __hash__(self) -> int:
        """Hash profile by URL for deduplication."""
        return hash(self.url)

    def __eq__(self, other) -> bool:
        """Compare profiles by URL."""
        if not isinstance(other, Profile):
            return False
        return self.url == other.url
