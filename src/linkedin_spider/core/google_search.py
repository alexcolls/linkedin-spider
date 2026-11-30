"""Google Search scraper for finding LinkedIn profiles."""

import time
from typing import List, Optional

from selenium.common.exceptions import NoSuchElementException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys

from linkedin_spider.core.browser import browser
from linkedin_spider.models import is_profile_url, unique_profile_urls
from linkedin_spider.utils import config, logger


class GoogleSearchScraper:
    """Scrapes Google Search to find LinkedIn profile URLs."""

    def __init__(self):
        """Initialize Google Search scraper."""
        self.urls: List[str] = []

    def build_search_query(self, keywords: List[str]) -> str:
        """
        Build Google Search query for LinkedIn profiles.

        Args:
            keywords: List of keywords to search for

        Returns:
            Formatted search query
        """
        # Start with site constraint
        query = "site:linkedin.com/in/"

        # Add keywords with AND operator
        for keyword in keywords:
            query += f' AND "{keyword}"'

        return query

    def search(self, keywords: List[str], max_pages: Optional[int] = None) -> List[str]:
        """
        Search Google for LinkedIn profiles matching keywords.

        Args:
            keywords: List of keywords to search for
            max_pages: Maximum number of Google result pages to scrape.
                      If None, uses config value.

        Returns:
            List of LinkedIn profile URLs
        """
        if not keywords:
            logger.error("No keywords provided for search")
            return []

        max_pages = max_pages or config.max_search_pages
        self.urls = []

        # Build search query
        search_query = self.build_search_query(keywords)
        logger.info(f"Searching Google: {search_query}")

        try:
            # Navigate to Google
            browser.get("https://www.google.com")
            time.sleep(2)

            # Accept cookies if prompted
            try:
                cookies_button = browser.driver.find_element(By.ID, "L2AGLb")
                cookies_button.click()
                time.sleep(1)
            except Exception:
                pass  # No cookies prompt

            # Find search input
            search_input = browser.driver.find_element(By.NAME, "q")
            search_input.send_keys(search_query)
            search_input.send_keys(Keys.RETURN)
            time.sleep(3)

            # Scrape result pages
            pages_scraped = 0
            while pages_scraped < max_pages:
                page_urls = self._scrape_current_page()
                self.urls.extend(page_urls)

                logger.info(
                    f"Page {pages_scraped + 1}: Found {len(page_urls)} URLs (Total: {len(self.urls)})"
                )

                pages_scraped += 1

                # Try to go to next page
                if not self._go_to_next_page():
                    logger.info("No more result pages available")
                    break

                time.sleep(2)

            # Remove duplicates
            self.urls = unique_profile_urls(self.urls)
            logger.info(f"✅ Total unique LinkedIn URLs found: {len(self.urls)}")

            return self.urls

        except KeyboardInterrupt:
            # Ctrl+C also kills chromedriver: keep what was found, drop the browser
            browser.stop()
            self.urls = unique_profile_urls(self.urls)
            logger.warning(f"Search interrupted, keeping {len(self.urls)} URLs")
            return self.urls

        except Exception as e:
            logger.error(f"Google search failed: {e}")
            return unique_profile_urls(self.urls)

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
            time.sleep(check_interval)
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

    def _scrape_current_page(self) -> List[str]:
        """
        Scrape LinkedIn URLs from current Google results page.

        Returns:
            List of URLs found on current page
        """
        page_urls: List[str] = []

        try:
            # Check for CAPTCHA first
            if self._detect_captcha():
                self._wait_for_captcha_resolution()
                # After CAPTCHA, check again if we're still on a valid page
                if self._detect_captcha():
                    logger.error("CAPTCHA still present. Aborting page scrape.")
                    return page_urls

            # Google's class names change often, so match the links themselves
            links = browser.driver.find_elements(
                By.CSS_SELECTOR, 'a[href*="linkedin.com/in/"]'
            )

            for link in links:
                try:
                    url = link.get_attribute("href")

                    if url and is_profile_url(url):
                        page_urls.append(url)

                except Exception as e:
                    logger.debug(f"Error extracting URL from result: {e}")
                    continue

        except Exception as e:
            logger.error(f"Error scraping current page: {e}")

        return page_urls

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

    def interactive_keywords(self) -> List[str]:
        """
        Interactively collect keywords from user.

        Returns:
            List of keywords
        """
        keywords: List[str] = []

        print("\n🔍 Enter search keywords (press Enter with empty input to finish):")

        while True:
            keyword = input("  Keyword: ").strip()

            if not keyword:
                if len(keywords) == 0:
                    print("  ⚠️  You must enter at least one keyword")
                    continue
                else:
                    break

            keywords.append(keyword)
            print(f"  ✓ Added: {keyword}")

        print(f"\n📋 Your keywords: {', '.join(keywords)}")
        return keywords


# Global Google Search scraper instance
google_scraper = GoogleSearchScraper()
