"""Tests for reading profile pages and Google results, using fixture HTML."""

import importlib
from unittest.mock import MagicMock

import pytest
from bs4 import BeautifulSoup

from linkedin_spider.core.browser import BrowserManager
from linkedin_spider.utils.logger import logger

# core/__init__.py replaces this submodule name with an instance
parser_module = importlib.import_module("linkedin_spider.core.profile_parser")
search_module = importlib.import_module("linkedin_spider.core.google_search")

SessionBlocked = parser_module.SessionBlocked
parser = parser_module.profile_parser
search = search_module.google_scraper

URL = "https://www.linkedin.com/in/ana"

PROFILE_HTML = """
<main>
  <h1>Ana García</h1>
  <div class="text-body-medium break-words">Staff Engineer</div>
  <h2 class="pv-text-details__right-panel-item-text hoverable-link-text break-words text-body-small inline">Acme</h2>
  <span class="text-body-small inline t-black--light break-words">Madrid, Spain</span>
  <div class="pv-shared-text-with-see-more t-14 t-normal t-black display-flex align-items-center"><span>Builds things.</span></div>
  <p class="pvs-header__subtitle text-body-small"><span>1,234 followers</span></p>
</main>
"""


def fake_browser(page_source=PROFILE_HTML, current_url=URL):
    return MagicMock(page_source=page_source, current_url=current_url)


class TestExtractProfileData:
    def test_reads_every_field(self):
        data = parser._extract_profile_data(BeautifulSoup(PROFILE_HTML, "lxml"), URL)

        assert data == {
            "name": "Ana García",
            "title": "Staff Engineer",
            "company": "Acme",
            "location": "Madrid, Spain",
            "about": "Builds things.",
            "followers": 1234,
        }

    def test_location_is_not_mistaken_for_company(self):
        html = '<span class="text-body-small inline t-black--light break-words">Madrid</span>'

        data = parser._extract_profile_data(BeautifulSoup(html, "lxml"), URL)

        assert data["company"] == ""
        assert data["location"] == "Madrid"

    def test_reads_the_current_layout(self):
        html = """
        <main>
          <h1>Ana García</h1>
          <div class="break-words text-body-medium extra">Staff Engineer</div>
          <button aria-label="Current company: Acme Corp. Click to skip to experience card">Acme Corp</button>
          <section><div id="about"></div>
            <div class="inline-show-more-text"><span aria-hidden="true">Builds things.</span>
            <span class="visually-hidden">Builds things.</span></div>
          </section>
          <p><span>2.345 followers</span></p>
        </main>
        """

        data = parser._extract_profile_data(BeautifulSoup(html, "lxml"), URL)

        assert data["title"] == "Staff Engineer"
        assert data["company"] == "Acme Corp"
        assert data["about"] == "Builds things."
        assert data["followers"] == 2345


class TestParseProfile:
    def test_returns_profile(self, monkeypatch):
        monkeypatch.setattr(parser_module, "browser", fake_browser())

        profile = parser.parse_profile(URL)

        assert profile.name == "Ana García"
        assert profile.url == URL

    @pytest.mark.parametrize(
        "blocked_url",
        [
            "https://www.linkedin.com/authwall?trk=x",
            "https://www.linkedin.com/login",
            "https://www.linkedin.com/uas/login",
            "https://www.linkedin.com/checkpoint/challenge/abc",
            "https://www.linkedin.com/signup/cold-join",
        ],
    )
    def test_login_wall_raises_instead_of_saving_a_profile(
        self, monkeypatch, blocked_url
    ):
        html = "<h1>Join LinkedIn</h1>"
        monkeypatch.setattr(parser_module, "browser", fake_browser(html, blocked_url))

        with pytest.raises(SessionBlocked):
            parser.parse_profile(URL)

    def test_profile_whose_slug_looks_blocked_is_fine(self, monkeypatch):
        url = "https://www.linkedin.com/in/login"
        monkeypatch.setattr(parser_module, "browser", fake_browser(current_url=url))

        assert parser.parse_profile(url).name == "Ana García"

    def test_error_page_is_not_a_profile(self, monkeypatch):
        page = fake_browser(
            "<h1>This page doesn't exist</h1>", "https://www.linkedin.com/404/"
        )
        monkeypatch.setattr(parser_module, "browser", page)

        assert parser.parse_profile(URL) is None

    def test_page_without_a_name_is_a_failure(self, monkeypatch):
        monkeypatch.setattr(parser_module, "browser", fake_browser("<html></html>"))

        assert parser.parse_profile(URL) is None

    def test_browser_errors_are_a_failure(self, monkeypatch):
        browser = fake_browser()
        browser.get.side_effect = RuntimeError("chrome crashed [/x]")
        monkeypatch.setattr(parser_module, "browser", browser)

        assert parser.parse_profile(URL) is None

    def test_non_profile_url_is_never_opened(self, monkeypatch):
        browser = fake_browser()
        monkeypatch.setattr(parser_module, "browser", browser)

        assert parser.parse_profile("https://evil.example/in/x") is None
        browser.get.assert_not_called()


class TestGoogleSearch:
    def test_word_captcha_in_results_is_not_a_captcha(self, monkeypatch):
        browser = MagicMock()
        browser.driver.current_url = "https://www.google.com/search?q=captcha+engineer"
        browser.driver.page_source = "<html>CAPTCHA engineer, unusual traffic</html>"
        browser.driver.find_elements.return_value = []
        monkeypatch.setattr(search_module, "browser", browser)

        assert search._detect_captcha() is False

    def test_block_page_is_a_captcha(self, monkeypatch):
        browser = MagicMock()
        browser.driver.current_url = "https://www.google.com/sorry/index?continue=x"
        monkeypatch.setattr(search_module, "browser", browser)

        assert search._detect_captcha() is True

    def test_recaptcha_iframe_is_a_captcha(self, monkeypatch):
        browser = MagicMock()
        browser.driver.current_url = "https://www.google.com/search?q=x"
        browser.driver.find_elements.return_value = [MagicMock()]
        monkeypatch.setattr(search_module, "browser", browser)

        assert search._detect_captcha() is True

    def test_headless_doesnt_wait_for_a_captcha(self, monkeypatch):
        monkeypatch.setenv("HEADLESS", "true")
        sleep = MagicMock()
        monkeypatch.setattr(search_module.time, "sleep", sleep)

        search._wait_for_captcha_resolution()

        sleep.assert_not_called()

    def test_a_task_can_be_stopped_while_a_captcha_waits(self, monkeypatch):
        browser = BrowserManager()
        browser.cancelled.set()
        monkeypatch.setattr(search_module, "browser", browser)

        with pytest.raises(KeyboardInterrupt):
            search._wait_for_captcha_resolution()

    def test_results_keep_only_linkedin_profiles(self, monkeypatch):
        browser = MagicMock()
        browser.driver.current_url = "https://www.google.com/search?q=x"
        browser.driver.find_elements.return_value = []
        browser.driver.execute_script.return_value = [
            ["https://es.linkedin.com/in/ana", "Ana García - Médico | LinkedIn"],
            ["https://www.linkedin.com/in/ana/", "Ana again"],
            ["https://evil.example/?u=linkedin.com/in/x", "x"],
            ["https://www.google.com/search?q=site:linkedin.com/in/", "y"],
        ]
        monkeypatch.setattr(search_module, "browser", browser)

        assert search._scrape_current_page() == {
            "https://www.linkedin.com/in/ana": "Ana García - Médico | LinkedIn"
        }

    def test_yields_each_page_until_the_last(self, monkeypatch):
        monkeypatch.setattr(search_module, "browser", MagicMock())
        monkeypatch.setattr(search_module.time, "sleep", MagicMock())
        pages = iter([{"https://www.linkedin.com/in/a": "A"}, {}])
        monkeypatch.setattr(search, "_scrape_current_page", lambda: next(pages))
        monkeypatch.setattr(
            search, "_go_to_next_page", MagicMock(side_effect=[True, False])
        )

        assert list(search.search("q", 5)) == [
            {"https://www.linkedin.com/in/a": "A"},
            {},
        ]

    def test_stops_after_max_pages(self, monkeypatch):
        monkeypatch.setattr(search_module, "browser", MagicMock())
        monkeypatch.setattr(search_module.time, "sleep", MagicMock())
        monkeypatch.setattr(search, "_scrape_current_page", lambda: {})
        next_page = MagicMock(return_value=True)
        monkeypatch.setattr(search, "_go_to_next_page", next_page)

        assert len(list(search.search("q", 2))) == 2
        assert next_page.call_count == 1


def test_logging_bracket_text_doesnt_raise():
    logger.error("Failed: selenium said [/div] boom")
