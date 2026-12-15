"""Tests for tailored CVs: grounding in the profile, page limits and files."""

import importlib
import json
import zipfile
import zlib
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from tests.conftest import private

cv_module = importlib.import_module("linkedin_spider.core.cv")
jobs_module = importlib.import_module("linkedin_spider.core.jobs")

m = cv_module
JOB = jobs_module.Job(
    job_id="42", title="Backend Engineer", company="Acme/Corp", description="Python"
)


def make_me():
    return m.Me(
        name="Ana García",
        headline="Backend Engineer",
        location="Barcelona",
        about="I build APIs.",
        contact=m.Contact(email="ana@example.com", phone="", links=[]),
        experience=[
            m.Experience(
                company="Acme",
                title="Senior Engineer",
                start="Jan 2020",
                end="Present",
                location="Barcelona",
                description="Built APIs",
            )
        ],
        education=[
            m.Education(
                school="UPC", degree="BSc", field="CS", start="2012", end="2016"
            )
        ],
        skills=["Python"],
        languages=[m.Language(name="Spanish", proficiency="Native")],
        certifications=[],
        projects=[],
        volunteering=[],
        honors=[],
        courses=[],
    )


def make_cv(**overrides):
    fields = dict(
        language="en",
        headings=m.Headings(
            summary="Summary",
            experience="Experience",
            skills="Skills",
            education="Education",
            languages="Languages",
        ),
        headline="Backend Engineer",
        summary="Builds APIs <script>alert(1)</script>",
        experience=[
            m.Role(
                company=" acme ",
                title="senior  engineer",
                start="Jan 2020",
                end="present",
                location="",
                bullets=["Built APIs"],
            )
        ],
        skills=["Python 3"],
        education=[
            m.Education(school="UPC", degree="BSc", field="", start="2012", end="2016")
        ],
        languages=[m.Language(name="spanish", proficiency="Nativo")],
        extra_sections=[],
    )
    fields.update(overrides)
    return m.TailoredCV(**fields)


class TestGrounding:
    def test_grounded_cv_passes_despite_case_and_spacing(self):
        assert m.check_grounded(make_cv(), make_me()) == []

    def test_made_up_employer_is_caught(self):
        role = make_cv().experience[0].model_copy(update={"company": "Google"})

        problems = m.check_grounded(make_cv(experience=[role]), make_me())

        assert problems == ['role "senior  engineer" at "Google"']

    def test_stretched_dates_are_caught(self):
        role = make_cv().experience[0].model_copy(update={"start": "Jan 2015"})

        assert m.check_grounded(make_cv(experience=[role]), make_me())

    def test_made_up_degree_and_language_are_caught(self):
        cv = make_cv(
            education=[
                m.Education(
                    school="UPC", degree="PhD", field="", start="2012", end="2016"
                )
            ],
            languages=[m.Language(name="German", proficiency="C1")],
        )

        assert len(m.check_grounded(cv, make_me())) == 2


class TestPdf:
    def test_page_count_either_key_order(self):
        assert (
            m.pdf_page_count(b"1 0 obj << /Type /Pages /Kids [3 0 R] /Count 2 >>") == 2
        )
        assert m.pdf_page_count(b"<</Count 1 /Kids [3 0 R] /Type /Pages>>") == 1

    def test_page_count_in_a_compressed_object_stream(self):
        tree = zlib.compress(b"<</Type /Pages /Kids [3 0 R 4 0 R] /Count 2>>")
        pdf = b"5 0 obj <</Type /ObjStm /Filter /FlateDecode>> stream\n" + tree

        assert m.pdf_page_count(pdf + b"\nendstream") == 2

    def test_theme_profile_maps_the_cv_and_its_links(self):
        me = make_me()
        me.contact.links = [
            "linkedin.com/in/ana",
            "github.com/ana",
            "ana.dev",
            "blog.ana.dev",
        ]
        cv = make_cv(
            extra_sections=[
                m.Section(title="Certificados", items=["AWS"], kind="certifications")
            ]
        )

        profile, extra = m.theme_profile(cv, me, None)

        assert profile["contact_info"]["linkedin"] == "https://www.linkedin.com/in/ana"
        assert profile["contact_info"]["github"] == "https://github.com/ana"
        assert profile["contact_info"]["website"] == "https://ana.dev"
        assert extra == ["https://blog.ana.dev"]
        assert profile["experience"][0]["description"] == "• Built APIs"
        assert profile["certifications"] == [{"name": "AWS"}]
        assert profile["lang"] == "en"
        assert profile["labels"]["experience"] == "Experience"
        assert profile["labels"]["certifications"] == "Certificados"
        assert "contact" not in profile["labels"]  # left to the theme's English

    def test_unreadable_pdf_is_an_error(self):
        with pytest.raises(m.CVError):
            m.pdf_page_count(b"%PDF-1.7 compressed")

    def test_dates_and_languages_are_printed_in_the_cv_language(self):
        cv = make_cv(
            language="es",
            translations=[
                m.Translation(profile="Jan", cv="ene."),
                m.Translation(profile="present", cv="actualidad"),
                m.Translation(profile="spanish", cv="Español"),
            ],
        )

        html = m.render_html(cv, make_me())
        m.write_docx(cv, make_me(), Path("cv.docx"))
        with zipfile.ZipFile("cv.docx") as docx:
            word = docx.read("word/document.xml").decode()

        for text in (html, word):
            assert "ene. 2020 – actualidad" in text
            assert "Español (Nativo)" in text
        # The checked facts are still the profile's own words
        assert m.check_grounded(cv, make_me()) == []

    def test_the_header_location_is_in_the_documents_language(self):
        cv = make_cv(language="es", location="Barcelona, España")
        letter = m.CoverLetter(
            language="es",
            greeting="Hola,",
            paragraphs=["Texto"],
            closing="Saludos,",
            location="Barcelona, España",
        )

        m.write_docx(cv, make_me(), Path("cv.docx"))
        with zipfile.ZipFile("cv.docx") as docx:
            word = docx.read("word/document.xml").decode()

        for text in (
            m.render_html(cv, make_me()),
            m.render_cover_html(letter, make_me()),
            word,
        ):
            assert "Barcelona, España ·" in text

    def test_html_escapes_everything(self):
        html = m.render_html(make_cv(), make_me())

        assert "<script>" not in html
        assert "&lt;script&gt;" in html


class TestBuildCv:
    @pytest.fixture
    def claude(self, monkeypatch):
        """Script Claude's CVs; records the feedback it was given."""
        replies = []
        feedback = []

        def ask(schema, system, messages, effort="medium"):
            if len(messages) > 1:
                feedback.append(messages[-1]["content"])
            messages.append({"role": "assistant", "content": "{}"})
            return replies.pop(0)

        monkeypatch.setattr(cv_module.ai, "ask", ask)
        return replies, feedback

    @pytest.fixture
    def pages(self, monkeypatch):
        counts = []
        monkeypatch.setattr(cv_module, "html_to_pdf", lambda html: b"pdf")
        monkeypatch.setattr(cv_module, "pdf_page_count", lambda pdf: counts.pop(0))
        return counts

    def test_ungrounded_and_long_cvs_are_sent_back(self, claude, pages):
        replies, feedback = claude
        bad = make_cv(languages=[m.Language(name="German", proficiency="")])
        replies += [bad, make_cv(), make_cv()]
        pages += [3, 1]

        path = m.build_cv(
            make_me(), JOB, max_pages=2, design=False, review=False, photo=False
        )

        assert 'language "German"' in feedback[0]
        words = len(m.cv_text(make_cv()).split())
        assert f"3 pages and must fit 2. It has about {words} words" in feedback[1]
        assert f"to about {words * 2 * 9 // 30} words" in feedback[1]
        assert path.name == "42-acme-corp-backend-engineer.pdf"
        assert path.read_bytes() == b"pdf"
        assert private(path)
        assert json.loads(path.with_suffix(".json").read_text())["headline"]
        assert m.find_cv("42") == path

    def test_gives_up_after_the_last_attempt(self, claude, pages):
        replies, _ = claude
        replies += [make_cv()] * m.MAX_CV_ATTEMPTS
        pages += [5] * m.MAX_CV_ATTEMPTS

        with pytest.raises(m.CVError):
            m.build_cv(
                make_me(), JOB, max_pages=1, design=False, review=False, photo=False
            )

    def test_review_rounds_leave_every_fitting_try(self, claude, pages, monkeypatch):
        replies, _ = claude
        no = agents.Review(approved=False, issues=["More"])
        monkeypatch.setattr(cv_module.agents, "review_cv", lambda *a: no)
        replies += [make_cv()] * (agents.MAX_REVIEW_ROUNDS + m.MAX_CV_ATTEMPTS)
        pages += [2] * (m.MAX_CV_ATTEMPTS - 1) + [1]

        assert m.build_cv(
            make_me(), JOB, max_pages=1, design=False, review=True, photo=False
        )

    def test_a_theme_prints_it_in_place_of_the_designer(
        self, claude, pages, monkeypatch
    ):
        replies, _ = claude
        replies.append(make_cv())
        pages.append(1)
        monkeypatch.setattr(cv_module, "check_theme", lambda theme: None)
        monkeypatch.setattr(cv_module, "theme_pdf", lambda *a: b"themed")
        monkeypatch.setattr(
            cv_module.agents, "design_cv", lambda *a: pytest.fail("designed")
        )

        path = m.build_cv(
            make_me(), JOB, 1, design=True, review=False, photo=False, theme="modern"
        )

        assert path.read_bytes() == b"themed"

    def test_the_reviewer_reads_the_cv_without_the_postings_keywords(
        self, claude, pages, monkeypatch
    ):
        replies, _ = claude
        seen = []
        monkeypatch.setattr(
            cv_module.agents,
            "review_cv",
            lambda cv_json, *a: (
                seen.append(cv_json) or agents.Review(approved=True, issues=[])
            ),
        )
        replies.append(make_cv(keywords=["Python 3"]))
        pages.append(1)

        m.build_cv(make_me(), JOB, max_pages=1, design=False, review=True, photo=False)

        assert seen and "keywords" not in seen[0]


class TestFiles:
    def test_profile_round_trip_is_private(self):
        path = m.save_me(make_me())

        assert private(path)
        assert m.load_me() == make_me()

    def test_no_profile_yet(self):
        assert m.load_me() is None

    def test_find_cv_matches_the_whole_id(self):
        folder = Path("data/cvs")
        folder.mkdir(parents=True)
        (folder / "4212-acme.pdf").write_bytes(b"")

        assert m.find_cv("42") is None
        assert m.find_cv("4212").name == "4212-acme.pdf"


class TestWordVersion:
    def test_docx_is_valid_private_and_escaped(self):
        import zipfile
        from xml.etree import ElementTree

        path = m.write_docx(make_cv(), make_me(), Path("cv.docx"))

        assert private(path)
        with zipfile.ZipFile(path) as docx:
            assert {"[Content_Types].xml", "_rels/.rels", "word/document.xml"} <= set(
                docx.namelist()
            )
            root = ElementTree.fromstring(docx.read("word/document.xml"))
        text = "".join(root.itertext())
        assert "Builds APIs <script>alert(1)</script>" in text
        assert "Ana García" in text and "Built APIs" in text

    def test_build_cv_can_save_a_docx(self, monkeypatch):
        monkeypatch.setattr(cv_module.ai, "ask", lambda *a, **k: make_cv())
        monkeypatch.setattr(cv_module, "html_to_pdf", lambda html: b"pdf")
        monkeypatch.setattr(cv_module, "pdf_page_count", lambda pdf: 1)

        path = m.build_cv(
            make_me(), JOB, docx=True, design=False, review=False, photo=False
        )

        assert path.with_suffix(".docx").exists()


def make_letter():
    return m.CoverLetter(
        language="en",
        greeting="Dear Hiring Team,",
        paragraphs=["I build APIs.", "At Acme I <b>led</b> things."],
        closing="Kind regards,",
    )


class TestCoverLetters:
    def test_one_page_letter_is_saved_as_pdf_and_text(self, monkeypatch):
        pages = [2, 1]
        monkeypatch.setattr(cv_module.ai, "ask", lambda *a, **k: make_letter())
        monkeypatch.setattr(cv_module, "html_to_pdf", lambda html: b"pdf")
        monkeypatch.setattr(cv_module, "pdf_page_count", lambda pdf: pages.pop(0))

        path = m.build_cover_letter(make_me(), JOB, review=False, photo=False)

        assert path.parent.name == "cover-letters"
        assert private(path)
        text = path.with_suffix(".txt").read_text(encoding="utf-8")
        assert text.startswith("Dear Hiring Team,") and text.endswith("Ana García")
        assert m.find_cover_letter("42") == path
        # Cover letters are never mistaken for CVs
        assert m.find_cv("42") is None

    def test_letter_html_is_escaped(self):
        html = m.render_cover_html(make_letter(), make_me())

        assert "<b>led</b>" not in html and "&lt;b&gt;led&lt;/b&gt;" in html


class TestCaptureMe:
    def test_finds_your_profile_from_the_login(self, monkeypatch):
        from unittest.mock import MagicMock

        page = MagicMock()
        page.login_linkedin.return_value = True
        visited = []

        def get(url):
            visited.append(url)
            page.current_url = (
                "https://www.linkedin.com/in/ana-garcia/"
                if url.endswith("/in/me/")
                else url
            )

        page.get.side_effect = get
        page.driver.execute_script.return_value = "page text"
        monkeypatch.setattr(cv_module, "browser", page)
        monkeypatch.setattr(cv_module.time, "sleep", lambda _: None)
        monkeypatch.setattr(cv_module.ai, "client", lambda: None)
        ask = MagicMock(return_value=make_me())
        monkeypatch.setattr(cv_module.ai, "ask", ask)

        me = m.capture_me()

        assert visited[1] == "https://www.linkedin.com/in/ana-garcia/"
        assert all("/in/ana-garcia/" in url for url in visited[1:])
        assert me.contact.links == ["https://www.linkedin.com/in/ana-garcia"]
        # Contact details come from the profile's Contact info dialog
        contact_page = "https://www.linkedin.com/in/ana-garcia/overlay/contact-info/"
        assert visited[-1] == contact_page
        assert f'<page url="{contact_page}">' in ask.call_args.args[2][0]["content"]

    def test_no_claude_access_stops_before_the_browser(self, monkeypatch):
        import anthropic

        page = MagicMock()
        monkeypatch.setattr(cv_module, "browser", page)

        def no_credentials():
            raise anthropic.AnthropicError("Credentials file not found")

        monkeypatch.setattr(cv_module.ai, "client", no_credentials)

        with pytest.raises(cv_module.ai.AIError, match="linkedin-spider login"):
            m.capture_me()
        page.start.assert_not_called()


agents = importlib.import_module("linkedin_spider.core.agents")


class Claude:
    """Answers by schema, in order, and records what each agent was told."""

    def __init__(self, monkeypatch, **replies):
        self.replies = {name: list(items) for name, items in replies.items()}
        self.seen = []
        for module in (cv_module, agents):
            monkeypatch.setattr(module.ai, "ask", self.ask)

    def ask(self, schema, system, messages, effort="medium"):
        self.seen.append((schema.__name__, messages[-1]["content"]))
        messages.append({"role": "assistant", "content": "{}"})
        return self.replies[schema.__name__].pop(0)


@pytest.fixture
def printer(monkeypatch):
    """Fake PDF printing: records the HTML, one page each."""
    printed = []
    monkeypatch.setattr(
        cv_module, "html_to_pdf", lambda html: printed.append(html) or b"pdf"
    )
    monkeypatch.setattr(cv_module, "pdf_page_count", lambda pdf: 1)
    return printed


def design(**fields):
    values = dict(
        layout="sidebar",
        accent="#123456",
        css="h2 { color: teal; }",
        approved=False,
        notes="",
    )
    values.update(fields)
    return agents.Design(**values)


class TestReviewAgent:
    def test_reviewer_changes_go_back_to_the_writer(self, monkeypatch, printer):
        claude = Claude(
            monkeypatch,
            TailoredCV=[make_cv(), make_cv()],
            Review=[
                agents.Review(approved=False, issues=["Lead with the API work"]),
                agents.Review(approved=True, issues=[]),
            ],
        )

        m.build_cv(make_me(), JOB, design=False, review=True, photo=False)

        writer_turns = [
            content for name, content in claude.seen if name == "TailoredCV"
        ]
        assert "Lead with the API work" in writer_turns[1]

    def test_review_rounds_are_capped(self, monkeypatch, printer):
        no = agents.Review(approved=False, issues=["More"])
        Claude(
            monkeypatch,
            TailoredCV=[make_cv()] * 3,
            Review=[no] * agents.MAX_REVIEW_ROUNDS,
        )

        assert m.build_cv(make_me(), JOB, design=False, review=True, photo=False)

    def test_letter_reviewer_changes_go_back_to_the_writer(self, monkeypatch, printer):
        claude = Claude(
            monkeypatch,
            CoverLetter=[make_letter(), make_letter()],
            Review=[
                agents.Review(approved=False, issues=["Name the role"]),
                agents.Review(approved=True, issues=[]),
            ],
        )

        m.build_cover_letter(make_me(), JOB, review=True, photo=False)

        writer_turns = [
            content for name, content in claude.seen if name == "CoverLetter"
        ]
        assert "Name the role" in writer_turns[1]


class TestDesignAgent:
    def test_designer_sees_its_work_and_its_design_is_kept(self, monkeypatch, printer):
        claude = Claude(
            monkeypatch,
            TailoredCV=[make_cv()],
            Design=[
                design(
                    css="h2 { color: teal; }\n@import url(https://evil.example/x.css);"
                ),
                design(approved=True),
            ],
        )

        path = m.build_cv(make_me(), JOB, design=True, review=False, photo=False)

        assert "layout-sidebar" in printer[-1] and "#123456" in printer[-1]
        assert "evil.example" not in printer[-1]
        # The second design request showed the designer its own rendered PDF
        second = [content for name, content in claude.seen if name == "Design"][1]
        assert second[0]["type"] == "document"
        style = m.load_style("42")
        assert style.layout == "sidebar" and "@import" not in style.css
        assert path.with_name(f"{path.stem}.style.json").exists()

    def test_a_design_that_overflows_falls_back_to_plain(self, monkeypatch, printer):
        monkeypatch.setattr(
            cv_module, "pdf_page_count", lambda pdf: 1 if len(printer) == 1 else 3
        )
        Claude(monkeypatch, TailoredCV=[make_cv()], Design=[design(), design()])

        m.build_cv(make_me(), JOB, max_pages=1, design=True, review=False, photo=False)

        assert m.load_style("42") is None

    def test_sanitize_keeps_only_styling(self):
        css = "a { color: red; }\n@import 'x';\nb { background: url(http://x) }\n</style><script>"

        assert agents.sanitize_css(css) == "a { color: red; }"

    def test_letter_takes_the_cv_design_and_photo(self, monkeypatch, printer):
        Claude(
            monkeypatch,
            TailoredCV=[make_cv()],
            Design=[design(), design(approved=True)],
        )
        m.build_cv(make_me(), JOB, design=True, review=False, photo=False)
        Path("data/photo.jpg").write_bytes(b"\xff\xd8jpeg")
        Claude(monkeypatch, CoverLetter=[make_letter()])

        m.build_cover_letter(make_me(), JOB, review=False, photo=True)

        letter_html = printer[-1]
        assert "#123456" in letter_html and "doc-letter" in letter_html
        assert 'class="photo" src="data:image/jpeg;base64,' in letter_html


class TestYourApproval:
    def test_your_changes_go_back_to_the_writer(self, monkeypatch, printer):
        claude = Claude(monkeypatch, TailoredCV=[make_cv(), make_cv()])
        answers = iter(["Drop the oldest role", "y"])
        shown = []

        def approve(path, kind):
            shown.append((path.name, kind))
            return next(answers)

        m.build_cv(
            make_me(), JOB, design=False, review=False, photo=False, approve=approve
        )

        assert [kind for _, kind in shown] == ["CV", "CV"]
        assert "Drop the oldest role" in claude.seen[1][1]

    def test_no_removes_it(self, monkeypatch, printer):
        Claude(monkeypatch, TailoredCV=[make_cv()])

        with pytest.raises(m.CVError):
            m.build_cv(
                make_me(),
                JOB,
                design=False,
                review=False,
                photo=False,
                approve=lambda *_: "n",
            )
        assert m.find_cv("42") is None

    def test_a_cv_never_approved_is_written_again(self, monkeypatch, printer):
        Claude(monkeypatch, TailoredCV=[make_cv()])

        def stopped(*_):
            raise KeyboardInterrupt  # The run stopped before you answered

        with pytest.raises(KeyboardInterrupt):
            m.build_cv(
                make_me(), JOB, design=False, review=False, photo=False, approve=stopped
            )
        assert m.find_cv("42") is None

    def test_an_approved_cv_is_kept(self, monkeypatch, printer):
        Claude(monkeypatch, TailoredCV=[make_cv()])

        path = m.build_cv(
            make_me(),
            JOB,
            design=False,
            review=False,
            photo=False,
            approve=lambda *_: "y",
        )

        assert m.find_cv("42") == path


class TestPhoto:
    def test_only_linkedin_photos_are_downloaded(self, monkeypatch):
        opened = MagicMock()
        monkeypatch.setattr(cv_module.urllib.request, "urlopen", opened)

        assert m.save_photo("https://evil.example/x.jpg") is None
        assert m.save_photo(None) is None
        opened.assert_not_called()

    def test_saved_photo_is_private_and_embedded(self, monkeypatch):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"\x89PNG data"
        opened = MagicMock(return_value=response)
        monkeypatch.setattr(cv_module.urllib.request, "urlopen", opened)

        path = m.save_photo(
            "https://media.licdn.com/dms/image/v2/profile-displayphoto/x", "Chrome/1"
        )

        # LinkedIn's CDN answers Python's default user agent with a 403
        assert opened.call_args.args[0].get_header("User-agent") == "Chrome/1"
        assert private(path)
        assert m.load_photo().startswith("data:image/png;base64,")
        assert 'class="photo"' in m.render_html(
            make_cv(), make_me(), photo=m.load_photo()
        )

    def test_a_posting_that_asks_for_no_photo_gets_none(self):
        photo = "data:image/png;base64,AAAA"
        letter = m.CoverLetter(
            language="en",
            greeting="Hi,",
            paragraphs=["Text"],
            closing="Bye,",
            photo=False,
        )

        assert 'class="photo"' not in m.render_html(
            make_cv(photo=False), make_me(), photo=photo
        )
        assert 'class="photo"' not in m.render_cover_html(
            letter, make_me(), photo=photo
        )


class TestSmarterCVs:
    def test_notes_and_preferences_reach_the_writer_and_reviewer(
        self, monkeypatch, printer
    ):
        m.notes_path().parent.mkdir(parents=True, exist_ok=True)
        m.notes_path().write_text(m.NOTES_TEMPLATE + "Cut API latency by 40%\n")
        m.remember_feedback("CV", "Keep it to  one page")
        told = []
        replies = {
            "TailoredCV": [make_cv()],
            "Review": [agents.Review(approved=True, issues=[])],
        }

        def ask(schema, system, messages, effort="medium"):
            told.append((schema.__name__, system))
            messages.append({"role": "assistant", "content": "{}"})
            return replies[schema.__name__].pop(0)

        monkeypatch.setattr(cv_module.ai, "ask", ask)

        m.build_cv(make_me(), JOB, design=False, review=True, photo=False)

        assert [name for name, _ in told] == ["TailoredCV", "Review"]
        for _, system in told:
            assert "Cut API latency by 40%" in system
            assert "- CV: Keep it to one page" in system
            assert "Facts about you" not in system

    def test_your_changes_are_kept_for_later_cvs(self, monkeypatch, printer):
        Claude(monkeypatch, TailoredCV=[make_cv(), make_cv()])
        answers = iter(["No photo, and shorter", "y"])

        m.build_cv(
            make_me(),
            JOB,
            design=False,
            review=False,
            photo=False,
            approve=lambda *_: next(answers),
        )

        assert m.load_preferences() == "- CV: No photo, and shorter"
        assert private(m.preferences_path())

    def test_key_terms_are_found_as_whole_words_anywhere(self):
        cv = make_cv(
            keywords=["python 3", "Built  APIs", "BSc", "Go", "Senior Engineer"]
        )

        assert m.missing_keywords(cv) == ["Go"]

    def test_missing_key_terms_get_one_round(self, monkeypatch, printer):
        cv = make_cv(keywords=["Python 3", "Kubernetes"])
        claude = Claude(monkeypatch, TailoredCV=[cv, cv])

        assert m.build_cv(make_me(), JOB, design=False, review=False, photo=False)

        turns = [content for name, content in claude.seen if name == "TailoredCV"]
        assert len(turns) == 2
        assert "doesn't use them: Kubernetes." in turns[1]

    def test_a_similar_jobs_cv_and_design_are_reused(self, monkeypatch, printer):
        Claude(
            monkeypatch,
            TailoredCV=[make_cv()],
            Design=[design(), design(approved=True)],
        )
        jobs_module.save_job(JOB)
        m.build_cv(make_me(), JOB, design=True, review=False, photo=False)
        alike = jobs_module.Job(
            job_id="43", title="Senior Backend Engineer", company="Beta"
        )
        # No Design replies: the designer must not be asked
        claude = Claude(monkeypatch, TailoredCV=[make_cv()])

        m.build_cv(make_me(), alike, design=True, review=False, photo=False)

        assert [name for name, _ in claude.seen] == ["TailoredCV"]
        assert "<similar_cv>" in claude.seen[0][1]
        assert m.load_style("43") == m.load_style("42")

    def test_other_jobs_start_from_scratch(self, monkeypatch, printer):
        Claude(monkeypatch, TailoredCV=[make_cv()])
        jobs_module.save_job(JOB)
        m.build_cv(make_me(), JOB, design=False, review=False, photo=False)

        assert (
            m.similar_cv(jobs_module.Job(job_id="44", title="Data Scientist")) is None
        )
        assert m.similar_cv(JOB) is None
