<div align="center">

# 🕷️ LinkedIn Spider

**Find jobs and people on LinkedIn, write a tailored CV for every job, and apply, from your terminal.**

[![CI](https://github.com/alexcolls/linkedin-spider/actions/workflows/ci.yml/badge.svg)](https://github.com/alexcolls/linkedin-spider/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/linkedin-tarantula?label=PyPI)](https://pypi.org/project/linkedin-tarantula/)
[![Python](https://img.shields.io/pypi/pyversions/linkedin-tarantula)](https://pypi.org/project/linkedin-tarantula/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/alexcolls/linkedin-spider/blob/main/LICENSE)

</div>

LinkedIn Spider is a command-line tool that runs on your machine, in a real browser, at a human pace:

- **Job hunter:** describe the job you want in plain words. It finds the open positions, ranks them, writes a CV and cover letter for each one from your own LinkedIn profile, and fills in the applications. You confirm every one before it's sent.
- **Profiles:** find LinkedIn profiles through Google Search, collect their public details, and export them to CSV, JSON or Excel.

> The package is published on PyPI as **`linkedin-tarantula`**, because `linkedin-spider` was taken. The command is `linkedin-spider`.

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Job hunter](#job-hunter)
- [Profiles](#profiles)
- [Commands](#commands)
- [Configuration](#configuration)
- [Your files](#your-files)
- [Troubleshooting](#troubleshooting)
- [Responsible use](#responsible-use)
- [Contributing](#contributing)

## Features

| | |
|---|---|
| 💼 **Job search from a prompt** | Describe the job you want. Claude asks about anything unclear, searches LinkedIn, ranks the results by fit and saves them as CSV. |
| 📄 **Tailored CVs** | A 1–2 page PDF per job, written only from your LinkedIn profile and focused on that job, in the posting's language. Optional Word version and cover letter. |
| 🛡️ **Nothing made up** | Every CV is checked against your profile. Employers, titles, schools, degrees, dates and languages that aren't in it are sent back to be fixed. |
| 🚀 **Guided applications** | Fills LinkedIn Easy Apply forms, and Greenhouse or Lever forms on company sites, with the job's CV and your answers. Nothing is sent until you say yes. |
| 🔍 **Profile search & scraping** | Finds profiles through Google Search and collects their public details, with resume, dry run and progress tracking. |
| 🤝 **Guided connect** | Sends connection requests one person at a time, with your confirmation and a per-run limit. |
| 🔐 **Private by default** | Credentials stay in a local `.env`; every file with personal data is readable only by you. |

## Requirements

- **Python 3.11+**
- **Google Chrome or Chromium**
- **A LinkedIn account**, to scrape profiles, capture your own profile and apply
- **Claude API access** for the job hunter: an [Anthropic API key](https://console.anthropic.com) or an `ant auth login` profile

## Installation

Install the command into its own isolated environment with [uv](https://docs.astral.sh/uv/) or [pipx](https://pipx.pypa.io):

```bash
uv tool install "linkedin-tarantula[excel]"
# or
pipx install "linkedin-tarantula[excel]"
```

`[excel]` adds Excel export. Upgrade with `uv tool upgrade linkedin-tarantula` (or `pipx upgrade linkedin-tarantula`) and remove it with `uv tool uninstall linkedin-tarantula` (or `pipx uninstall linkedin-tarantula`).

<details>
<summary><b>From source</b></summary>

```bash
git clone https://github.com/alexcolls/linkedin-spider.git
cd linkedin-spider
./install.sh      # installs the command with uv or pipx
./uninstall.sh    # removes it again, and anything older versions installed
```

Or straight from GitHub: `uv tool install "linkedin-tarantula[excel] @ git+https://github.com/alexcolls/linkedin-spider.git"`.

</details>

## Quick start

Work in a folder of its own: your settings, credentials and results live there.

```bash
mkdir -p ~/job-hunt && cd ~/job-hunt
linkedin-spider init      # writes config.yaml and a private .env with your credentials
linkedin-spider doctor    # checks Chrome, your LinkedIn login and Claude access
linkedin-spider           # opens the interactive menu
```

`doctor` makes no calls to LinkedIn or Claude, and tells you how to fix anything it finds.

## Job hunter

Three steps. Each is a command and a menu item. Set LinkedIn's language to **English**: Easy Apply is driven by its English button labels.

### 1. Find jobs

```bash
linkedin-spider jobs "remote senior Python backend roles in Spain, posted this week, Easy Apply only"
```

Claude turns your request into LinkedIn job searches. If something that changes the search is unclear, it asks first:

```
? Which seniority are you after?
  1. Mid-senior
  2. Senior and above
  3. Any
➤ Pick a number, or type your own answer: 2
```

You confirm the plan, the search runs on LinkedIn's public job pages (no login needed), and Claude ranks what it finds from 0 to 10 by how well each job fits your request and your profile. Jobs below `--min-fit` (default 4) are dropped. The rest are saved best first to `data/jobs_<timestamp>.csv`.

| Option | |
|---|---|
| `--max 20` | Collect at most 20 jobs |
| `--min-fit 6` | Keep only jobs ranked 6/10 or better |
| `--no-rank` | Keep everything, unranked |

### 2. Write CVs and cover letters

```bash
linkedin-spider me https://www.linkedin.com/in/your-name     # once
linkedin-spider cv --pages 1 --cover-letters
```

`me` reads your profile (About, experience, education, skills, languages, certifications, projects, volunteering, honors and courses) into `data/me.json`, and asks for the contact details to print. **Review and edit that file**: it's the only source of facts for every CV, cover letter and form answer. Run `me --refresh` after you update LinkedIn.

`cv` takes the newest jobs file (or `--jobs <file>`, which can also be a text file of job URLs) and writes, for each job:

- a summary rewritten from your About, aimed at the job;
- your most relevant roles and bullets first, rephrased toward what the job asks for;
- skills ordered by the job's keywords, so applicant tracking systems find them;
- all of it in the posting's language, on 1 or 2 A4 pages.

| Option | |
|---|---|
| `--pages 1` | Fit on one page (default: two) |
| `--cover-letters` | Also write a one-page cover letter, as PDF and plain text |
| `--docx` | Also save a Word version of each CV |
| `--rebuild` | Write new ones for jobs that already have them |

### 3. Apply

```bash
linkedin-spider apply --external
```

For each job, the CV (and cover letter, if there is one) is attached and every question answered:

1. from `data/answers.yaml`, answers you've given before;
2. otherwise by Claude, from your profile only, e.g. years of experience with a skill. Salary, notice period, visas and other personal questions are never guessed;
3. otherwise you're asked, and your answer is saved for next time.

Before every Submit you see the answers and documents; press **v** to open the CV and cover letter that will be sent. Nothing is sent until you say yes. A run stops after 10 submitted applications.

With `--external`, jobs without Easy Apply follow their Apply link. **Greenhouse** and **Lever** forms are filled the same way, still waiting for your yes. If a CAPTCHA appears, solve it in the browser window. Other sites (Workday, Taleo, company portals) are logged with their link for you to apply by hand. Every outcome is recorded in `data/applications.csv`, and jobs you've applied to are skipped next time.

**Cost:** with the default model, a CV or a cover letter costs a few cents. Planning and ranking a search, or answering a form, cost less.

## Profiles

```bash
linkedin-spider search "Python Developer" "Barcelona" --max-pages 5   # → data/profile_urls.txt
linkedin-spider scrape --format csv                                    # → data/profiles_<timestamp>.csv
```

- **Resume:** every profile is saved the moment it's scraped. If a run stops (Ctrl+C, a login wall, five failures in a row), `linkedin-spider sessions` lists it and `scrape --resume <session>` carries on and retries the failures.
- **Dry run:** `scrape --dry-run` shows what would be scraped, without opening a browser.
- **CAPTCHAs:** when Google shows one, solve it in the browser window and the search continues by itself.
- **Guided connect:** menu option 3 asks before each connection request, up to 10 per run.

## Commands

Run `linkedin-spider` with no command for the interactive menu, or `linkedin-spider <command> --help` for every option.

| Command | What it does |
|---|---|
| `init` | Write `config.yaml` and a private `.env` to the current folder |
| `doctor` | Check Chrome, credentials and settings |
| `jobs "<request>"` | Find, rank and save open jobs |
| `me <profile-url>` | Capture your profile into `data/me.json` |
| `cv` | Write a tailored CV (and cover letter) per job |
| `apply` | Fill and submit applications, with your confirmation |
| `search <keywords>…` | Find profile URLs through Google Search |
| `scrape` | Collect profile details from a URL file |
| `sessions` | List or clean up scraping sessions |
| `version` | Show the version |

## Configuration

Both files are read from the folder you run the command in, and `linkedin-spider init` writes both.

**`.env`** holds secrets, readable only by you:

| Variable | Used for |
|---|---|
| `LINKEDIN_EMAIL`, `LINKEDIN_PASSWORD` | Logging in to LinkedIn. A visible browser waits up to 5 minutes for 2FA or a check. |
| `ANTHROPIC_API_KEY` | Claude, for the job hunter. Leave it out if you use `ant auth login`. |

**`config.yaml`** holds everything else ([full template](https://github.com/alexcolls/linkedin-spider/blob/main/config.yaml)). An environment variable with a setting's name in capitals overrides it, e.g. `HEADLESS=true`.

| Setting | Default | |
|---|---|---|
| `scraper.min_delay` / `max_delay` | `10` / `25` | Random wait between pages, in seconds |
| `browser.headless` | `false` | Run Chrome without a window (no CAPTCHA or 2FA solving then) |
| `browser.binary` | | Chrome or Chromium to use, e.g. `/usr/bin/chromium` |
| `ai.model` | `claude-opus-5-5` | Claude model; `claude-sonnet-5-5` costs about half |
| `export.data_dir` | `data` | Where results are saved |
| `export.default_format` | `csv` | `csv`, `json` or `excel` |

## Your files

Everything is saved under `data/` in your working folder, readable only by you.

| File | |
|---|---|
| `jobs_<timestamp>.csv` | Jobs found, with fit scores |
| `me.json` | Your profile: the source of every CV and answer. Edit freely. |
| `cvs/`, `cover-letters/` | PDFs (and `.docx`, `.txt`, `.json`) per job |
| `answers.yaml` | Answers you've given to application questions. Edit freely. |
| `applications.csv` | Every application outcome |
| `profile_urls.txt`, `profiles_<timestamp>.*` | Profile search and scrape results |
| `.progress_<session>.json` | Scraping sessions you can resume |

Logs go to `logs/linkedin-spider.log`.

## Troubleshooting

<details>
<summary><b>Chrome won't start ("session not created", "only supports Chrome version …")</b></summary>

The `chromedriver` on your PATH belongs to a different Chrome version. Point `browser.binary` in `config.yaml` at a matching browser (e.g. `/usr/bin/chromium`), or update or remove that chromedriver so Selenium fetches the right one. `linkedin-spider doctor` shows which versions it found.
</details>

<details>
<summary><b>Claude: "Set ANTHROPIC_API_KEY in .env or run `ant auth login`"</b></summary>

Add your key to `.env` in the folder you run from (`linkedin-spider init --force` rewrites it), or log in with `ant auth login`. `linkedin-spider doctor` tells you which one it found.
</details>

<details>
<summary><b>LinkedIn login fails or a run stops at a login wall</b></summary>

Use a visible browser (`browser.headless: false`), so you can complete 2FA or a security check in the window. A scraping run that stops is saved: resume it with `scrape --resume <session>`.
</details>

<details>
<summary><b>Easy Apply buttons aren't found</b></summary>

Set LinkedIn's language to English. If LinkedIn changed its layout, [open an issue](https://github.com/alexcolls/linkedin-spider/issues) with the job URL and the log from `logs/`.
</details>

## Responsible use

- **LinkedIn's terms** prohibit automated access, and using this tool can get your account restricted. You're responsible for how you use it. Keep the delays.
- **Personal data:** scraped profiles are personal data. Laws such as GDPR and CCPA may apply to collecting, storing and using them, even when the profile is public.
- **Applications and connection requests reach real people.** Read each CV and the answers before you confirm, and only send what you'd send by hand.
- **AI-written documents** are drafted from your profile and checked against it, but you're responsible for what you send. Keep `data/me.json` accurate.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](https://github.com/alexcolls/linkedin-spider/blob/main/CONTRIBUTING.md) for the development setup and conventions, and the [CHANGELOG](https://github.com/alexcolls/linkedin-spider/blob/main/CHANGELOG.md) for what changed in each release.

The Docker and Kubernetes setup in this repository is unsupported and kept for reference only; see [docs/distributed](https://github.com/alexcolls/linkedin-spider/tree/main/docs/distributed).

## License

[MIT](https://github.com/alexcolls/linkedin-spider/blob/main/LICENSE) © Alex Colls Outumuro
