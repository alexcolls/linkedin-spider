"""Profile parser for extracting LinkedIn profile data."""

import re
import time
from typing import Callable, List, Optional
from urllib.parse import urlparse

from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By

from linkedin_spider.core.browser import browser
from linkedin_spider.models import Profile, is_profile_url
from linkedin_spider.utils import config, logger

# Where LinkedIn sends you instead of a profile when it wants you to log in or
# prove something. Compared against the path, so /in/login-expert is unaffected.
BLOCKED_PATHS = ("/authwall", "/login", "/uas/login", "/checkpoint", "/signup")

CONNECT_BUTTONS = "main button[aria-label]"
SEND_BUTTONS = (
    "[role='dialog'] button[aria-label='Send now'], "
    "[role='dialog'] button[aria-label='Send without a note']"
)


FOLLOWERS = re.compile(r"([\d,.]+)\s+followers")


class SessionBlocked(Exception):
    """LinkedIn showed a login wall or a challenge instead of the page asked for."""


def raise_if_blocked(url: str):
    """Stop if the browser ended up on a login wall or challenge page."""
    path = urlparse(url).path
    if path.startswith(BLOCKED_PATHS):
        raise SessionBlocked(f"LinkedIn redirected to {path}")


def find_connect_button(buttons: List, name: str):
    """
    Pick the button that invites this person, and nobody else.

    Pages also show Connect buttons for other people, so this needs exactly one
    button naming them. When in doubt it returns None and no request is sent.

    Args:
        buttons: Candidate button elements
        name: Name of the person whose profile is open

    Returns:
        The matching button, or None
    """
    if not name:
        return None

    expected = f"Invite {name} to connect"
    matches = [b for b in buttons if b.get_attribute("aria-label") == expected]
    return matches[0] if len(matches) == 1 else None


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

    def connect_to_profile(self, url: str, confirm: Callable[[str, str], bool]) -> str:
        """
        Offer to send one connection request, asking a person first.

        Args:
            url: LinkedIn profile URL
            confirm: Called with (name, url). The request is sent only if it returns True.

        Returns:
            "sent", "declined", or "skipped" if no request could safely be sent

        Raises:
            SessionBlocked: If LinkedIn showed a login wall or challenge
        """
        if not is_profile_url(url):
            logger.error(f"Not a LinkedIn profile URL, not opening it: {url}")
            return "skipped"

        try:
            browser.get(url)
            self._raise_if_blocked()
            time.sleep(3)
            self._raise_if_blocked()

            name = Profile._clean_text(
                browser.driver.find_element(By.CSS_SELECTOR, "main h1").text
            )
            button = find_connect_button(
                browser.driver.find_elements(By.CSS_SELECTOR, CONNECT_BUTTONS), name
            )
            if button is None:
                logger.warning(f"No Connect button for {name or 'this person'}: {url}")
                return "skipped"

            if not confirm(name, url):
                return "declined"

            button.click()
            time.sleep(2)

            send_buttons = browser.driver.find_elements(By.CSS_SELECTOR, SEND_BUTTONS)
            if len(send_buttons) != 1:
                logger.warning(f"Couldn't find the Send button for {name}: {url}")
                return "skipped"

            send_buttons[0].click()
            logger.info(f"✅ Connection request sent to {name}")
            return "sent"

        except SessionBlocked:
            raise
        except Exception as e:
            logger.error(f"Failed to connect to {url}: {e}")
            return "skipped"


# Global profile parser instance
profile_parser = ProfileParser()
