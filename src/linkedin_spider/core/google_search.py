"""Google Search scraper for finding LinkedIn profiles."""

import time
from typing import Dict, Iterator, Optional

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from linkedin_spider.core.browser import browser
from linkedin_spider.models import is_profile_url, normalize_profile_url
from linkedin_spider.utils import config, logger

# Each LinkedIn profile link on a result page, with what its result shows: the
# title ("Name - Headline - Employer | LinkedIn") and the snippet under it
RESULTS_JS = """
return [...document.querySelectorAll('a[href*="linkedin.com/in/"]')].map(a => {
  const box = a.closest('div.g, div.MjjYud, [data-hveid]') || a;
  return [a.href, box.innerText.replace(/\\s+/g, ' ').trim().slice(0, 300)];
});
"""


class GoogleSearchScraper:
    """Searches Google for LinkedIn profiles."""

    def search(
        self, query: str, max_pages: Optional[int] = None
    ) -> Iterator[Dict[str, str]]:
        """
        Search Google, yielding the LinkedIn profiles on each result page.

        Args:
            query: The search, e.g. site:linkedin.com/in ("doctor" OR "médico") Barcelona
            max_pages: Result pages to read at most. If None, uses config value.

        Yields:
            {canonical profile URL: what its result shows}, one dict per page.
            Stops at the last page, or when Google can't be read (logged).
        """
        max_pages = max_pages or config.max_search_pages
        logger.info(f"Searching Google: {query}")

        try:
            browser.get("https://www.google.com")
            time.sleep(2)

            # Accept cookies if prompted
            try:
                browser.driver.find_element(By.ID, "L2AGLb").click()
                time.sleep(1)
            except Exception:
                pass  # No cookies prompt

            search_input = browser.driver.find_element(By.NAME, "q")
            search_input.send_keys(query)
            search_input.send_keys(Keys.RETURN)
            time.sleep(3)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            logger.error(f"Google search failed: {e}")
            return

        for page in range(1, max_pages + 1):
            results = self._scrape_current_page()
            logger.info(f"Page {page}: {len(results)} profiles")
            yield results

            if page == max_pages or not self._go_to_next_page():
                return
            time.sleep(2)

    def _detect_captcha(self) -> bool:
        """
        Detect if Google is showing a CAPTCHA.

        Returns:
            True if CAPTCHA detected, False otherwise
        """
        try:
            # Only Google's block page and an actual challenge count. Page text doesn't:
            # results for a search about CAPTCHAs contain the word too.
            if "/sorry/" in browser.driver.current_url:
                return True

            return bool(
                browser.driver.find_elements(
                    By.CSS_SELECTOR, "iframe[src*='recaptcha']"
                )
            )

        except Exception as e:
            logger.debug(f"Error detecting CAPTCHA: {e}")
            return False

    def _wait_for_captcha_resolution(self):
        """
        Wait for user to resolve CAPTCHA.
        Automatically detects when CAPTCHA is resolved.
        """
        if config.headless:
            logger.error(
                "CAPTCHA shown, but nobody can solve it in a headless browser."
            )
            return

        logger.warning("⚠️  CAPTCHA detected! Please solve it in the browser window.")
        print("\n" + "=" * 60)
        print("⚠️  CAPTCHA DETECTED")
        print("=" * 60)
        print("Google has shown a CAPTCHA challenge.")
        print("Please solve it in the browser window that opened.")
        print("")
        print("Waiting for CAPTCHA resolution...")
        print("(The script will continue automatically once solved)")
        print("=" * 60 + "\n")

        # Poll for CAPTCHA resolution
        max_wait_time = 300  # 5 minutes max
        check_interval = 2  # Check every 2 seconds
        elapsed_time = 0

        while elapsed_time < max_wait_time:
            browser.random_delay(check_interval, check_interval)
            elapsed_time += check_interval

            # Check if CAPTCHA is still present
            if not self._detect_captcha():
                print("\n" + "=" * 60)
                print("✅ CAPTCHA RESOLVED!")
                print("=" * 60 + "\n")
                logger.info("CAPTCHA resolved - continuing...")
                time.sleep(2)  # Give page time to fully load
                return

            # Show progress every 10 seconds
            if elapsed_time % 10 == 0:
                print(f"  Still waiting... ({elapsed_time}s elapsed)")

        # Timeout reached
        logger.warning("CAPTCHA resolution timeout - attempting to continue anyway")
        print("\n⚠️  Timeout waiting for CAPTCHA resolution")
        print("Attempting to continue...\n")

    def _scrape_current_page(self) -> Dict[str, str]:
        """The LinkedIn profiles on the current result page, and what each shows."""
        found: Dict[str, str] = {}

        try:
            # Check for CAPTCHA first
            if self._detect_captcha():
                self._wait_for_captcha_resolution()
                # After CAPTCHA, check again if we're still on a valid page
                if self._detect_captcha():
                    logger.error("CAPTCHA still present. Aborting page scrape.")
                    return found

            # Google's class names change often, so match the links themselves
            for href, text in browser.driver.execute_script(RESULTS_JS) or []:
                if href and is_profile_url(href):
                    found.setdefault(normalize_profile_url(href), text)

        except Exception as e:
            logger.error(f"Error scraping current page: {e}")

        return found

    def _go_to_next_page(self) -> bool:
        """
        Navigate to next Google results page.

        Returns:
            True if successful, False otherwise
        """
        try:
            # Check for CAPTCHA before clicking next
            if self._detect_captcha():
                self._wait_for_captcha_resolution()

            # Try to find next button
            try:
                next_button = browser.driver.find_element(By.ID, "pnnext")
            except NoSuchElementException:
                logger.debug("Next button not found - end of results")
                return False

            # Click next button
            try:
                next_button.click()
                time.sleep(3)  # Wait for page load
            except Exception as e:
                logger.error(f"Failed to click next button: {e}")
                return False

            # Check for CAPTCHA after navigation
            if self._detect_captcha():
                self._wait_for_captcha_resolution()

            return True

        except Exception as e:
            logger.error(f"Error navigating to next page: {e}")
            return False


# Global Google Search scraper instance
google_scraper = GoogleSearchScraper()
