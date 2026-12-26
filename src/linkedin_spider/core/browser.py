"""Browser management for LinkedIn Spider."""

import json
import os
import random
import threading
import time
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse
from urllib.request import urlopen

import websocket
from selenium import webdriver
from selenium.common.exceptions import (
    InvalidSessionIdException,
    SessionNotCreatedException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from urllib3.exceptions import HTTPError

from linkedin_spider.utils import config, logger

# How long to wait for the feed after submitting the login form. A visible browser
# gets long enough for a person to finish 2FA or a checkpoint.
LOGIN_TIMEOUT_VISIBLE = 300
LOGIN_TIMEOUT_HEADLESS = 15

# Selenium Manager, which finds the driver, sends usage stats to plausible.io unless
# told not to. It also prefers any chromedriver on PATH, which is often left over
# from an older Chrome, so have it fetch the driver matching the installed browser.
os.environ.setdefault("SE_AVOID_STATS", "true")
os.environ.setdefault("SE_SKIP_DRIVER_IN_PATH", "true")

# The login form, old and new. The new one has no name attributes and renders
# hidden copies of each field, so only visible ones count.
EMAIL_FIELD = (
    "input[name='session_key'], input[type='email'], input[autocomplete~='username']"
)
PASSWORD_FIELD = "input[name='session_password'], input[type='password']"
# The sign-in button is the first visible text button after the password field,
# whatever language it's in ("Sign in with Apple" and the like come before it).
SIGN_IN_BUTTON_JS = """
const field = arguments[0];
return [...document.querySelectorAll('button')].find(b =>
  b.offsetParent && b.innerText.trim() && !b.getAttribute('aria-label')
  && (field.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING)) || null;
"""


# Scrolls the window and every scrolling panel a screen further. Returns whether
# all are at the bottom, and their total height (it grows as more loads).
SCROLL_JS = """
const panels = [document.scrollingElement];
for (const el of document.querySelectorAll('*'))
  if (el.scrollHeight > el.clientHeight + 100 && /auto|scroll/.test(getComputedStyle(el).overflowY))
    panels.push(el);
let atBottom = true, height = 0;
for (const el of panels) {
  el.scrollTop += 1000;
  height += el.scrollHeight;
  if (el.scrollTop + el.clientHeight < el.scrollHeight - 10) atBottom = false;
}
return [atBottom, height];
"""


# Chrome closed under a run, or a command it never answered timed out
BROWSER_GONE = (InvalidSessionIdException, HTTPError)


def headless_chrome() -> webdriver.Chrome:
    """A plain, short-lived headless Chrome for printing PDFs and health checks."""
    options = Options()
    options.add_argument("--headless=new")
    if os.getenv("CHROME_NO_SANDBOX"):
        options.add_argument("--no-sandbox")
    if config.chrome_binary:
        options.binary_location = config.chrome_binary
    return webdriver.Chrome(options=options)


def _close_chrome(debugger: str):
    """
    Close the Chrome at a DevTools address, if it's still open.

    A Chrome that stopped answering chromedriver outlives quit(), and keeps
    the profile locked so the next start fails.
    """
    # ponytail: a frozen Chrome doesn't answer DevTools either; kill it by pid if that shows up
    try:
        with urlopen(f"http://{debugger}/json/version", timeout=5) as response:
            url = json.load(response)["webSocketDebuggerUrl"]
        connection = websocket.create_connection(url, timeout=5, suppress_origin=True)
        connection.send(json.dumps({"id": 1, "method": "Browser.close"}))
        connection.close()
    except Exception:
        pass  # chromedriver closed it


def is_logged_in_url(url: str) -> bool:
    """LinkedIn only shows the feed or your network to a logged-in session."""
    path = urlparse(url).path
    return path.startswith(("/feed", "/mynetwork"))


class BrowserManager:
    """Manages Selenium WebDriver instances and LinkedIn authentication."""

    def __init__(self):
        """Initialize browser manager."""
        # A Chrome driver and its WebDriverWait once start() has run, otherwise None
        self.driver: Any = None
        self.wait: Any = None
        # Set to stop a background task: its next page load or wait acts like Ctrl+C
        self.cancelled = threading.Event()

    def _check_cancelled(self):
        if self.cancelled.is_set():
            raise KeyboardInterrupt

    def create_driver(self) -> webdriver.Chrome:
        """
        Create and configure Chrome WebDriver.

        Returns:
            Configured WebDriver instance
        """
        chrome_options = Options()

        # Headless mode
        if config.headless:
            chrome_options.add_argument("--headless=new")

        # Window size
        chrome_options.add_argument(
            f"--window-size={config.window_width},{config.window_height}"
        )

        # Anti-detection options
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)

        # A profile of its own keeps the LinkedIn session between runs: log in once
        profile = config.chrome_profile
        if profile:
            Path(profile).mkdir(mode=0o700, parents=True, exist_ok=True)
            Path(profile).chmod(0o700)
            chrome_options.add_argument(f"--user-data-dir={profile}")

        # Custom user agent
        if config.user_agent:
            chrome_options.add_argument(f"user-agent={config.user_agent}")
        elif not profile:
            # Without a saved session, pick a common user agent. With one, keep
            # Chrome's real one: an account that changes OS between runs trips
            # LinkedIn's security checks.
            user_agents = [
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            ]
            chrome_options.add_argument(f"user-agent={random.choice(user_agents)}")

        # Additional stability options
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")

        # The sandbox protects a logged-in browser from the pages it loads, so only
        # environments that can't run it (containers) should turn it off.
        if os.getenv("CHROME_NO_SANDBOX"):
            chrome_options.add_argument("--no-sandbox")

        if config.chrome_binary:
            chrome_options.binary_location = config.chrome_binary

        # Selenium Manager finds or downloads a matching driver
        try:
            driver = webdriver.Chrome(options=chrome_options)
        except SessionNotCreatedException as e:
            if profile and Path(profile, "SingletonLock").is_symlink():
                raise RuntimeError(
                    f"Chrome is already open with linkedin-spider's profile ({profile}). "
                    "Close that window, or let the other run finish, and try again."
                ) from e
            raise

        # Set page load timeout
        driver.set_page_load_timeout(60)
        # A command Chrome never answers would otherwise wait forever. Chrome's
        # executor is a connection, never a URL
        driver.command_executor.client_config.timeout = 120  # type: ignore[union-attr]

        # Execute script to hide webdriver property
        driver.execute_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        )

        logger.info("Chrome WebDriver initialized")
        return driver

    def start(self) -> webdriver.Chrome:
        """
        Start browser session.

        Returns:
            WebDriver instance
        """
        if self.driver is None:
            self.driver = self.create_driver()
            self.wait = WebDriverWait(self.driver, 10)

        return self.driver

    def stop(self, now: bool = False):
        """
        Stop browser session.

        Args:
            now: Close Chrome even while a page loads. Otherwise that finishes first
        """
        if self.driver:
            debugger = self.driver.capabilities.get("goog:chromeOptions", {}).get(
                "debuggerAddress"
            )
            if now and isinstance(debugger, str):
                _close_chrome(debugger)
            try:
                self.driver.quit()
                logger.info("Browser closed")
            except Exception as e:
                logger.error(f"Error closing browser: {e}")
            finally:
                self.driver = None
                self.wait = None
            if isinstance(debugger, str):
                _close_chrome(debugger)

    def restart(self):
        """Restart browser session."""
        logger.info("Restarting browser...")
        self.stop()
        time.sleep(2)
        self.start()

    def login_linkedin(
        self, email: Optional[str] = None, password: Optional[str] = None
    ) -> bool:
        """
        Log in to LinkedIn.

        Args:
            email: LinkedIn email. If None, uses config value.
            password: LinkedIn password. If None, uses config value.

        Returns:
            True if login successful, False otherwise
        """
        if self.driver is None:
            self.start()

        email = email or config.linkedin_email
        password = password or config.linkedin_password

        try:
            self.driver.get("https://www.linkedin.com/login")
            time.sleep(2)

            # A saved session is sent straight on to the feed
            if is_logged_in_url(self.driver.current_url):
                logger.info("✅ Already logged in to LinkedIn")
                return True

            if email and password:
                logger.info("Logging in to LinkedIn...")
                email_field = WebDriverWait(self.driver, 15).until(
                    lambda driver: self._visible(EMAIL_FIELD)
                )
                email_field.clear()
                email_field.send_keys(email)
                time.sleep(random.uniform(0.5, 1.5))

                password_field = self._visible(PASSWORD_FIELD)
                if password_field is None:
                    raise RuntimeError("No password field on the login page")
                password_field.clear()
                password_field.send_keys(password)
                time.sleep(random.uniform(0.5, 1.5))

                button = self.driver.execute_script(SIGN_IN_BUTTON_JS, password_field)
                if button:
                    button.click()
                else:
                    password_field.send_keys(Keys.RETURN)
            elif config.headless:
                logger.error(
                    "Not logged in to LinkedIn. Set LINKEDIN_EMAIL and LINKEDIN_PASSWORD, "
                    "or log in once with headless: false"
                )
                return False
            else:
                logger.info(
                    "Log in to LinkedIn in the browser window. The session is kept, "
                    "so you only do this once."
                )

            timeout = (
                LOGIN_TIMEOUT_HEADLESS if config.headless else LOGIN_TIMEOUT_VISIBLE
            )
            logger.info(
                f"Waiting up to {timeout}s for the feed. Complete any 2FA or "
                "verification in the browser window."
            )

            def logged_in(driver: Any) -> bool:
                self._check_cancelled()  # A task can be stopped while it waits here
                return is_logged_in_url(driver.current_url)

            try:
                WebDriverWait(self.driver, timeout).until(logged_in)
            except TimeoutException:
                logger.warning(
                    "LinkedIn login failed - check for CAPTCHA or verification"
                )
                return False

            logger.info("✅ LinkedIn login successful")
            return True

        except Exception as e:
            logger.error(f"LinkedIn login failed: {e}")
            logger.debug("Login error details", exc_info=True)
            return False

    def _visible(self, selector: str) -> Any:
        """The first element matching selector that's actually shown, or None."""
        for element in self.driver.find_elements(By.CSS_SELECTOR, selector):
            if element.is_displayed():
                return element
        return None

    def scroll_page(self, duration: int = 15):
        """
        Scroll to the bottom to load what a page draws late: the window and any
        panel that scrolls by itself, as LinkedIn's newer pages do. Stops early
        once everything is at the bottom and nothing more loads.

        Args:
            duration: The longest to scroll (in seconds)
        """
        if self.driver is None:
            return

        deadline = time.time() + duration
        last_height = None
        while time.time() < deadline:
            try:
                at_bottom, height = self.driver.execute_script(SCROLL_JS)
            except Exception as e:
                logger.debug(f"Scroll error: {e}")
                break
            if at_bottom and height == last_height:
                break
            last_height = height
            time.sleep(2)

    def random_delay(
        self, min_seconds: Optional[int] = None, max_seconds: Optional[int] = None
    ):
        """
        Wait for a random amount of time.

        Args:
            min_seconds: Minimum delay. If None, uses config value.
            max_seconds: Maximum delay. If None, uses config value.
        """
        min_delay = config.min_delay if min_seconds is None else min_seconds
        max_delay = config.max_delay if max_seconds is None else max_seconds

        # A max below the min is a config mistake: honour the larger minimum
        delay = random.uniform(min_delay, max(min_delay, max_delay))
        logger.debug(f"Waiting {delay:.1f} seconds...")
        self.cancelled.wait(delay)
        self._check_cancelled()

    def get(self, url: str):
        """
        Navigate to URL.

        Args:
            url: URL to navigate to
        """
        self._check_cancelled()
        if self.driver is None:
            self.start()

        try:
            self.driver.get(url)
        except BROWSER_GONE:
            # Chrome died under the run (out of memory, say): a page load
            # starts afresh anyway, and the profile keeps the login
            logger.warning("The browser closed or stopped answering: opening it again")
            self.stop()
            self.start()
            self.driver.get(url)
        except Exception as e:
            logger.error(f"Error navigating to {url}: {e}")
            raise

    @property
    def page_source(self) -> str:
        """Get current page source."""
        if self.driver is None:
            return ""
        return self.driver.page_source

    @property
    def current_url(self) -> str:
        """Get current URL."""
        if self.driver is None:
            return ""
        return self.driver.current_url


# Global browser manager instance
browser = BrowserManager()
