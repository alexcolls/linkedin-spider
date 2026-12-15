"""
Login-wall checks, and the profile parser the unsupported worker (core/worker.py)
uses. The CLI reads profiles with core/people.py.
"""

import re
from typing import Optional
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from linkedin_spider.core.browser import browser
from linkedin_spider.models import Profile, is_profile_url
from linkedin_spider.utils import config, logger

# Where LinkedIn sends you instead of a profile when it wants you to log in or
# prove something. Compared against the path, so /in/login-expert is unaffected.
BLOCKED_PATHS = ("/authwall", "/login", "/uas/login", "/checkpoint", "/signup")

FOLLOWERS = re.compile(r"([\d,.]+)\s+followers")


class SessionBlocked(Exception):
    """LinkedIn showed a login wall or a challenge instead of the page asked for."""


def raise_if_blocked(url: str):
    """Stop if the browser ended up on a login wall or challenge page."""
    path = urlparse(url).path
    if path.startswith(BLOCKED_PATHS):
        raise SessionBlocked(f"LinkedIn redirected to {path}")


class ProfileParser:
    """Parses LinkedIn profile pages to extract data."""

    def _raise_if_blocked(self):
        """Stop if the browser ended up on a login wall or challenge page."""
        raise_if_blocked(browser.current_url)

    def parse_profile(self, url: str) -> Optional[Profile]:
        """
        Parse a LinkedIn profile from URL.

        Args:
            url: LinkedIn profile URL

        Returns:
            Profile object if successful, None otherwise

        Raises:
            SessionBlocked: If LinkedIn showed a login wall or challenge
        """
        if not is_profile_url(url):
            logger.error(f"Not a LinkedIn profile URL, not opening it: {url}")
            return None

        try:
            logger.info(f"Parsing profile: {url}")

            # Navigate to profile
            browser.get(url)
            self._raise_if_blocked()

            # Random delay to mimic human behavior
            browser.random_delay()

            # Scroll to load all content
            browser.scroll_page(config.scroll_duration)
            self._raise_if_blocked()

            # A removed profile lands on /404 or similar, whose <h1> isn't a name
            path = urlparse(browser.current_url).path
            if not path.startswith("/in/"):
                logger.warning(f"Not a profile page ({path}): {url}")
                return None

            # Get page source and parse with BeautifulSoup
            html = browser.page_source
            soup = BeautifulSoup(html, "lxml")

            # Extract profile data
            profile_data = self._extract_profile_data(soup, url)

            if not profile_data["name"]:
                logger.warning(f"No profile data found on page: {url}")
                return None

            # Create Profile object
            profile = Profile(
                url=url,
                name=profile_data.get("name", ""),
                title=profile_data.get("title", ""),
                company=profile_data.get("company", ""),
                location=profile_data.get("location", ""),
                about=profile_data.get("about", ""),
                followers=profile_data.get("followers", 0),
            )

            logger.info(f"✅ Parsed: {profile.name}")
            return profile

        except SessionBlocked:
            raise
        except Exception as e:
            logger.error(f"Failed to parse {url}: {e}")
            return None

    def _extract_profile_data(self, soup: BeautifulSoup, url: str) -> dict:
        """
        Extract profile data from BeautifulSoup object.

        CSS selectors match on classes regardless of order or extra classes, which
        LinkedIn adds and removes often. Each field has the current layout first and
        older ones after it.

        Args:
            soup: BeautifulSoup object of profile page
            url: Profile URL

        Returns:
            Dictionary with profile data
        """

        def text(selector: str) -> str:
            elem = soup.select_one(selector)
            return elem.get_text(" ", strip=True) if elem else ""

        data = {
            "name": text("h1"),
            "title": text("div.text-body-medium.break-words"),
            "company": "",
            "location": text("span.text-body-small.inline.t-black--light.break-words"),
            "about": text(
                "section:has(> #about) .inline-show-more-text span[aria-hidden=true], "
                "div.pv-shared-text-with-see-more span"
            ),
            "followers": 0,
        }

        # "Current company: Acme. Click to skip to experience card"
        current = soup.select_one('button[aria-label^="Current company:"]')
        if current:
            label = str(current.get("aria-label", ""))
            data["company"] = label.split(":", 1)[1].split(". Click")[0].strip()
        else:
            data["company"] = text("h2.pv-text-details__right-panel-item-text")

        followers = soup.find(string=FOLLOWERS)
        if followers:
            match = FOLLOWERS.search(followers)
            if match:
                data["followers"] = int(re.sub(r"\D", "", match.group(1)) or 0)

        return data


# Global profile parser instance
profile_parser = ProfileParser()
