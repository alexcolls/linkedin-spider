"""The agents that review and design each CV and cover letter.

The writer drafts (see cv.py). A reviewer checks the content against the job and
sends concrete changes back. A designer looks at the rendered PDF and restyles
it. Facts only ever come from the profile: the designer changes styling, never
text, and every revision still passes cv.check_grounded.
"""

import base64
import re
from typing import Any, Callable, List, Literal, Optional, Tuple

from pydantic import BaseModel

from linkedin_spider import ai
from linkedin_spider.core.jobs import Job
from linkedin_spider.utils import logger

# Rounds of review before the last grounded draft is accepted as it is
MAX_REVIEW_ROUNDS = 2
# Rounds of design: a first design, then one look at the result
MAX_DESIGN_ROUNDS = 2

DEFAULT_ACCENT = "#0a4d8c"

# The candidate reads what's sent in their name and is interviewed in it
LANGUAGE_RULE = (
    "Write in the job posting's language only when the profile lists it at "
    "professional working proficiency or better (B2 or above, or native). "
    "Otherwise write in English when the profile lists it that well, else in the "
    "candidate's strongest language; with no languages on the profile, in the "
    "language the profile is written in. Never write in a language the candidate "
    "doesn't speak well, even when the posting is in it."
)

# Nobody's pronouns are guessed from a name
PRONOUN_RULE = (
    "Never refer to the candidate with a pronoun such as he, she, they, his or "
    'her: a CV leaves the subject out ("Designed and built…"), a letter speaks '
    "in the first person."
)


class Review(BaseModel):
    approved: bool
    # Concrete changes for the writer, most important first
    issues: List[str]


CV_REVIEW_SYSTEM = f"""\
You review a CV that was just written for one job application, before it's sent. \
You get the candidate's LinkedIn profile and their own notes (the only sources of \
facts), the changes they asked for on earlier documents (preferences), the job \
posting and the CV as JSON.

Approve it only if all of this holds:
- It's aimed at this job: the summary and the first bullets answer what the \
posting asks for, and the posting's key terms appear where the profile supports them.
- The strongest, most relevant evidence comes first; filler and irrelevant \
details are cut.
- Nothing is inappropriate to send to this employer: no confidential client \
details, nothing that could read as unethical or legally risky for the role, no \
politics, religion or health.
- It's written consistently in one language, without clichés, and that language \
follows this rule: {LANGUAGE_RULE}
- {PRONOUN_RULE}
- Every fact is in the profile or the notes. Flag anything that isn't.
- It follows the candidate's preferences, where they apply to this job.

Otherwise set approved to false and list at most 6 concrete changes the writer \
should make, most important first. Never ask for facts the profile and notes \
don't have."""

LETTER_REVIEW_SYSTEM = f"""\
You review a cover letter that was just written for one job application, before \
it's sent. You get the candidate's LinkedIn profile and their own notes (the only \
sources of facts), the changes they asked for on earlier documents (preferences), \
the job posting and the letter.

Approve it only if it's specific to this job and company, backs every claim with \
something from the profile or notes, follows the preferences that apply, says nothing about the company beyond the posting, \
stays under about 300 words, reads naturally, and has no clichés, flattery or \
anything inappropriate to send. Its language must follow this rule: {LANGUAGE_RULE} \
{PRONOUN_RULE}

Otherwise set approved to false and list at most 5 concrete changes, most \
important first."""


def _job_block(job: Job) -> str:
    return (
        f"<job>\nTitle: {job.title}\nCompany: {job.company}\n"
        f"Location: {job.location}\n\n{job.description}\n</job>"
    )


def _review(system: str, candidate: str, job: Job, draft: str, kind: str) -> Review:
    return ai.ask(
        Review,
        f"{system}\n\n{candidate}",
        [
            {
                "role": "user",
                "content": f"{_job_block(job)}\n\n<{kind}>\n{draft}\n</{kind}>",
            }
        ],
    )


def review_cv(cv_json: str, candidate: str, job: Job) -> Review:
    """
    Have a second agent check a CV's content against the job.

    candidate is the profile, notes and preferences, as cv.candidate() gives them.
    """
    return _review(CV_REVIEW_SYSTEM, candidate, job, cv_json, "cv")


def review_letter(letter_text: str, candidate: str, job: Job) -> Review:
    """Have a second agent check a cover letter against the job."""
    return _review(LETTER_REVIEW_SYSTEM, candidate, job, letter_text, "letter")


class Design(BaseModel):
    layout: Literal["single", "sidebar"]
    # Main colour, as #rrggbb
    accent: str
    css: str
    # True when the design shown to you is ready and needs no more changes
    approved: bool
    notes: str


DESIGN_SYSTEM = """\
You are a CV designer. You see a CV rendered to PDF and restyle it with CSS so it \
looks polished, modern and professional, for the job it's for. You never change \
the text: you only write CSS for this fixed markup.

<markup>
<body class="layout-single|layout-sidebar doc-cv|doc-letter">
<div class="cv">
  <header class="header">
    <img class="photo">            (only when there's a photo)
    <div class="identity"><h1 class="name"> <div class="headline"> <div class="contact"></div>
  </header>
  <main class="main">            summary, experience, education
    <section class="section"><h2> <div class="item"><div class="item-head">
      <span class="role"><strong> <span class="where"></span> <span class="dates">
      <ul><li> ...
  </main>
  <aside class="sidebar">        skills (.skills .skill), languages, other sections
</div>
</body>
</markup>

Rules:
- It's printed on A4 with the page margins already set. It must fit the page \
limit you're given.
- layout "sidebar" puts .sidebar in a column beside .main (scope those rules \
under .layout-sidebar); "single" stacks them. A sidebar suits a photo and many \
skills; a single column suits long experience.
- Keep it readable for people and applicant tracking systems: body text 9-10.5pt, \
strong contrast, real text (no text in images), no tables for layout.
- Use only fonts installed on any computer: "Inter", "Helvetica Neue", Arial, \
"Liberation Sans", "DejaVu Sans", sans-serif; or Georgia, "DejaVu Serif", serif.
- No @import, url(), images or external resources. Colours, borders, spacing, \
grid and flex are fine. A round photo with a subtle border works well.
- accent is the one main colour; pick one that suits the employer and role.
- When you're shown your own design rendered and it's ready, set approved to \
true and return the same CSS. Otherwise return improved CSS and say what you \
changed in notes."""

# CSS that could fetch something or break out of the style element
UNSAFE_CSS = re.compile(r"@import|url\s*\(|expression\s*\(|</|javascript:", re.I)
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


def sanitize_css(css: str) -> str:
    """Keep the designer's CSS to styling: drop anything that loads or escapes."""
    kept = [
        line
        for line in css.replace("\r", "").split("\n")
        if not UNSAFE_CSS.search(line)
    ]
    return "\n".join(kept)[:12000]


def _pdf_block(pdf: bytes) -> dict:
    return {
        "type": "document",
        "source": {
            "type": "base64",
            "media_type": "application/pdf",
            "data": base64.standard_b64encode(pdf).decode("ascii"),
        },
    }


# Renders the CV with (layout, accent, css) and returns the PDF and its page count
Renderer = Callable[[str, str, str], Tuple[bytes, int]]


def design_cv(
    render: Renderer, max_pages: int, job: Job, has_photo: bool
) -> Tuple[bytes, Optional[Design]]:
    """
    Restyle a CV, letting the designer see and revise its own work.

    Returns:
        The final PDF, and the design used (None if no design fitted the pages,
        in which case the plain PDF is returned)
    """
    plain, _ = render("single", DEFAULT_ACCENT, "")
    best: Tuple[bytes, Optional[Design]] = (plain, None)
    messages: List[Any] = [
        {
            "role": "user",
            "content": [
                _pdf_block(plain),
                {
                    "type": "text",
                    "text": (
                        f"Design this CV for the role of {job.title} at "
                        f"{job.company}. It must fit {max_pages} A4 page(s). "
                        + (
                            "There's a profile photo to include."
                            if has_photo
                            else "There's no photo."
                        )
                    ),
                },
            ],
        }
    ]

    for _ in range(MAX_DESIGN_ROUNDS):
        design = ai.ask(Design, DESIGN_SYSTEM, messages, effort="medium")
        if design.approved and best[1] is not None:
            break

        accent = (
            design.accent if HEX_COLOUR.fullmatch(design.accent) else DEFAULT_ACCENT
        )
        design.accent = accent
        design.css = sanitize_css(design.css)
        pdf, pages = render(design.layout, accent, design.css)
        if pages > max_pages:
            logger.info(f"Design ran to {pages} pages, asking for a tighter one")
            messages.append(
                {
                    "role": "user",
                    "content": (
                        f"That design runs to {pages} pages; it must fit {max_pages}. "
                        "Tighten the spacing and font sizes."
                    ),
                }
            )
            continue

        best = (pdf, design)
        messages.append(
            {
                "role": "user",
                "content": [
                    _pdf_block(pdf),
                    {
                        "type": "text",
                        "text": (
                            "This is how your design renders. If it's polished and "
                            "easy to read, set approved to true and return the same "
                            "CSS. Otherwise fix what's wrong."
                        ),
                    },
                ],
            }
        )

    return best
