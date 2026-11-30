"""Tests for tailored CVs: grounding in the profile, page limits and files."""

import importlib
import json
import stat
from pathlib import Path

import pytest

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

    def test_unreadable_pdf_is_an_error(self):
        with pytest.raises(m.CVError):
            m.pdf_page_count(b"%PDF-1.7 compressed")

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

        path = m.build_cv(make_me(), JOB, max_pages=2)

        assert 'language "German"' in feedback[0]
        assert "3 pages" in feedback[1]
        assert path.name == "42-acme-corp-backend-engineer.pdf"
        assert path.read_bytes() == b"pdf"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert json.loads(path.with_suffix(".json").read_text())["headline"]
        assert m.find_cv("42") == path

    def test_gives_up_after_the_last_attempt(self, claude, pages):
        replies, _ = claude
        replies += [make_cv()] * m.MAX_CV_ATTEMPTS
        pages += [5] * m.MAX_CV_ATTEMPTS

        with pytest.raises(m.CVError):
            m.build_cv(make_me(), JOB, max_pages=1)


class TestFiles:
    def test_profile_round_trip_is_private(self):
        path = m.save_me(make_me())

        assert stat.S_IMODE(path.stat().st_mode) == 0o600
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

        assert stat.S_IMODE(path.stat().st_mode) == 0o600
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

        path = m.build_cv(make_me(), JOB, docx=True)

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

        path = m.build_cover_letter(make_me(), JOB)

        assert path.parent.name == "cover-letters"
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        text = path.with_suffix(".txt").read_text()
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
        monkeypatch.setattr(cv_module.ai, "ask", lambda *a, **k: make_me())

        me = m.capture_me()

        assert visited[1] == "https://www.linkedin.com/in/ana-garcia/"
        assert all("/in/ana-garcia/" in url for url in visited[1:])
        assert me.contact.links == ["https://www.linkedin.com/in/ana-garcia"]
