"""Find open LinkedIn jobs from a plain-language request and save them as CSV."""

import csv
import json
import re
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, Type, TypeVar
from urllib.parse import parse_qs, urlencode, urlparse

from bs4 import BeautifulSoup
from pydantic import BaseModel

from linkedin_spider import ai
from linkedin_spider.core.browser import browser
from linkedin_spider.core.profile_parser import SessionBlocked, raise_if_blocked
from linkedin_spider.models import is_linkedin_url
from linkedin_spider.utils import config, logger
from linkedin_spider.utils.export import (
    create_private_file,
    neutralize_formula,
    timestamped,
)

# LinkedIn's logged-out job pages. Their markup is plain HTML with stable class names,
# unlike the logged-in app, and reading them needs no login.
GUEST_SEARCH_URL = (
    "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
)
GUEST_POSTING_URL = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{}"

CSV_COLUMNS = [
    "job_id",
    "url",
    "title",
    "company",
    "location",
    "posted",
    "easy_apply",
    "fit",
    "fit_reason",
    "search",
]

# LinkedIn's search filter codes
WORKPLACE = {"on_site": "1", "remote": "2", "hybrid": "3"}
EXPERIENCE = {
    "internship": "1",
    "entry": "2",
    "associate": "3",
    "mid_senior": "4",
    "director": "5",
    "executive": "6",
}
JOB_TYPES = {
    "full_time": "F",
    "part_time": "P",
    "contract": "C",
    "temporary": "T",
    "internship": "I",
}

# Rounds of clarifying questions before Claude has to plan with what it has
MAX_QUESTION_ROUNDS = 3


@dataclass
class Job:
    """An open position on LinkedIn."""

    job_id: str
    title: str = ""
    company: str = ""
    location: str = ""
    posted: str = ""
    # "yes" or "no" once known, from the search filter or the posting
    easy_apply: str = ""
    # How well the job matches the request, 0-10, when Claude ranked it
    fit: str = ""
    fit_reason: str = ""
    search: str = ""
    description: str = ""
    # The company's application page, for jobs without Easy Apply
    apply_url: str = ""

    @property
    def url(self) -> str:
        return f"https://www.linkedin.com/jobs/view/{self.job_id}/"

    @property
    def label(self) -> str:
        return " at ".join(part for part in (self.title, self.company) if part)


def parse_job_id(text: str) -> Optional[str]:
    """
    Get the job id from a LinkedIn job URL, or from a bare id.

    Only linkedin.com URLs count, so a bad file can't send the logged-in browser
    anywhere else.
    """
    text = text.strip()
    if text.isdigit():
        return text
    if not is_linkedin_url(text):
        return None

    parsed = urlparse(text)
    parts = [part for part in parsed.path.split("/") if part]
    if len(parts) >= 3 and parts[:2] == ["jobs", "view"]:
        # /jobs/view/4012345678/ or /jobs/view/python-dev-at-acme-4012345678
        match = re.search(r"(\d+)$", parts[2])
        return match.group(1) if match else None

    # /jobs/search/?currentJobId=4012345678 and similar
    ids = parse_qs(parsed.query).get("currentJobId", [])
    return ids[0] if ids and ids[0].isdigit() else None


def load_jobs(path: Path) -> List[Job]:
    """
    Read jobs from a CSV written by this tool or a text file with one URL per line.

    Returns:
        Jobs without duplicates, in file order
    """
    if path.suffix.lower() == ".csv":
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    else:
        lines = path.read_text(encoding="utf-8").splitlines()
        rows = [{"url": line} for line in lines if line.strip()]

    jobs: Dict[str, Job] = {}
    for row in rows:
        job_id = parse_job_id(row.get("url") or row.get("job_id") or "")
        if job_id and job_id not in jobs:
            jobs[job_id] = Job(
                job_id=job_id,
                title=row.get("title") or "",
                company=row.get("company") or "",
                location=row.get("location") or "",
                posted=row.get("posted") or "",
                easy_apply=row.get("easy_apply") or "",
                fit=row.get("fit") or "",
                fit_reason=row.get("fit_reason") or "",
                search=row.get("search") or "",
            )

    ignored = len(rows) - len(jobs)
    if ignored:
        logger.warning(f"Ignored {ignored} duplicate or non-job lines in {path}")
    return list(jobs.values())


def write_jobs_csv(jobs: List[Job], filename: str = "jobs") -> Path:
    """Save jobs as a CSV only the owner can read, safe to open in a spreadsheet."""
    path = create_private_file(timestamped(filename, "csv"))
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()
        for job in jobs:
            row = {**asdict(job), "url": job.url}
            writer.writerow({k: neutralize_formula(v) for k, v in row.items()})
    return path


class Question(BaseModel):
    question: str
    # Likely answers to pick from. Empty when only free text makes sense.
    options: List[str]


class Clarifying(BaseModel):
    """An answer from Claude that may first ask the user what's unclear."""

    questions: List[Question]


T = TypeVar("T", bound=Clarifying)


def clarify(
    schema: Type[T],
    system: str,
    messages: List[Any],
    ask_user: Callable[[List[Question]], List[str]],
) -> T:
    """
    Ask Claude, and the user what Claude asks, until it has no questions left.

    After MAX_QUESTION_ROUNDS rounds Claude answers with its best guesses.

    Returns:
        An answer with no open questions
    """
    for _ in range(MAX_QUESTION_ROUNDS):
        answer = ai.ask(schema, system, messages)
        if not answer.questions:
            return answer

        replies = ask_user(answer.questions)
        messages.append(
            {
                "role": "user",
                "content": "\n\n".join(
                    f"{q.question}\n{a}"
                    for q, a in zip(answer.questions, replies, strict=True)
                ),
            }
        )

    messages.append(
        {
            "role": "user",
            "content": "Plan it with your best guesses now, without questions.",
        }
    )
    answer = ai.ask(schema, system, messages)
    answer.questions = []
    return answer


class Search(BaseModel):
    keywords: str
    location: str


class SearchPlan(Clarifying):
    summary: str
    searches: List[Search]
    workplace: List[Literal["on_site", "remote", "hybrid"]]
    experience: List[
        Literal[
            "internship", "entry", "associate", "mid_senior", "director", "executive"
        ]
    ]
    job_types: List[
        Literal["full_time", "part_time", "contract", "temporary", "internship"]
    ]
    posted_within_days: int
    easy_apply_only: bool
    max_results: int


SEARCH_SYSTEM = """\
You turn a job seeker's request into LinkedIn job searches.

If something that changes the search is unclear or missing (the role, seniority, \
location, remote or on-site, how recent), ask about it in `questions`: at most 4 \
short questions, each with 2 to 5 likely `options` when that helps. Don't ask \
about anything the request already answers, and don't ask just to confirm. Fill \
every other field with your best guess even while asking. Once you have what you \
need, return an empty `questions` list.

- searches: one entry per distinct search. `keywords` is what you'd type in \
LinkedIn's search box; join alternative job titles with OR. `location` is a city, \
region or country as LinkedIn names it, or "" when the location doesn't matter. \
Use several entries for several locations.
- workplace, experience, job_types: leave empty for "any".
- posted_within_days: 0 means any time.
- easy_apply_only: true when the user wants to apply through LinkedIn's Easy Apply.
- max_results: the number the user asked for, otherwise 50.
- summary: one plain sentence describing the search, for the user to confirm."""


def plan_search(
    prompt: str, ask_user: Callable[[List[Question]], List[str]]
) -> SearchPlan:
    """
    Turn a request into a search plan, asking the user when something is unclear.

    Args:
        prompt: What the user is looking for, in their own words
        ask_user: Shows Claude's questions and returns one answer per question

    Returns:
        A plan with no open questions
    """
    return clarify(
        SearchPlan, SEARCH_SYSTEM, [{"role": "user", "content": prompt}], ask_user
    )


def build_search_url(plan: SearchPlan, search: Search, start: int = 0) -> str:
    """Build the URL of one page of LinkedIn job search results."""
    params = {"keywords": search.keywords}
    if search.location:
        params["location"] = search.location
    if plan.workplace:
        params["f_WT"] = ",".join(WORKPLACE[w] for w in plan.workplace)
    if plan.experience:
        params["f_E"] = ",".join(EXPERIENCE[e] for e in plan.experience)
    if plan.job_types:
        params["f_JT"] = ",".join(JOB_TYPES[t] for t in plan.job_types)
    if plan.posted_within_days > 0:
        params["f_TPR"] = f"r{plan.posted_within_days * 86400}"
    if plan.easy_apply_only:
        params["f_AL"] = "true"
    params["start"] = str(start)
    return f"{GUEST_SEARCH_URL}?{urlencode(params)}"


def _text(node: Any, selector: str, separator: str = " ") -> str:
    elem = node.select_one(selector)
    return elem.get_text(separator, strip=True) if elem else ""


def parse_job_cards(html: str) -> List[Job]:
    """Read the job cards on one page of logged-out search results."""
    jobs = []
    for card in BeautifulSoup(html, "lxml").select("[data-entity-urn*='jobPosting:']"):
        job_id = str(card["data-entity-urn"]).rsplit(":", 1)[-1]
        if not job_id.isdigit():
            continue

        posted = card.select_one("time[datetime]")
        jobs.append(
            Job(
                job_id=job_id,
                title=_text(card, ".base-search-card__title"),
                company=_text(card, ".base-search-card__subtitle"),
                location=_text(card, ".job-search-card__location"),
                posted=str(posted["datetime"]) if posted else "",
            )
        )
    return jobs


def search_jobs(plan: SearchPlan) -> List[Job]:
    """
    Run each search in the plan, page by page, until max_results jobs are found.
    Each search gets an even share of the places left, so all of them run.

    Stops early, keeping what it has, if interrupted or if LinkedIn blocks the
    session.
    """
    found: Dict[str, Job] = {}
    browser.start()
    pages = 0

    try:
        for i, search in enumerate(plan.searches):
            label = " in ".join(p for p in (search.keywords, search.location) if p)
            start = 0
            left = plan.max_results - len(found)
            quota = len(found) + -(-left // (len(plan.searches) - i))

            while len(found) < quota:
                if pages:
                    browser.random_delay()
                pages += 1
                browser.get(build_search_url(plan, search, start))
                raise_if_blocked(browser.current_url)

                cards = parse_job_cards(browser.page_source)
                new = [job for job in cards if job.job_id not in found]
                for job in new:
                    job.search = label
                    job.easy_apply = "yes" if plan.easy_apply_only else ""
                    found[job.job_id] = job

                logger.info(f"{label}: {len(found)} jobs so far")
                # Past the last page LinkedIn returns nothing, or repeats itself
                if not new:
                    break

                start += len(cards)

    except SessionBlocked as e:
        logger.error(f"Stopped: {e}")
    except KeyboardInterrupt:
        # Ctrl+C also kills chromedriver, so don't let the next action reuse it
        browser.stop()
        logger.warning("Search interrupted, keeping the jobs found so far")

    return list(found.values())[: plan.max_results]


# --- Everything about one job, kept in data/jobs/<job_id>.json --------------------


def job_path(job_id: str) -> Path:
    if not job_id.isdigit():
        raise ValueError(f"Not a LinkedIn job id: {job_id!r}")
    return config.data_dir / "jobs" / f"{job_id}.json"


def load_saved_job(job_id: str) -> Dict[str, Any]:
    """What's kept about a job: its posting, and what you sent if you applied."""
    path = job_path(job_id)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save_job(job: Job, **extra: Any) -> Path:
    """Keep a job's posting, plus anything in extra, next to what's kept already."""
    data = {**load_saved_job(job.job_id), **asdict(job), **extra}
    path = create_private_file(job_path(job.job_id))
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def posting_saved(job_id: str) -> bool:
    """Whether the job's posting was read before, so reading it needs no page load."""
    return bool(load_saved_job(job_id).get("description"))


def fetch_job(job: Job) -> Job:
    """
    Fill in a job's description from its logged-out posting page.

    A posting read once is kept in data/jobs and taken from there afterwards, so
    it's still there after the job closes.

    Raises:
        ValueError: If the posting has no description (it may be closed)
        SessionBlocked: If LinkedIn showed a login wall instead
    """
    saved = load_saved_job(job.job_id)
    if saved.get("description"):
        for f in fields(job):
            value = saved.get(f.name)
            if not getattr(job, f.name) and isinstance(value, str):
                setattr(job, f.name, value)
        return job

    browser.get(GUEST_POSTING_URL.format(job.job_id))
    raise_if_blocked(browser.current_url)
    soup = BeautifulSoup(browser.page_source, "lxml")

    job.title = job.title or _text(soup, ".top-card-layout__title")
    job.company = job.company or _text(soup, ".topcard__org-name-link")
    job.location = job.location or _text(soup, ".topcard__flavor--bullet")

    # The Apply button says whether it applies on LinkedIn or on the company's site
    if soup.select_one("[data-tracking-control-name='public_jobs_apply-link-onsite']"):
        job.easy_apply = "yes"
    elif soup.select_one(
        "[data-tracking-control-name^='public_jobs_apply-link-offsite']"
    ):
        job.easy_apply = "no"

    description = _text(soup, ".show-more-less-html__markup", "\n")
    if not description:
        raise ValueError(f"No description found, the job may be closed: {job.url}")

    criteria = _text(soup, ".description__job-criteria-list", "\n")
    job.description = "\n\n".join(part for part in (description, criteria) if part)
    save_job(job)
    return job


class Fit(BaseModel):
    job_id: str
    fit: int
    reason: str


class Ranking(BaseModel):
    jobs: List[Fit]


RANK_SYSTEM = """\
You judge how well each job matches what a job seeker asked for, and their \
profile when it's given. You only see each job's title, company, location and \
posting date.

For every job, give `fit` from 0 to 10: 0 is clearly something else (wrong role, \
wrong field, wrong seniority, a location they ruled out), 5 is plausible, 10 is \
exactly what they asked for. `reason` says why in under 15 words. Return every \
job, using its job_id exactly."""


def rank_jobs(request: str, jobs: List[Job], profile: str = "") -> List[Job]:
    """
    Score each job against the request with Claude, best first.

    Args:
        request: What the user asked for
        jobs: Jobs from the search
        profile: The user's profile as JSON, if they've captured it

    Returns:
        The same jobs with fit and fit_reason set, sorted by fit
    """
    listing = "\n".join(
        f"{j.job_id} | {j.title} | {j.company} | {j.location} | {j.posted}"
        for j in jobs
    )
    content = f"<request>\n{request}\n</request>\n\n"
    if profile:
        content += f"<profile>\n{profile}\n</profile>\n\n"
    content += (
        f"<jobs>\njob_id | title | company | location | posted\n{listing}\n</jobs>"
    )

    ranking = ai.ask(
        Ranking, RANK_SYSTEM, [{"role": "user", "content": content}], "low"
    )

    scores = {f.job_id: f for f in ranking.jobs}
    for job in jobs:
        score = scores.get(job.job_id)
        if score:
            job.fit = str(max(0, min(10, score.fit)))
            job.fit_reason = score.reason
    return sorted(jobs, key=lambda j: int(j.fit or 0), reverse=True)
