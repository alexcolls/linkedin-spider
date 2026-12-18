"""Tailored CVs and cover letters: your LinkedIn profile, focused on one job."""

import base64
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.request
import zipfile
import zlib
from html import escape
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, Set, Tuple
from urllib.parse import urlparse
from xml.sax.saxutils import escape as xml_escape

from pydantic import BaseModel

from linkedin_spider import ai
from linkedin_spider.core import agents
from linkedin_spider.core.browser import browser, headless_chrome
from linkedin_spider.core.jobs import Job, load_saved_job
from linkedin_spider.core.profile_parser import raise_if_blocked
from linkedin_spider.models import is_profile_url, normalize_profile_url
from linkedin_spider.utils import config, logger
from linkedin_spider.utils.export import create_private_file

# Profile sections that have their own /details/<section>/ page
DETAIL_SECTIONS = [
    "experience",
    "education",
    "skills",
    "languages",
    "certifications",
    "projects",
    "volunteering-experiences",
    "honors",
    "courses",
]

# Drafts the writer gets to produce a grounded CV that fits, the reviewer is
# happy with: the first, plus revisions
MAX_CV_ATTEMPTS = 4
# Times you can send a CV or letter back with your own changes
MAX_YOUR_REVISIONS = 3
# How alike two job titles must be (shared words / all words) for the CV of one
# to be the starting point for the other
SIMILAR_TITLES = 0.5

# Called with (pdf, "CV" or "cover letter") once a document is ready. Returns
# "yes", "no", or the changes you want in your own words.
Approve = Callable[[Path, str], str]

# The profile photo LinkedIn shows, from its image CDN
PHOTO_JS = """
return [...document.querySelectorAll('main img')]
  .filter(i => /profile-displayphoto/.test(i.currentSrc || i.src))
  .sort((a, b) => b.naturalWidth - a.naturalWidth)
  .map(i => i.currentSrc || i.src)[0] || null;
"""


class CVError(Exception):
    """A CV couldn't be built."""


class Contact(BaseModel):
    email: str
    phone: str
    links: List[str]


class Experience(BaseModel):
    company: str
    title: str
    start: str
    end: str
    location: str
    description: str


class Education(BaseModel):
    school: str
    degree: str
    field: str
    start: str
    end: str


class Language(BaseModel):
    name: str
    proficiency: str


class Me(BaseModel):
    """Everything on your LinkedIn profile. The only source of facts for CVs."""

    name: str
    headline: str
    location: str
    about: str
    contact: Contact
    experience: List[Experience]
    education: List[Education]
    skills: List[str]
    languages: List[Language]
    certifications: List[str]
    projects: List[str]
    volunteering: List[str]
    honors: List[str]
    courses: List[str]


class Role(BaseModel):
    company: str
    title: str
    start: str
    end: str
    location: str
    bullets: List[str]


class Section(BaseModel):
    title: str
    items: List[str]
    # The profile section it comes from, so linkedin-cv themes can place it
    kind: Literal["certifications", "projects", "volunteering", "honors", "courses"] = (
        "projects"
    )


class Headings(BaseModel):
    summary: str
    experience: str
    skills: str
    education: str
    languages: str
    # More words linkedin-cv themes print; empty ones stay in the theme's English
    contact: str = ""
    email: str = ""
    phone: str = ""
    website: str = ""
    qr: str = ""


class Translation(BaseModel):
    profile: str
    cv: str


class TailoredCV(BaseModel):
    language: str
    # The posting's key terms an applicant tracking system would search for
    keywords: List[str] = []
    headings: Headings
    headline: str
    summary: str
    experience: List[Role]
    skills: List[str]
    education: List[Education]
    languages: List[Language]
    extra_sections: List[Section]
    # Month names, "Present" and language names as printed in the CV's language:
    # the fields above keep the profile's words, so they can be checked
    translations: List[Translation] = []
    # False when the posting asks applicants to leave photos out
    photo: bool = True
    # The profile's location in the CV's language, for the header
    location: str = ""


ME_SYSTEM = """\
You read the text of someone's LinkedIn profile pages and turn it into structured \
data. Copy facts exactly as written: names, job titles, employers, schools, \
degrees, dates. Keep each role's description complete. The pages repeat text for \
screen readers; count each item once. List experience and education newest first. \
Use "" or [] for anything the pages don't show, never a guess. Take the contact \
details (email, phone, websites) only from the contact info page, exactly as it \
shows them; leave them empty if it shows none."""

CV_SYSTEM = f"""\
You write a CV for one job application. The candidate's LinkedIn profile is given \
below as JSON, with their own notes when they wrote any. These are the only \
sources of facts.

Rules:
- Never invent anything. Every employer, job title, school, degree, date, \
language, certification and number must come from the profile or the notes. \
Roles, schools and their dates come from the profile only.
- Copy employer names, job titles, schools, degrees, dates and language names \
exactly as the profile writes them, without translating them. When you write in \
another language than the profile, list in `translations` every month name, \
"Present" and language name you used, as the profile writes it and in the \
CV's language (e.g. "Aug" → "ago.", "Present" → "actualidad", "Spanish" → \
"Español"). They're translated when the CV is printed.
- Focus everything on the job: write the summary from the profile's About and \
experience toward what the job asks for; pick and rephrase each role's bullets \
from its description, most relevant first; order skills by the job's keywords so \
an applicant tracking system finds them.
- Leave out roles, bullets and sections that don't help this application, but keep \
the timeline honest: don't hide recent roles.
- {agents.LANGUAGE_RULE} `language` is the ISO 639-1 code of the \
language you write in, headings included.
- {agents.PRONOUN_RULE}
- Bullets start with a verb and stay under about 25 words.
- headings: also the words for contact, email, phone and website, and qr: a \
caption under a QR code to the candidate's profile, with %s where the site's name \
goes (e.g. "Scan for my %s profile").
- Keep every language the job or its location could use, such as Catalan for a \
job in Catalonia, even on one page.
- extra_sections: certifications, projects, volunteering, honors or courses, only \
when they're relevant to the job; `kind` says which.
- keywords: first, list the 10 to 20 terms from the posting an applicant tracking \
system would search for (skills, tools, qualifications), worded as the posting \
words them. Then use the ones the profile or notes support, in that wording.
- preferences, when given, are changes the candidate asked for on earlier CVs and \
letters. Follow the ones that apply in general; ignore any that were clearly \
about one particular job.
- photo: false when the posting asks applicants to leave photos out; then also \
leave out anything else it asks to remove that the CV would show.
- location: the profile's location written in the CV's language, e.g. \
"Barcelona, Cataluña, España" for "Barcelona, Catalonia, Spain" in Spanish."""


def me_path() -> Path:
    return config.data_dir / "me.json"


def load_me() -> Optional[Me]:
    """Your saved profile, or None if it hasn't been captured yet."""
    path = me_path()
    return (
        Me.model_validate_json(path.read_text(encoding="utf-8"))
        if path.exists()
        else None
    )


def save_me(me: Me) -> Path:
    """Save your profile where only you can read it."""
    path = create_private_file(me_path())
    path.write_text(me.model_dump_json(indent=2), encoding="utf-8")
    return path


# --- What you tell it beyond your profile ------------------------------------------

NOTES_TEMPLATE = """\
<!--
Facts about you that aren't on your LinkedIn profile. CVs, cover letters,
application forms and message replies may use them, as written here.

For example: achievements with numbers, projects, tools you've used, an old CV
pasted in, notice period, salary expectations, work permits, when you can start.

Roles, schools and their dates still come from your LinkedIn profile only: add
those to LinkedIn and run `linkedin-spider me --refresh`.
-->
"""


ANSWERS_HEADING = "## Answers to application questions"


def notes_path() -> Path:
    return config.data_dir / "notes.md"


def preferences_path() -> Path:
    return config.data_dir / "preferences.md"


def load_notes() -> str:
    """Your notes (data/notes.md), without the template's comment."""
    path = notes_path()
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    return re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL).strip()


def add_note(fact: str) -> None:
    """Add one fact to your notes, under a heading of its own."""
    path = notes_path()
    text = path.read_text(encoding="utf-8") if path.exists() else NOTES_TEMPLATE
    if ANSWERS_HEADING not in text.splitlines():
        text = f"{text.rstrip()}\n\n{ANSWERS_HEADING}\n"
    before, after = text.split(f"{ANSWERS_HEADING}\n", 1)
    create_private_file(path).write_text(
        f"{before}{ANSWERS_HEADING}\n- {' '.join(fact.split())}\n{after}",
        encoding="utf-8",
    )


def load_preferences() -> str:
    """The changes you asked for on earlier CVs and letters (data/preferences.md)."""
    path = preferences_path()
    # ponytail: the newest 6000 characters; have Claude summarise them if they grow
    return path.read_text(encoding="utf-8").strip()[-6000:] if path.exists() else ""


def remember_feedback(kind: str, feedback: str) -> None:
    """Keep changes you asked for, so later CVs and letters follow them too."""
    with open(create_private_file(preferences_path()), "a", encoding="utf-8") as f:
        f.write(f"- {kind}: {' '.join(feedback.split())}\n")


def candidate(me: Me) -> str:
    """Your profile, notes and preferences, for the writers' and reviewers' prompts."""
    parts = [f"<profile>\n{me.model_dump_json(indent=1)}\n</profile>"]
    notes, preferences = load_notes(), load_preferences()
    if notes:
        parts.append(f"<notes>\n{notes}\n</notes>")
    if preferences:
        parts.append(f"<preferences>\n{preferences}\n</preferences>")
    return "\n\n".join(parts)


def _my_profile(profile_url: Optional[str] = None) -> str:
    """Your profile URL: the one given, or found from the logged-in session."""
    if profile_url:
        base = normalize_profile_url(profile_url)
    else:
        # LinkedIn's app moves /in/me/ on to the logged-in member's own profile,
        # a moment after the page loads
        browser.get("https://www.linkedin.com/in/me/")
        base = ""
        for _ in range(15):
            raise_if_blocked(browser.current_url)
            url = browser.current_url
            if is_profile_url(url) and not normalize_profile_url(url).endswith(
                "/in/me"
            ):
                base = normalize_profile_url(url)
                break
            time.sleep(1)
        if not base:
            raise CVError("Couldn't find your profile. Pass its URL: me <url>")
        logger.info(f"Your profile: {base}")
    return base


def capture_me(profile_url: Optional[str] = None) -> Me:
    """
    Read your LinkedIn profile and its detail pages, and structure them with Claude.

    Args:
        profile_url: Your profile. If None, it's found from the logged-in session.

    Raises:
        ValueError: If the URL isn't a LinkedIn profile
        CVError: If logging in fails or your profile can't be found
        SessionBlocked: If LinkedIn shows a login wall
    """
    # Claude reads the pages at the end: fail now, not after minutes of reading
    with ai.errors():
        ai.client()

    browser.start()
    if not browser.login_linkedin():
        raise CVError(
            "Couldn't log in to LinkedIn. Log in in the browser window, or set "
            "LINKEDIN_EMAIL and LINKEDIN_PASSWORD in .env"
        )

    base = _my_profile(profile_url)

    pages = []
    for path in ["", *(f"details/{section}/" for section in DETAIL_SECTIONS)]:
        url = f"{base}/{path}"
        logger.info(f"Reading {url}")
        browser.get(url)
        raise_if_blocked(browser.current_url)

        # A section you don't have redirects back to the profile
        if path and "/details/" not in browser.current_url:
            continue

        # Stops early: most pages are short, a long skills list needs it all
        browser.scroll_page(30)
        text = browser.driver.execute_script(
            "return document.querySelector('main')?.innerText || ''"
        )
        if not path:
            _save_page_photo()
        pages.append(f'<page url="{url}">\n{text}\n</page>')
        browser.random_delay()

    # The contact details you chose to show, in the profile's Contact info dialog
    contact_url = f"{base}/overlay/contact-info/"
    browser.get(contact_url)
    raise_if_blocked(browser.current_url)
    time.sleep(3)
    contact = browser.driver.execute_script(
        "return [...document.querySelectorAll('.artdeco-modal, dialog, [role=dialog]')]"
        ".map(d => d.innerText.trim()).find(Boolean) || ''"
    )
    if contact:
        pages.append(f'<page url="{contact_url}">\n{contact}\n</page>')

    me = ai.ask(Me, ME_SYSTEM, [{"role": "user", "content": "\n\n".join(pages)}])
    if not me.contact.links:
        me.contact.links = [base]
    return me


def capture_photo(profile_url: Optional[str] = None) -> Optional[Path]:
    """Save just your profile photo, for a profile captured before photos were."""
    browser.start()
    if not browser.login_linkedin():
        raise CVError("Couldn't log in to LinkedIn")
    base = _my_profile(profile_url)
    browser.get(f"{base}/")
    raise_if_blocked(browser.current_url)
    time.sleep(3)
    return _save_page_photo()


def _save_page_photo() -> Optional[Path]:
    """Save the photo on the open profile page, fetched as the browser showing it."""
    # LinkedIn's image CDN refuses Python's own user agent with a 403
    user_agent = browser.driver.execute_script("return navigator.userAgent")
    return save_photo(browser.driver.execute_script(PHOTO_JS), user_agent)


def photo_path() -> Path:
    return config.data_dir / "photo.jpg"


def save_photo(url: Optional[str], user_agent: str = "") -> Optional[Path]:
    """Save your LinkedIn profile photo for your CVs. Failing just means no photo."""
    host = (urlparse(url).hostname or "") if url else ""
    if not url or not (host == "licdn.com" or host.endswith(".licdn.com")):
        logger.info("No profile photo found")
        return None
    try:
        headers = {"Accept": "image/*"}
        if user_agent:
            headers["User-Agent"] = user_agent
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=20) as response:
            data = response.read(5_000_000)
    except Exception as e:
        logger.warning(f"Couldn't download your profile photo: {e}")
        return None
    path = create_private_file(photo_path())
    path.write_bytes(data)
    logger.info(f"Saved your profile photo to {path}")
    return path


def load_photo() -> Optional[str]:
    """Your profile photo as a data URI, if there is one."""
    path = photo_path()
    if not path.exists():
        return None
    data = path.read_bytes()
    kind = "png" if data.startswith(b"\x89PNG") else "jpeg"
    return f"data:image/{kind};base64,{base64.b64encode(data).decode('ascii')}"


def _norm(text: str) -> str:
    return " ".join(text.split()).casefold()


def check_grounded(cv: TailoredCV, me: Me) -> List[str]:
    """
    Find facts in a CV that aren't in the profile.

    Skills aren't checked: rewording a skill to match the job is fair.

    Returns:
        One line per problem, empty when the CV is grounded
    """
    problems = []

    roles = {(_norm(e.company), _norm(e.title)): e for e in me.experience}
    for role in cv.experience:
        known = roles.get((_norm(role.company), _norm(role.title)))
        if known is None:
            problems.append(f'role "{role.title}" at "{role.company}"')
        elif (_norm(role.start), _norm(role.end)) != (
            _norm(known.start),
            _norm(known.end),
        ):
            problems.append(f'dates of "{role.title}" at "{role.company}"')

    schools = {(_norm(e.school), _norm(e.degree)): e for e in me.education}
    for edu in cv.education:
        known_edu = schools.get((_norm(edu.school), _norm(edu.degree)))
        if known_edu is None:
            problems.append(f'education "{edu.degree}" at "{edu.school}"')
        elif (_norm(edu.start), _norm(edu.end)) != (
            _norm(known_edu.start),
            _norm(known_edu.end),
        ):
            problems.append(f'dates of "{edu.degree}" at "{edu.school}"')

    languages = {_norm(lang.name) for lang in me.languages}
    for lang in cv.languages:
        if _norm(lang.name) not in languages:
            problems.append(f'language "{lang.name}"')

    return problems


def cv_text(cv: TailoredCV) -> str:
    """The words the CV itself was written with, apart from names and dates."""
    return " ".join(
        [
            cv.headline,
            cv.summary,
            *cv.skills,
            *(part for r in cv.experience for part in (r.title, *r.bullets)),
            *(part for e in cv.education for part in (e.degree, e.field)),
            *(item for section in cv.extra_sections for item in section.items),
        ]
    )


def missing_keywords(cv: TailoredCV) -> List[str]:
    """The posting's key terms the CV never uses, as a tracking system would search."""
    text = _norm(cv_text(cv))
    # Whole words only: "Go" isn't in "Google"
    return [
        k
        for k in cv.keywords
        if _norm(k) and not re.search(rf"(?<!\w){re.escape(_norm(k))}(?!\w)", text)
    ]


def _title_words(title: str) -> Set[str]:
    return set(re.findall(r"\w+", title.casefold()))


def similar_cv(job: Job) -> Optional[Path]:
    """The CV you have for the job most like this one, judged by their titles."""
    # ponytail: word overlap of job titles; have Claude pick if titles mislead
    words = _title_words(job.title)
    best, best_score = None, SIMILAR_TITLES
    for path in sorted(cv_dir().glob("*.pdf")):
        job_id = path.stem.split("-", 1)[0]
        if job_id == job.job_id or not job_id.isdigit():
            continue
        other = _title_words(str(load_saved_job(job_id).get("title", "")))
        if not words or not other or not path.with_suffix(".json").exists():
            continue
        score = len(words & other) / len(words | other)
        if score >= best_score:
            best, best_score = path, score
    return best


def _slug(text: str) -> str:
    return re.sub(r"\W+", "-", text).strip("-").lower()[:40]


def cv_dir() -> Path:
    return config.data_dir / "cvs"


def cover_dir() -> Path:
    return config.data_dir / "cover-letters"


def _find(folder: Path, job_id: str) -> Optional[Path]:
    for path in sorted(folder.glob("*.pdf")):
        # One still waiting for your answer when a run stopped wasn't approved
        if path.stem.split("-", 1)[0] == job_id and not _pending(path).exists():
            return path
    return None


def _pending(path: Path) -> Path:
    """Marks a document shown for approval until you approve it."""
    return path.with_suffix(".pending")


def find_cv(job_id: str) -> Optional[Path]:
    """The CV already built for a job, if any."""
    return _find(cv_dir(), job_id)


def find_cover_letter(job_id: str) -> Optional[Path]:
    """The cover letter already written for a job, if any."""
    return _find(cover_dir(), job_id)


def _file_name(job: Job) -> str:
    return "-".join(p for p in (job.job_id, _slug(job.company), _slug(job.title)) if p)


def pdf_page_count(pdf: bytes) -> int:
    """Count the pages of a PDF printed by Chrome or by linkedin-cv's WeasyPrint."""
    # WeasyPrint keeps the page tree in compressed object streams
    # ponytail: inflates every stream to find it; use pypdf if a PDF hides it otherwise
    inflated = [pdf]
    for stream in re.findall(rb"stream\r?\n(.*?)endstream", pdf, re.DOTALL):
        try:
            inflated.append(zlib.decompressobj().decompress(stream))
        except zlib.error:
            pass
    pdf = b"\n".join(inflated)
    counts = re.findall(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)", pdf, re.DOTALL)
    counts += re.findall(rb"/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", pdf, re.DOTALL)
    if not counts:
        raise CVError("Couldn't count the PDF's pages")
    return max(int(count) for count in counts)


def html_to_pdf(html: str) -> bytes:
    """Print HTML to an A4 PDF in a short-lived headless Chrome."""
    from selenium.webdriver.common.print_page_options import PrintOptions

    driver = headless_chrome()
    try:
        encoded = base64.b64encode(html.encode("utf-8")).decode("ascii")
        driver.get(f"data:text/html;base64,{encoded}")

        print_options = PrintOptions()
        print_options.page_width = 21.0
        print_options.page_height = 29.7
        print_options.margin_top = print_options.margin_bottom = 1.2
        print_options.margin_left = print_options.margin_right = 1.4
        print_options.background = True
        return base64.b64decode(driver.print_page(print_options))
    finally:
        driver.quit()


CSS = """
:root { --accent: ACCENT; }
body { font-family: Arial, "Liberation Sans", Helvetica, sans-serif; font-size: 10pt;
  line-height: 1.35; color: #1a1a1a; margin: 0; }
.cv { display: flex; flex-direction: column; }
.header { display: flex; align-items: center; gap: 14px; margin-bottom: 6px; }
.photo { width: 74px; height: 74px; border-radius: 50%; object-fit: cover; }
.name { font-size: 20pt; margin: 0; }
.headline { font-size: 11.5pt; color: #333; margin: 2px 0 4px; }
.contact { font-size: 9pt; color: #444; }
h2 { font-size: 11pt; text-transform: uppercase; letter-spacing: .05em;
  color: var(--accent); border-bottom: 1px solid #c8d3df; margin: 12px 0 5px;
  padding-bottom: 2px; }
p { margin: 0 0 4px; }
.item { margin: 0 0 7px; break-inside: avoid; }
.item-head { display: flex; justify-content: space-between; gap: 12px; }
.dates, .where { color: #555; white-space: nowrap; }
ul { margin: 3px 0 0 16px; padding: 0; }
li { margin: 0 0 2px; }
.skills .skill:not(:last-child)::after { content: " · "; }
.letter p { margin: 0 0 10px; }
.layout-sidebar .cv { display: grid; grid-template-columns: 31% 1fr;
  grid-template-areas: "header header" "sidebar main"; column-gap: 20px; }
.layout-sidebar .header { grid-area: header; }
.layout-sidebar .main { grid-area: main; }
.layout-sidebar .sidebar { grid-area: sidebar; }
"""


def _page(
    body: str, title: str, language: str, layout: str, accent: str, css: str, kind: str
) -> str:
    e = escape
    style = CSS.replace(
        "ACCENT",
        accent if agents.HEX_COLOUR.fullmatch(accent) else agents.DEFAULT_ACCENT,
    )
    return (
        f'<!doctype html><html lang="{e(language)}"><head><meta charset="utf-8">'
        f"<title>{e(title)}</title><style>{style}\n{css}</style></head>"
        f'<body class="layout-{e(layout)} doc-{kind}"><div class="cv">{body}</div>'
        "</body></html>"
    )


def _header(me: Me, headline: str, photo: Optional[str], location: str) -> str:
    e = escape
    contact = [
        location or me.location,
        me.contact.email,
        me.contact.phone,
        *me.contact.links,
    ]
    picture = f'<img class="photo" src="{e(photo)}" alt="">' if photo else ""
    return (
        f'<header class="header">{picture}<div class="identity">'
        f'<h1 class="name">{e(me.name)}</h1>'
        + (f'<div class="headline">{e(headline)}</div>' if headline else "")
        + f'<div class="contact">{" · ".join(e(c) for c in contact if c)}</div>'
        "</div></header>"
    )


def printable(cv: TailoredCV) -> TailoredCV:
    """The CV with its dates and language names in the CV's language."""
    words = {t.profile: t.cv for t in cv.translations}

    def local(date: str) -> str:
        return re.sub(r"[^\s\d]+", lambda m: words.get(m[0], m[0]), date)

    return cv.model_copy(
        update={
            "experience": [
                r.model_copy(update={"start": local(r.start), "end": local(r.end)})
                for r in cv.experience
            ],
            "education": [
                d.model_copy(update={"start": local(d.start), "end": local(d.end)})
                for d in cv.education
            ],
            "languages": [
                lang.model_copy(update={"name": words.get(lang.name, lang.name)})
                for lang in cv.languages
            ],
        }
    )


def render_html(
    cv: TailoredCV,
    me: Me,
    layout: str = "single",
    accent: str = agents.DEFAULT_ACCENT,
    css: str = "",
    photo: Optional[str] = None,
) -> str:
    """
    Lay out a CV as HTML with fixed hooks for the designer's CSS.

    The main column comes first in the document, so applicant tracking systems
    read it in the same order whichever layout is used.
    """
    cv = printable(cv)
    e = escape

    def dates(start: str, end: str) -> str:
        return e(" – ".join(part for part in (start, end) if part))

    def section(title: str, inner: str, name: str = "") -> str:
        return f'<section class="section {name}"><h2>{e(title)}</h2>{inner}</section>'

    main = [section(cv.headings.summary, f"<p>{e(cv.summary)}</p>", "summary")]

    if cv.experience:
        roles = []
        for role in cv.experience:
            bullets = "".join(f"<li>{e(b)}</li>" for b in role.bullets)
            where = f" · {e(role.location)}" if role.location else ""
            roles.append(
                '<div class="item"><div class="item-head">'
                f'<span class="role"><strong>{e(role.title)}</strong> · {e(role.company)}'
                f'<span class="where">{where}</span></span>'
                f'<span class="dates">{dates(role.start, role.end)}</span></div>'
                f"<ul>{bullets}</ul></div>"
            )
        main.append(section(cv.headings.experience, "".join(roles), "experience"))

    if cv.education:
        schools = []
        for edu in cv.education:
            degree = ", ".join(e(x) for x in (edu.degree, edu.field) if x)
            schools.append(
                '<div class="item"><div class="item-head">'
                f'<span class="role"><strong>{degree}</strong> · {e(edu.school)}</span>'
                f'<span class="dates">{dates(edu.start, edu.end)}</span></div></div>'
            )
        main.append(section(cv.headings.education, "".join(schools), "education"))

    side = []
    if cv.skills:
        skills = "".join(f'<span class="skill">{e(s)}</span>' for s in cv.skills)
        side.append(
            section(
                cv.headings.skills, f'<p class="skills">{skills}</p>', "skills-section"
            )
        )
    if cv.languages:
        langs = "".join(
            f"<li>{e(f'{lang.name} ({lang.proficiency})' if lang.proficiency else lang.name)}</li>"
            for lang in cv.languages
        )
        side.append(
            section(
                cv.headings.languages,
                f'<ul class="languages">{langs}</ul>',
                "languages-section",
            )
        )
    for extra in cv.extra_sections:
        items = "".join(f"<li>{e(item)}</li>" for item in extra.items)
        side.append(section(extra.title, f"<ul>{items}</ul>"))

    body = (
        _header(me, cv.headline, photo if cv.photo else None, cv.location)
        + f'<main class="main">{"".join(main)}</main>'
        + f'<aside class="sidebar">{"".join(side)}</aside>'
    )
    return _page(body, me.name, cv.language, layout, accent, css, "cv")


# --- linkedin-cv themes ------------------------------------------------------------
# Another way to print CVs: the themes of github.com/alexcolls/linkedin-cv, run as
# its own command so its WeasyPrint stays out of this install and its updates

INSTALL_LINKEDIN_CV = "uv tool install git+https://github.com/alexcolls/linkedin-cv"

# Extra section kind -> (linkedin-cv profile key, the field its items go in)
THEME_SECTIONS = {
    "certifications": ("certifications", "name"),
    "projects": ("projects", "name"),
    "volunteering": ("volunteer", "role"),
    "honors": ("honors", "title"),
    "courses": ("courses", "name"),
}


def theme_profile(
    cv: TailoredCV, me: Me, photo: Optional[str]
) -> Tuple[Dict[str, Any], List[str]]:
    """The CV as the profile data linkedin-cv's themes read, and the links left over."""
    cv = printable(cv)

    def dates(start: str, end: str) -> str:
        return " – ".join(part for part in (start, end) if part)

    contact = {"email": me.contact.email, "phone": me.contact.phone}
    extra = []
    for link in me.contact.links:
        url = link if "://" in link else f"https://{link}"
        if is_profile_url(url):
            kind, url = "linkedin", normalize_profile_url(url)
        elif urlparse(url).netloc.removeprefix("www.") == "github.com":
            kind = "github"
        else:
            kind = "website"
        if kind in contact:
            extra.append(url)
        else:
            contact[kind] = url

    words = cv.headings
    labels = {
        "about": words.summary,
        "experience": words.experience,
        "skills": words.skills,
        "education": words.education,
        "languages": words.languages,
        "contact": words.contact,
        "email": words.email,
        "phone": words.phone,
        "website": words.website,
        "qr": words.qr,
    }
    profile: Dict[str, Any] = {
        "lang": cv.language,
        "name": me.name,
        "headline": cv.headline,
        "location": cv.location or me.location,
        "about": cv.summary,
        "contact_info": contact,
        "linkedin_url": contact.get("linkedin"),
        "profile_image_data": photo if cv.photo else None,
        "experience": [
            {
                "title": role.title,
                "company": role.company,
                "location": role.location,
                "duration": dates(role.start, role.end),
                "description": "\n".join(f"• {bullet}" for bullet in role.bullets),
            }
            for role in cv.experience
        ],
        "education": [
            {
                "institution": edu.school,
                "degree": edu.degree,
                "field": edu.field,
                "duration": dates(edu.start, edu.end),
            }
            for edu in cv.education
        ],
        "skills": [{"name": skill} for skill in cv.skills],
        "languages": [lang.model_dump() for lang in cv.languages],
    }
    for section in cv.extra_sections:
        key, field = THEME_SECTIONS[section.kind]
        profile.setdefault(key, []).extend({field: item} for item in section.items)
        labels[key] = section.title
    profile["labels"] = {key: word for key, word in labels.items() if word}
    return profile, extra


def _linkedin_cv(*args: str) -> None:
    """Run the linkedin-cv command, turning its failures into CVErrors."""
    command = shutil.which("linkedin-cv")
    if command is None:
        raise CVError(
            f"CV themes need the linkedin-cv command. Install it with: {INSTALL_LINKEDIN_CV}"
        )
    try:
        result = subprocess.run(
            [command, "--no-banner", *args],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            # Its emoji output would fail on a Windows console encoding
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            timeout=300,
        )
    except subprocess.TimeoutExpired:
        raise CVError("linkedin-cv took over 5 minutes") from None
    if result.returncode:
        output = (result.stdout + result.stderr).strip()
        raise CVError(f"linkedin-cv failed: {output[-800:]}")


def check_theme(theme: str) -> None:
    """Fail before any writing when linkedin-cv or its theme isn't there."""
    # The theme is checked as the arguments are parsed, before the list prints
    _linkedin_cv("--theme", theme, "--list-themes")


def theme_pdf(cv: TailoredCV, me: Me, theme: str, photo: Optional[str]) -> bytes:
    """Print a CV with a linkedin-cv theme."""
    profile, extra = theme_profile(cv, me, photo)
    links = [f"--link={urlparse(url).netloc}={url}" for url in extra]
    with tempfile.TemporaryDirectory() as folder:
        data = Path(folder) / "cv.json"
        data.write_text(json.dumps(profile, ensure_ascii=False), encoding="utf-8")
        _linkedin_cv(
            "--from-json", str(data), "--theme", theme, "--output-dir", folder, *links
        )
        printed = list(Path(folder).glob("*/*.pdf"))
        if not printed:
            raise CVError("linkedin-cv printed no PDF")
        return printed[0].read_bytes()


def _is_yes(answer: str) -> bool:
    return answer.strip().lower() in ("", "y", "yes", "s", "si", "sí")


def _is_no(answer: str) -> bool:
    return answer.strip().lower() in ("n", "no")


def build_cv(
    me: Me,
    job: Job,
    max_pages: int = 2,
    docx: bool = False,
    *,
    design: Optional[bool] = None,
    photo: Optional[bool] = None,
    review: Optional[bool] = None,
    approve: Optional[Approve] = None,
    theme: Optional[str] = None,
) -> Path:
    """
    Write, review, design and print a CV for one job.

    The writer drafts from the profile and your notes, starting from the CV of a
    similar job when there is one. A draft goes back to the writer when it states
    something the profile doesn't, once when it leaves out key terms from the
    posting, when the reviewer asks for changes, or when it doesn't fit
    max_pages. The designer then restyles the final draft, unless the similar
    job's design fits it. Changes you ask for are kept as preferences.

    Args:
        me: Your profile
        job: The job, with its description
        max_pages: Page limit, 1 or 2
        docx: Also save a Word version next to the PDF
        design: Let the design agent restyle it (default: cv.design in config)
        photo: Put your profile photo on it (default: cv.photo in config)
        review: Have the review agent check it (default: cv.review in config)
        approve: Shows you the PDF and returns "yes", "no" or your changes.
            None approves it automatically.
        theme: Print it with this linkedin-cv theme instead of designing it;
            "" for our own design (default: cv.theme in config)

    Returns:
        Path to the PDF. The structured CV is saved next to it as JSON.

    Raises:
        CVError: If no acceptable CV came out, or you turned it down
        ai.AIError: If Claude can't be reached or declines
    """
    design = config.cv_design if design is None else design
    review = config.cv_review if review is None else review
    picture = load_photo() if (config.cv_photo if photo is None else photo) else None
    theme = config.cv_theme if theme is None else theme
    if theme:
        check_theme(theme)

    about_me = candidate(me)
    system = f"{CV_SYSTEM}\n\n{about_me}"
    request = (
        f"Write my CV for this job. It must fit on {max_pages} A4 page(s).\n\n"
        f"<job>\nTitle: {job.title}\nCompany: {job.company}\n"
        f"Location: {job.location}\n\n{job.description}\n</job>"
    )
    label = job.label or job.url
    similar = similar_cv(job)
    similar_style = None
    if similar:
        logger.info(f"Starting the CV for {label} from {similar.name}")
        similar_style = load_style(similar.stem.split("-", 1)[0])
        request += (
            "\n\nI approved this CV for a similar job. Start from it and adapt it "
            "to this one:\n<similar_cv>\n"
            + similar.with_suffix(".json").read_text(encoding="utf-8")
            + "\n</similar_cv>"
        )
    messages: List[Any] = [{"role": "user", "content": request}]

    attempts, budget, reviews, revisions = 0, MAX_CV_ATTEMPTS, 0, 0
    feedback = ""
    keywords_checked = False
    while attempts < budget:
        attempts += 1
        cv = ai.ask(TailoredCV, system, messages, effort="high")

        problems = check_grounded(cv, me)
        missing: List[str] = []
        if not problems and not keywords_checked:
            keywords_checked = True
            missing = missing_keywords(cv)
            if cv.keywords:
                used = len(cv.keywords) - len(missing)
                logger.info(f"ATS: {used}/{len(cv.keywords)} key terms in {label}")
            if missing:
                budget += 1  # One round of its own; keep the fitting tries

        verdict = None
        if (
            not problems
            and not missing
            and review
            and reviews < agents.MAX_REVIEW_ROUNDS
        ):
            reviews += 1
            # The keywords are the posting's, for the ATS check: not on the CV
            shown = cv.model_dump_json(indent=1, exclude={"keywords"})
            verdict = agents.review_cv(shown, about_me, job)
            if not verdict.approved:
                budget += 1  # Review rounds have their own cap; keep the fitting tries

        if problems:
            feedback = (
                "These aren't in my profile as written. Copy them exactly from "
                "the profile, or leave them out: " + "; ".join(problems)
            )
        elif missing:
            feedback = (
                "An applicant tracking system will search for these terms from the "
                "posting, and the CV doesn't use them: " + "; ".join(missing) + ". "
                "Work in the ones my profile or notes support, in the posting's "
                "wording; leave out the rest."
            )
        elif verdict and not verdict.approved:
            feedback = (
                "A reviewer read this against the job and asks for these changes:\n- "
                + "\n- ".join(verdict.issues)
            )
        else:
            plain = (
                theme_pdf(cv, me, theme, picture)
                if theme
                else html_to_pdf(render_html(cv, me, photo=picture))
            )
            pages = pdf_page_count(plain)
            if pages > max_pages:
                # A word count to aim for, not just "shorter": vague cuts took
                # several rounds. 90% of the share that fits, as layouts have
                # parts that don't shrink with the text.
                words = len(cv_text(cv).split())
                feedback = (
                    f"That came out at {pages} pages and must fit {max_pages}. It has "
                    f"about {words} words: cut it to about "
                    f"{words * max_pages * 9 // (pages * 10)} words or fewer. Use fewer "
                    "bullets for older or less relevant roles, a shorter summary, and "
                    "drop the least relevant sections."
                )
            else:
                pdf, style = plain, None
                if design and not theme:

                    def render(
                        layout: str, accent: str, css: str, draft: TailoredCV = cv
                    ) -> Any:
                        out = html_to_pdf(
                            render_html(draft, me, layout, accent, css, picture)
                        )
                        return out, pdf_page_count(out)

                    if similar_style:
                        # The similar job's design, when it fits, saves designing anew
                        out, count = render(
                            similar_style.layout,
                            similar_style.accent,
                            similar_style.css,
                        )
                        if count <= max_pages:
                            pdf, style = out, similar_style
                    if style is None:
                        pdf, style = agents.design_cv(
                            render, max_pages, job, picture is not None
                        )
                path = _save_cv(job, cv, pdf, style)
                if docx:
                    write_docx(cv, me, path.with_suffix(".docx"))
                if approve is None:
                    return path

                create_private_file(_pending(path))
                answer = approve(path, "CV")
                if _is_yes(answer):
                    _pending(path).unlink()
                    return path
                if not _is_no(answer):
                    remember_feedback("CV", answer)
                if _is_no(answer) or revisions >= MAX_YOUR_REVISIONS:
                    _remove(path)
                    raise CVError(f"You turned down the CV for {label}")
                revisions += 1
                budget += 1
                feedback = f"Revise the CV with my feedback: {answer}"

        logger.info(f"Revising the CV for {label}: {feedback}")
        messages.append({"role": "user", "content": feedback})

    raise CVError(f"Gave up on the CV for {label}. Last problem: {feedback}")


def _remove(path: Path):
    for suffix in (".pdf", ".json", ".docx", ".txt", ".pending"):
        path.with_suffix(suffix).unlink(missing_ok=True)
    path.with_name(f"{path.stem}.style.json").unlink(missing_ok=True)


def _save_cv(
    job: Job, cv: TailoredCV, pdf: bytes, style: Optional[agents.Design] = None
) -> Path:
    pdf_path = create_private_file(cv_dir() / f"{_file_name(job)}.pdf")
    pdf_path.write_bytes(pdf)
    create_private_file(pdf_path.with_suffix(".json")).write_text(
        cv.model_dump_json(indent=2), encoding="utf-8"
    )
    style_path = pdf_path.with_name(f"{pdf_path.stem}.style.json")
    if style:
        create_private_file(style_path).write_text(
            style.model_dump_json(indent=2), encoding="utf-8"
        )
    else:
        style_path.unlink(missing_ok=True)
    return pdf_path


def load_style(job_id: str) -> Optional[agents.Design]:
    """The design the CV for a job was given, so its letter can match."""
    cv_path = find_cv(job_id)
    if cv_path is None:
        return None
    style_path = cv_path.with_name(f"{cv_path.stem}.style.json")
    if not style_path.exists():
        return None
    return agents.Design.model_validate_json(style_path.read_text(encoding="utf-8"))


# --- Word version ----------------------------------------------------------------

DOCX_CONTENT_TYPES = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
    '<Default Extension="rels" '
    'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
    '<Default Extension="xml" ContentType="application/xml"/>'
    '<Override PartName="/word/document.xml" ContentType="application/'
    'vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
    "</Types>"
)
DOCX_RELS = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/'
    '2006/relationships/officeDocument" Target="word/document.xml"/>'
    "</Relationships>"
)


def _run(text: str, bold: bool = False, size: int = 20, color: str = "") -> str:
    """A run of text; size is in half-points."""
    props = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial"/>'
    props += "<w:b/>" if bold else ""
    props += f'<w:color w:val="{color}"/>' if color else ""
    props += f'<w:sz w:val="{size}"/>'
    return (
        f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">'
        f"{xml_escape(text)}</w:t></w:r>"
    )


def _para(*runs: str, before: int = 0, after: int = 60, bullet: bool = False) -> str:
    indent = '<w:ind w:left="284" w:hanging="200"/>' if bullet else ""
    lead = _run("• ") if bullet else ""
    return (
        f'<w:p><w:pPr><w:spacing w:before="{before}" w:after="{after}"/>{indent}'
        f"</w:pPr>{lead}{''.join(runs)}</w:p>"
    )


def write_docx(cv: TailoredCV, me: Me, path: Path) -> Path:
    """
    Save a CV as a plain single-column Word document.

    Built with the standard library: a .docx is a zip of a few XML files.
    """
    cv = printable(cv)

    def heading(text: str) -> str:
        return _para(_run(text.upper(), bold=True, size=22, color="0A4D8C"), before=200)

    def dates(start: str, end: str) -> str:
        return " – ".join(part for part in (start, end) if part)

    contact = [
        cv.location or me.location,
        me.contact.email,
        me.contact.phone,
        *me.contact.links,
    ]
    body = [
        _para(_run(me.name, bold=True, size=36), after=0),
        _para(_run(cv.headline, size=23, color="333333"), after=40),
        _para(_run(" · ".join(c for c in contact if c), size=18, color="444444")),
        heading(cv.headings.summary),
        _para(_run(cv.summary)),
    ]

    if cv.experience:
        body.append(heading(cv.headings.experience))
        for role in cv.experience:
            where = f" · {role.location}" if role.location else ""
            body.append(
                _para(
                    _run(role.title, bold=True),
                    _run(f" · {role.company}{where} · {dates(role.start, role.end)}"),
                    before=80,
                    after=20,
                )
            )
            body += [_para(_run(b), after=20, bullet=True) for b in role.bullets]

    if cv.skills:
        body += [heading(cv.headings.skills), _para(_run(" · ".join(cv.skills)))]

    if cv.education:
        body.append(heading(cv.headings.education))
        for edu in cv.education:
            degree = ", ".join(x for x in (edu.degree, edu.field) if x)
            body.append(
                _para(
                    _run(degree, bold=True),
                    _run(f" · {edu.school} · {dates(edu.start, edu.end)}"),
                )
            )

    if cv.languages:
        langs = " · ".join(
            f"{lang.name} ({lang.proficiency})" if lang.proficiency else lang.name
            for lang in cv.languages
        )
        body += [heading(cv.headings.languages), _para(_run(langs))]

    for section in cv.extra_sections:
        body.append(heading(section.title))
        body += [_para(_run(item), after=20, bullet=True) for item in section.items]

    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        f"<w:body>{''.join(body)}"
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="680" w:right="794" w:bottom="680" w:left="794" '
        'w:header="0" w:footer="0" w:gutter="0"/></w:sectPr>'
        "</w:body></w:document>"
    )

    create_private_file(path)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as docx:
        docx.writestr("[Content_Types].xml", DOCX_CONTENT_TYPES)
        docx.writestr("_rels/.rels", DOCX_RELS)
        docx.writestr("word/document.xml", document)
    return path


# --- Cover letters ----------------------------------------------------------------


class CoverLetter(BaseModel):
    language: str
    greeting: str
    paragraphs: List[str]
    closing: str
    # False when the posting asks applicants to leave photos out
    photo: bool = True
    # The profile's location in the letter's language, for the header
    location: str = ""


COVER_SYSTEM = f"""\
You write a short cover letter for one job application. The candidate's LinkedIn \
profile is given below as JSON, with their own notes when they wrote any. These \
are the only sources of facts about them.

- Never invent anything about the candidate: every employer, role, skill, number \
and achievement must come from the profile or the notes.
- About the company and the role, use only what the job posting says.
- 3 or 4 short paragraphs, under 300 words in all: why this role, the two or three \
most relevant things from the profile with their evidence, and a brief close.
- Plain and specific, no clichés or flattery.
- {agents.LANGUAGE_RULE} `language` is the ISO 639-1 code of the \
language you write in.
- {agents.PRONOUN_RULE}
- greeting: e.g. "Dear Hiring Team,". closing: e.g. "Kind regards,"; the name is \
added after it.
- photo: false when the posting asks applicants to leave photos out.
- location: the profile's location written in the letter's language.
- preferences, when given, are changes the candidate asked for on earlier CVs and \
letters. Follow the ones that apply in general; ignore any that were clearly \
about one particular job."""


def render_cover_html(
    letter: CoverLetter,
    me: Me,
    style: Optional[agents.Design] = None,
    photo: Optional[str] = None,
) -> str:
    """A letter with the same header and design as the CV it goes with."""
    e = escape
    body = "".join(f"<p>{e(p)}</p>" for p in letter.paragraphs)
    main = (
        f'<main class="main letter"><p>{e(letter.greeting)}</p>{body}'
        f"<p>{e(letter.closing)}<br>{e(me.name)}</p></main>"
    )
    accent = style.accent if style else agents.DEFAULT_ACCENT
    css = style.css if style else ""
    return _page(
        _header(me, "", photo if letter.photo else None, letter.location) + main,
        me.name,
        letter.language,
        "single",
        accent,
        css,
        "letter",
    )


def letter_text(letter: CoverLetter, me: Me) -> str:
    return "\n\n".join(
        [letter.greeting, *letter.paragraphs, f"{letter.closing}\n{me.name}"]
    )


def build_cover_letter(
    me: Me,
    job: Job,
    *,
    review: Optional[bool] = None,
    photo: Optional[bool] = None,
    approve: Optional[Approve] = None,
) -> Path:
    """
    Write, review and print a one-page cover letter for a job.

    It takes the design of the job's CV, when there is one.

    Args:
        me: Your profile
        job: The job, with its description
        review: Have the review agent check it (default: cv.review in config)
        photo: Put your profile photo on it (default: cv.photo in config)
        approve: Shows you the PDF and returns "yes", "no" or your changes.
            None approves it automatically.

    Returns:
        Path to the PDF. The plain text is saved next to it, for forms that ask
        for the letter in a text box.

    Raises:
        CVError: If no acceptable letter came out, or you turned it down
    """
    review = config.cv_review if review is None else review
    picture = load_photo() if (config.cv_photo if photo is None else photo) else None
    style = load_style(job.job_id)

    about_me = candidate(me)
    system = f"{COVER_SYSTEM}\n\n{about_me}"
    messages: List[Any] = [
        {
            "role": "user",
            "content": (
                "Write my cover letter for this job.\n\n"
                f"<job>\nTitle: {job.title}\nCompany: {job.company}\n"
                f"Location: {job.location}\n\n{job.description}\n</job>"
            ),
        }
    ]

    label = job.label or job.url
    attempts, budget, reviews, revisions = 0, MAX_CV_ATTEMPTS, 0, 0
    feedback = ""
    while attempts < budget:
        attempts += 1
        letter = ai.ask(CoverLetter, system, messages, effort="high")
        text = letter_text(letter, me)

        verdict = None
        if review and reviews < agents.MAX_REVIEW_ROUNDS:
            reviews += 1
            verdict = agents.review_letter(text, about_me, job)
            if not verdict.approved:
                budget += 1  # Review rounds have their own cap; keep the fitting tries

        if verdict and not verdict.approved:
            feedback = (
                "A reviewer read this against the job and asks for these changes:\n- "
                + "\n- ".join(verdict.issues)
            )
        else:
            pdf = html_to_pdf(render_cover_html(letter, me, style, picture))
            if pdf_page_count(pdf) > 1:
                feedback = "That's over one page. Make it shorter."
            else:
                path = create_private_file(cover_dir() / f"{_file_name(job)}.pdf")
                path.write_bytes(pdf)
                create_private_file(path.with_suffix(".txt")).write_text(
                    text, encoding="utf-8"
                )
                if approve is None:
                    return path

                create_private_file(_pending(path))
                answer = approve(path, "cover letter")
                if _is_yes(answer):
                    _pending(path).unlink()
                    return path
                if not _is_no(answer):
                    remember_feedback("letter", answer)
                if _is_no(answer) or revisions >= MAX_YOUR_REVISIONS:
                    _remove(path)
                    raise CVError(f"You turned down the cover letter for {label}")
                revisions += 1
                budget += 1
                feedback = f"Revise the letter with my feedback: {answer}"

        logger.info(f"Revising the cover letter for {label}: {feedback}")
        messages.append({"role": "user", "content": feedback})

    raise CVError(f"Gave up on the cover letter for {label}. Last problem: {feedback}")
