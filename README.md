<div align="center">

# 🕷️ LinkedIn Spider

**Find jobs and people on LinkedIn, write a tailored CV for every job, and apply, from your terminal or your AI app.**

[![CI](https://github.com/alexcolls/linkedin-spider/actions/workflows/ci.yml/badge.svg)](https://github.com/alexcolls/linkedin-spider/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/linkedin-spider-package?label=PyPI)](https://pypi.org/project/linkedin-spider-package/)
[![Python](https://img.shields.io/pypi/pyversions/linkedin-spider-package)](https://pypi.org/project/linkedin-spider-package/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/alexcolls/linkedin-spider/blob/main/LICENSE)

**[linkedin-spider.com](https://linkedin-spider.com)** · [Docs](https://linkedin-spider.com/docs/) · [Download](https://linkedin-spider.com/download/)

</div>

LinkedIn Spider is a command-line tool that runs on your machine (macOS, Linux or Windows), in a real browser, at a human pace:

- **Chat:** say what you're after. It sets up the steps as a task, and runs it in the background once you confirm.
- **Job hunter:** describe the job you want in plain words. It finds the open positions, ranks them, writes a CV and cover letter for each one from your own LinkedIn profile, and fills in the applications. You confirm every one before it's sent, unless you turn on automatic mode.
- **People:** describe who you need, such as doctors who run a clinic in Barcelona. It finds them, keeps an organised list per audience, and writes each one a short message of their own about what you need. You send, change or decline each one.
- **AI apps:** Claude Code, Cursor, VS Code, Codex and other MCP apps can do all of this for you, and you still confirm every send.

> The package is published on PyPI as **`linkedin-spider-package`**, because `linkedin-spider` was taken. The command is `linkedin-spider`.

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Job hunter](#job-hunter)
- [People and outreach](#people-and-outreach)
- [AI apps (MCP)](#ai-apps-mcp)
- [Commands](#commands)
- [Configuration](#configuration)
- [Your files](#your-files)
- [Troubleshooting](#troubleshooting)
- [Responsible use](#responsible-use)
- [Contributing](#contributing)

## Features

| | |
|---|---|
| 💬 **Chat** | Ask in plain words. Claude proposes a task built from the commands below, and runs it in the background once you confirm. |
| 💼 **Job search from a prompt** | Describe the job you want. Claude asks about anything unclear, searches LinkedIn, ranks the results by fit and saves them as CSV. |
| 📄 **Tailored CVs** | A 1–2 page PDF per job, written only from your LinkedIn profile and focused on that job, in the posting's language when you speak it well (English otherwise). A review agent checks it against the job, a design agent styles it, and your profile photo goes on it. Optional Word version and cover letter. |
| 🛡️ **Nothing made up** | Every CV is checked against your profile. Employers, titles, schools, degrees, dates and languages that aren't in it are sent back to be fixed. |
| 🧠 **CVs that learn** | Add facts LinkedIn doesn't show in your notes. The changes you ask for are remembered for every later CV, a CV for a similar job is the starting point for the next, and key terms from the posting are checked the way applicant tracking systems search. |
| 🚀 **Guided applications** | Fills LinkedIn Easy Apply forms, and Greenhouse or Lever forms on company sites, with the job's CV and your answers. CVs are written several at a time while the browser keeps its usual pace. Nothing is sent until you say yes, unless you turn on automatic mode. |
| 📬 **Follow-up** | Every application is kept with what it sent. Check where each one stands on LinkedIn, and answer the messages waiting on you: Claude drafts, asks what it can't answer and remembers your choices, you send. |
| 🔍 **Smarter people search** | Describe who you need. Claude writes the Google searches, screens the results, then reads each likely match's profile and keeps what matters, with how well they fit. One organised file per audience, such as `doctors.json`. |
| ✉️ **Personal outreach** | Claude writes each person a short message about what you need, opening with something specific from their profile. Your connections get a message, everyone else a connection request with a note. You send, change or decline each one, and nobody is contacted twice. |
| 🔌 **In your AI app** | Claude Code, Cursor, VS Code, Codex and any other MCP app can use all of this. You still confirm everything that's sent. |
| 🔐 **Private by default** | Credentials stay in a local `.env`; every file with personal data is readable only by you. |

## Requirements

- **macOS, Linux or Windows**
- **Google Chrome or Chromium**
- **Python 3.11.5+**: the installer sets it up if yours is missing or older
- **A LinkedIn account**, to read profiles, capture your own, apply and write to people
- **Claude API access** for the chat and the job hunter: `linkedin-spider login` signs you in with your browser (needs the [`ant` CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)) or saves an [Anthropic API key](https://platform.claude.com/keys/api-keys) for you

## Installation

Paste one line into a terminal.

**macOS and Linux**

```bash
curl -fsSL https://linkedin-spider.com/install.sh | bash
```

**Windows** (PowerShell)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://linkedin-spider.com/install.ps1 | iex"
```

The installer gets [uv](https://docs.astral.sh/uv/) if you don't have it (or uses [pipx](https://pipx.pypa.io) if you do, on macOS and Linux). uv fetches Python 3.11.5+ if needed. The installer then installs the latest [release](https://github.com/alexcolls/linkedin-spider/releases) of the `linkedin-spider` command into an isolated environment of its own, and tells you if Chrome is missing. If the command isn't found afterwards, open a new terminal.

**Upgrades** are automatic: each time it starts (except from an [AI app](#ai-apps-mcp)), `linkedin-spider` installs the latest release if there is one and carries on with it (on Windows it tells you to run the same line again). **Uninstall** with `uv tool uninstall linkedin-spider-package` (or `pipx uninstall linkedin-spider-package`). Your work folders are never touched.

<details>
<summary><b>With uv or pipx yourself</b></summary>

```bash
uv tool install linkedin-spider-package
# or
pipx install linkedin-spider-package
```

</details>

<details>
<summary><b>From source</b></summary>

```bash
git clone https://github.com/alexcolls/linkedin-spider.git
cd linkedin-spider
./install.sh      # installs this checkout (Windows: .\install.ps1)
./uninstall.sh    # removes it again, and anything older versions installed
```

</details>

## Quick start

Work in a folder of its own: your settings, credentials and results live there.

```bash
mkdir -p ~/job-hunt && cd ~/job-hunt     # Windows: mkdir ~\job-hunt; cd ~\job-hunt
linkedin-spider init      # writes config.yaml and a private .env, and saves your Claude key
linkedin-spider doctor    # checks Chrome, your LinkedIn login and Claude access
linkedin-spider           # opens the chat
```

`doctor` makes no calls to LinkedIn or Claude, and tells you how to fix anything it finds.

### The chat

With no command, `linkedin-spider` opens a chat. Say what you want, for example:

```
› Read my LinkedIn profile
› Find remote Python backend jobs in Spain posted this week
› Build CVs and cover letters for the best 5 jobs, then apply
› Write CVs for the Acme Pay and Globex jobs, then apply to them
› Check my applications and answer my LinkedIn messages
```

Claude reads what's saved and proposes a task: the steps, built from the commands below. Nothing runs until you confirm it. A task then runs in the background while you keep chatting. Its log goes to `data/tasks/`, and when a step needs you (a question, a CV to approve, a Submit to confirm) it asks in the chat. Your yes starts it: an apply step doesn't ask again before it starts. Name the jobs, or paste their links, and only those get CVs or applications.

The conversation is saved in `data/chats/`, and the next chat carries on from it.

| Command | |
|---|---|
| `/status` | What's saved: profile, jobs, CVs, applications |
| `/task` | The running or last task, with its log |
| `/stop` | Stop the running task, even while it waits for a LinkedIn login or a Google CAPTCHA |
| `/menu` | The classic menu |
| `/clear` | Start a new conversation (the next chat continues the newest one) |
| `/help`, `/exit` | |

## Job hunter

Three steps. Each is a command, a menu item, and something you can ask for in the chat. Set LinkedIn's language to **English** (Spanish works too): when LinkedIn's pages lack the hooks Easy Apply is driven by, its buttons are found by their text.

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
linkedin-spider me                                 # once
linkedin-spider cv --pages 1 --cover-letters
```

`me` finds your profile from the logged-in session (or pass its URL) and reads it (About, experience, education, skills, languages, certifications, projects, volunteering, honors and courses) into `data/me.json`. It also saves your profile photo to `data/photo.jpg` and asks for the contact details to print. **Review and edit `me.json`**: it's the only source of facts for every CV, cover letter and form answer. Run `me --refresh` after you update LinkedIn, or `me --photo-only` to save just the photo.

`linkedin-spider notes` opens `data/notes.md` for what LinkedIn doesn't show: achievements with numbers, projects, an old CV pasted in, your notice period, salary expectations or work permit. CVs, cover letters, form answers and message replies use them as facts. Roles, schools and their dates still come only from your profile.

`cv` takes the newest jobs file (or `--jobs <file>`, which can also be a text file of job URLs) and writes, for each job:

- a summary rewritten from your About, aimed at the job;
- your most relevant roles and bullets first, rephrased toward what the job asks for;
- skills ordered by the job's keywords, so applicant tracking systems find them;
- the posting's key terms an applicant tracking system searches for, checked word by word: missing ones your profile or notes support go back to the writer once;
- all of it in the posting's language when you speak it well, otherwise in English (or your strongest language), on 1 or 2 A4 pages.

When you already have a CV for a similar job (by title), the writer starts from it, and its design is reused when it fits. That's faster, and cheaper.

Three agents work on each one. The **writer** drafts it from your profile. The **reviewer** checks it against the job: aimed at what the posting asks, strongest evidence first, nothing inappropriate to send, no facts missing from your profile. It sends concrete changes back to the writer. The **designer** looks at the rendered PDF and picks a layout, accent colour and styling for the employer, without changing the text. The main column stays first in the file, so applicant tracking systems read it the same way. Cover letters get the same review and the design of their CV.

Each new CV and letter then **opens for you**: say yes, no, or type what to change and it's revised (up to 3 times). What you ask for is kept in `data/preferences.md`, and every later CV and letter follows it. Edit that file to drop anything that was about one job only.

Three CVs are written at once while the browser reads the postings one by one, at its usual pace. New documents still come to you one at a time.

| Option | |
|---|---|
| `--pages 1` | Fit on one page (default: two) |
| `--cover-letters` | Also write a one-page cover letter, as PDF and plain text |
| `--docx` | Also save a Word version of each CV |
| `--rebuild` | Write new ones for jobs that already have them |
| `--no-review`, `--no-design`, `--no-photo` | Skip the reviewer, the designer or the photo |
| `--theme modern` | Print with a [linkedin-cv](https://github.com/alexcolls/linkedin-cv) theme in place of the designer (install it with `uv tool install git+https://github.com/alexcolls/linkedin-cv`; `linkedin-cv --list-themes` lists them). Headings and labels follow the CV's language |
| `--auto` | Don't open each document for your approval |

### 3. Apply

```bash
linkedin-spider apply --external
```

For each job, the CV is attached and every question answered. A cover letter is attached too when the form has a place for one: an existing one, or one written there and then (turn that off with `--no-cover-letters`). Questions are answered:

1. from `data/answers.yaml`, answers you've given before;
2. otherwise by Claude, from your profile only, e.g. years of experience with a skill. Salary, notice period, visas and other personal questions are never guessed;
3. otherwise you're asked, and your answer is saved for next time. Leave it empty and the job waits: the run ends by asking what its waiting jobs need in a few general questions, or run `linkedin-spider questions` any time. Your answers go in your notes, and the next run tries those jobs again.

Before every Submit you see the answers and documents; press **v** to open the CV and cover letter that will be sent. Nothing is sent until you say yes. A run stops after 10 submitted applications.

**Faster runs:** jobs are taken in batches. The batch's CVs are written three at a time while the browser reads the postings, so you approve them first and then confirm each Submit. LinkedIn's pages load at the same pace as before (`scraper.min_delay`/`max_delay`). Jobs whose posting has no Easy Apply get no CV unless you pass `--external`. Postings are kept in `data/jobs/`, so none is read twice.

With `--external`, jobs without Easy Apply follow their Apply link. **Greenhouse** and **Lever** forms are filled the same way, still waiting for your yes. If a CAPTCHA appears, solve it in the browser window. Other sites (Workday, Taleo, company portals) are logged with their link for you to apply by hand. Every outcome is recorded in `data/applications.csv`, and jobs you've applied to are skipped next time and left out of new searches. Each application's answers and documents are kept with its posting in `data/jobs/<job id>.json`.

**Automatic mode:** with `--auto` (or `apply.auto: true`), applications are sent with no previews, questions or confirmations, still at most 10 per run. Jobs with questions that your profile and saved answers can't answer are skipped. Only use it once you trust the CVs and answers it produces.

### 4. Follow up

```bash
linkedin-spider applications --check
linkedin-spider inbox
```

`applications` lists every application with the date, the documents sent and where it stands. With `--check` it first reads your applied jobs on LinkedIn: viewed, resume downloaded, rejected, or closed. Changes are added to `data/applications.csv`, and jobs you applied to outside linkedin-spider are remembered too. Applications on Greenhouse or Lever sites aren't on LinkedIn's list: their news comes by email.

`inbox` scrolls through your LinkedIn inbox, up to 200 conversations, and picks the ones that wait on your reply. For each one Claude drafts a reply from your profile, notes and applications, and shows who wrote and what they want. Say yes to send it, no to skip it, or type what to change. A run sends at most 10 replies.

When Claude can't answer something on its own, such as a date, a salary or an offer, it asks you first and writes the reply with your answer. Choices that hold for other conversations, such as your salary range or "decline unpaid tests", are saved in `data/messages-memory.md`. They're used in every later reply, so you're not asked again. Edit the file to change or drop any. Each conversation is kept in `data/conversations.json`: what was said, your answers, what was sent and what's still pending. `inbox --list` shows them without opening a browser.

**Automatic replies:** with `--auto` (or `messages.auto: true`), replies that commit you to nothing are sent without being shown first. Claude still asks you about dates, interviews, money, offers, documents or anything else it can't settle, and shows you the reply it writes with your answers before sending it. A reply that contains your email or phone number is left for you and listed at the end.

**Cost:** with the default model, a CV or a cover letter costs a few cents. The reviewer and designer add a few calls per document; `--no-review` and `--no-design` spend less. Planning and ranking a search, or answering a form, cost less.

## People and outreach

Build a list of the people you need, then write to them:

```bash
linkedin-spider search doctors "Doctors in Barcelona who run their own private clinic"
linkedin-spider scrape doctors
linkedin-spider outreach doctors "I'm building appointment software for small clinics and want 15 minutes of feedback"
linkedin-spider people doctors     # who's in the list, how well each fits, who was contacted
```

- **search:** Claude turns your description into several Google searches, with synonyms and the local languages ("médico", "metge" as well as "doctor"), and shows them for you to confirm. It then screens what Google shows about each result, so only likely matches are opened on LinkedIn. A later `search doctors` tries new searches. `--urls file.txt` adds profiles you found yourself instead.
- **scrape:** opens the likely matches on LinkedIn, best first, up to 50 per run (`--max`). For each one, Claude keeps their role, employer, location, a short About, experience, education, specific facts worth mentioning, their connection degree and how well they fit the list. Run it again to carry on: a run that stops (Ctrl+C, a login wall, five failures in a row) loses nothing.
- **outreach:** for each person who fits well (`--min-fit`, default 6), Claude drafts a message from your profile (`me.json`), your notes and what you said you need. It opens with something specific from their profile, says who you are in a clause, and makes one easy ask, in their language when you speak it well. Your connections get a message of up to 400 characters, and everyone else a connection request with a note of up to 200. Say yes to send it, no to never contact them, or type what to change: changes are kept with the list and followed by its later drafts. A run sends at most 10 (`--max` up to 100), and nobody is contacted twice, from any list.
- **LinkedIn's limits:** free accounts get a few notes on connection requests a month, and about 100 requests a week. Once the notes are used up, requests go without one: you see who each one is for and say yes or no. When they accept, the next outreach run writes them a message first, for you to approve like any other (it looks among your 80 or so newest connections, so run it every week or two). Requests stop at 100 in 7 days, counted across your lists, or sooner if LinkedIn says you've hit its limit. Your connections still get messages.
- **CAPTCHAs:** when Google shows one, solve it in the browser window and the search continues by itself.

Each list is one file, `data/people/<list>.json`, saved after every change: who it's for and what you need, the searches run, and for each person what was found, read and sent.

## AI apps (MCP)

<!-- mcp-name: io.github.alexcolls/linkedin-spider -->

Claude Code, Cursor, VS Code, Codex, Claude Desktop and any other app that speaks [MCP](https://modelcontextprotocol.io) can use linkedin-spider for you. Run this once for the line to add it to yours:

```bash
linkedin-spider mcp
# e.g. for Claude Code: claude mcp add --scope user linkedin-spider -- linkedin-spider mcp
```

Then ask your app: "Find remote Python jobs in Spain from this week and apply to the best three".

- **You confirm every send.** Apps with MCP dialogs, such as Claude Code, show you the whole text, or every answer and document, and send nothing unless you accept it there. Other apps show it in the conversation and pass on your answer. An app can't turn on automatic mode: only your own settings can.
- **It runs on your computer,** in your Chrome and account, one task at a time and with the same limits as the commands.
- **Your settings stay yours.** The `config.yaml` and `.env` of the project an app has open are never read. The server uses the ones in `~/.local/share/linkedin-spider`, or in another folder of yours: run `linkedin-spider mcp --folder ~/job-hunt` for the lines with it.
- **Privacy:** what the tools return, such as your profile, jobs and drafts, goes to the app and the model it uses. The work itself uses your own Claude access.
- **Updates:** the server doesn't update itself. Run `linkedin-spider version`, then restart the app.

[All the tools, and how confirming works](https://linkedin-spider.com/docs/mcp/)

## Commands

Run `linkedin-spider` with no command for the chat (`/menu` there opens the classic menu), or `linkedin-spider <command> --help` for every option.

| Command | What it does |
|---|---|
| `init` | Write `config.yaml` and a private `.env` to the current folder |
| `login` | Sign in to Claude, or save an API key for every folder |
| `doctor` | Check Chrome, credentials and settings |
| `jobs "<request>"` | Find, rank and save open jobs |
| `me [profile-url]` | Capture your profile into `data/me.json`, and your photo |
| `cv` | Write a tailored, reviewed and designed CV (and cover letter) per job |
| `apply` | Fill and submit applications, with your confirmation or automatically |
| `applications [--check]` | List your applications and where each stands |
| `inbox [--list]` | Draft replies to the LinkedIn messages waiting on you, and send them; `--list` shows what's answered and pending |
| `notes` | Edit your notes: facts beyond your LinkedIn profile |
| `questions` | Answer once what your waiting applications ask, kept in your notes |
| `search <list> ["who"]` | Find people for a list through Google; `--urls` adds them from a file |
| `scrape <list>` | Read the profiles a list found, best fit first |
| `outreach <list> ["what you need"]` | Write to the people in a list: you send, change or decline each one; `--max` sends more than 10 |
| `people [list]` | Show your lists, or the people in one |
| `mcp` | Let AI apps use linkedin-spider; run it to see how to add it to each |
| `version` | Show the version |

## Configuration

Both files are read from the folder you run the command in, and `linkedin-spider init` writes both. [AI apps](#ai-apps-mcp) are the exception.

**`.env`** holds secrets, readable only by you:

| Variable | Used for |
|---|---|
| `LINKEDIN_EMAIL`, `LINKEDIN_PASSWORD` | Logging in to LinkedIn. A visible browser waits up to 5 minutes for 2FA or a check. |
| `ANTHROPIC_API_KEY` | Optional. Overrides the key or sign-in from `linkedin-spider login`, which work in every folder. |

**`config.yaml`** holds everything else ([full template](https://github.com/alexcolls/linkedin-spider/blob/main/config.yaml)). An environment variable with a setting's name in capitals overrides it, e.g. `HEADLESS=true`.

| Setting | Default | |
|---|---|---|
| `scraper.min_delay` / `max_delay` | `10` / `25` | Random wait between pages, in seconds |
| `browser.headless` | `false` | Run Chrome without a window (no CAPTCHA or 2FA solving then) |
| `browser.binary` | | Chrome or Chromium to use, e.g. `/usr/bin/chromium` |
| `ai.model` | `claude-opus-5-5` | Claude model; `claude-sonnet-5-5` costs about half |
| `cv.review` / `cv.design` / `cv.photo` | `true` | The review agent, the design agent, your photo on CVs and letters |
| `cv.theme` | | A [linkedin-cv](https://github.com/alexcolls/linkedin-cv) theme to print CVs with in place of the designer, e.g. `modern` |
| `apply.cover_letters` | `true` | Write a cover letter when a form has a place for one |
| `apply.auto` | `false` | Automatic mode: no previews, questions or confirmations |
| `messages.auto` | `false` | Send replies that commit you to nothing without showing them first |
| `export.data_dir` | `data` | Where everything is saved; a relative path is inside `~/.local/share/linkedin-spider` |
| `scraper.max_search_pages` | `5` | Google result pages read per search |

## Your files

Everything is saved in `~/.local/share/linkedin-spider/data/` (under `$XDG_DATA_HOME` when it's set), whichever folder you run linkedin-spider from, and only you can read it. The first time, a `data/` folder from an older version is copied there.

| File | |
|---|---|
| `jobs_<timestamp>.csv` | Jobs found, with fit scores |
| `picked_<timestamp>.csv` | The jobs you named for a CV or apply step, in the chat or an AI app |
| `me.json` | Your profile: the source of every CV and answer. Edit freely. |
| `notes.md` | Facts about you beyond your profile (`linkedin-spider notes`) |
| `preferences.md` | Changes you asked for on CVs and letters, followed from then on. Edit freely. |
| `photo.jpg` | Your profile photo for CVs and letters. Replace it with any JPEG or PNG. |
| `cvs/`, `cover-letters/` | PDFs (and `.docx`, `.txt`, `.json`, `.style.json`) per job |
| `jobs/` | Each job's posting, and what its application sent |
| `chats/`, `tasks/` | Chat conversations, and a log per task from the chat or an AI app |
| `answers.yaml` | Answers you've given to application questions. Edit freely. |
| `applications.csv` | Every application outcome and status change |
| `messages.csv` | Every LinkedIn conversation answered, skipped or left for you |
| `conversations.json` | Each LinkedIn conversation: what was said, your answers, what was sent and what's pending |
| `messages-memory.md` | Choices you told it to remember for replies. Edit freely. |
| `people/<list>.json` | A list of people: who it's for, what you need from them, and each person found, read and contacted |

Logs go to `logs/linkedin-spider.log`, in the folder you run it in. [AI apps](#ai-apps-mcp) log to `~/.local/share/linkedin-spider/logs/`.

## Troubleshooting

<details>
<summary><b><code>linkedin-spider</code>: command not found, right after installing</b></summary>

Open a new terminal: the installer added its folder to your PATH, and open terminals don't see that yet. If it's still not found, run `uv tool update-shell` (or `pipx ensurepath`) and open another one.
</details>

<details>
<summary><b>"Chrome is already open with linkedin-spider's profile"</b></summary>

Another run, or a Chrome window it left open, still uses the saved browser profile. That includes a task an AI app started. Close that window, or let the other run finish or stop it, then try again.
</details>

<details>
<summary><b>Chrome won't start ("session not created", "only supports Chrome version …")</b></summary>

The `chromedriver` on your PATH belongs to a different Chrome version. Point `browser.binary` in `config.yaml` at a matching browser (e.g. `/usr/bin/chromium`), or update or remove that chromedriver so Selenium fetches the right one. `linkedin-spider doctor` shows which versions it found.
</details>

<details>
<summary><b>Claude: "Run `linkedin-spider login`"</b></summary>

Run `linkedin-spider login` (or `/login` in the chat). It signs you in with your browser when the `ant` CLI is installed, and otherwise checks the API key you paste and saves it in your user's config folder, readable only by you, so it works from any folder. An `ANTHROPIC_API_KEY` in your environment or `.env` wins over both. `linkedin-spider doctor` tells you which one it found.
</details>

<details>
<summary><b>LinkedIn login fails or a run stops at a login wall</b></summary>

Use a visible browser (`browser.headless: false`), so you can complete 2FA or a security check in the window. A `scrape` that stops keeps what it read: run it again to carry on.
</details>

<details>
<summary><b>Easy Apply buttons aren't found</b></summary>

Set LinkedIn's language to English or Spanish. If LinkedIn changed its layout, [open an issue](https://github.com/alexcolls/linkedin-spider/issues) with the job URL and the log from `logs/`.
</details>

<details>
<summary><b>An AI app doesn't show linkedin-spider's tools</b></summary>

Apps load their servers when they start: open a new session, or restart the app. Check the line you added: run `linkedin-spider mcp` in a terminal and paste the one it prints, which has the full path. In Claude Code, `claude mcp get linkedin-spider` shows whether it connects. An app that runs without you, such as `claude -p`, can't confirm a send, so nothing goes out from it.
</details>

## Responsible use

- **LinkedIn's terms** prohibit automated access, and using this tool can get your account restricted. You're responsible for how you use it. Keep the delays.
- **Personal data:** scraped profiles are personal data. Laws such as GDPR and CCPA may apply to collecting, storing and using them, even when the profile is public.
- **Applications, messages and connection requests reach real people.** Read each CV, answer and message before you confirm, and only send what you'd send by hand. Outreach is for people your request is relevant to, not bulk messaging. Respect a no, and don't write again to someone who didn't answer. Automatic mode skips that check, so only turn it on once you trust what it sends.
- **AI apps** send nothing without your yes either. In apps without MCP dialogs, the agent passes on your answer, so keep the app asking you before it runs `confirm_send`.
- **AI-written documents** are drafted from your profile and checked against it, but you're responsible for what you send. Keep `data/me.json` accurate.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](https://github.com/alexcolls/linkedin-spider/blob/main/CONTRIBUTING.md) for the development setup and conventions, and the [CHANGELOG](https://github.com/alexcolls/linkedin-spider/blob/main/CHANGELOG.md) for what changed in each release.

The Docker and Kubernetes setup in this repository is unsupported and kept for reference only; see [docs/distributed](https://github.com/alexcolls/linkedin-spider/tree/main/docs/distributed).

## License

[MIT](https://github.com/alexcolls/linkedin-spider/blob/main/LICENSE) © Alex Colls Outumuro

---

                                                    |
                                                    |
                                                    |
                                                    |
                                                    |
                                                    |
                                                    |
                                        ____        |              ,
                                       /---.'.__    |        ____//
                                            '--.\   |       /.---'
                                       _______  \\  |      //
                                     /.------.\  \| |    .'/  ______
                                    //  ___  \ \ ||/|\  //  _/_----.\__
                                   |/  /.-.\  \ \:|< >|// _/.'..\   '--'
                                      //   \'. | \'.|.'/ /_/ /  \\
                                     //     \ \_\/" ' ~\-'.-'    \\
                                    //       '-._| :H: |'-.__     \\
                                   //           (/'==='\)'-._\     ||
                                   ||                        \\    \|
                                   ||                         \\    '
                                   |/                          \\
                                                                ||
                                                                ||
                                                                \\
                                                                 '
                   ╔════════════════════════════════════════════════════╪═╪═╪══════════╗
                   ║                                                                   ║
                   ║    ██╗     ██╗███╗   ██╗██╗  ██╗███████╗██████╗ ██╗███╗   ██╗     ║
                   ║    ██║     ██║████╗  ██║██║ ██╔╝██╔════╝██╔══██╗██║████╗  ██║     ║
                   ║    ██║     ██║██╔██╗ ██║█████╔╝ █████╗  ██║  ██║██║██╔██╗ ██║     ║
                   ║    ██║     ██║██║╚██╗██║██╔═██╗ ██╔══╝  ██║  ██║██║██║╚██╗██║     ║
                   ║    ███████╗██║██║ ╚████║██║  ██╗███████╗██████╔╝██║██║ ╚████║     ║
                   ║    ╚══════╝╚═╝╚═╝  ╚═══╝╚═╝  ╚═╝╚══════╝╚═════╝ ╚═╝╚═╝  ╚═══╝     ║
                   ║                                                                   ║
                   ║    ███████╗██████╗ ██╗██████╗ ███████╗██████╗      ^.-.^          ║
                   ║    ██╔════╝██╔══██╗██║██╔══██╗██╔════╝██╔══██╗    '^\+/^`         ║
                   ║    ███████╗██████╔╝██║██║  ██║█████╗  ██████╔╝    '/`"'\`         ║
                   ║    ╚════██║██╔═══╝ ██║██║  ██║██╔══╝  ██╔══██╗                    ║
                   ║    ███████║██║     ██║██████╔╝███████╗██║  ██║                    ║
                   ║    ╚══════╝╚═╝     ╚═╝╚═════╝ ╚══════╝╚═╝  ╚═╝                    ║
                   ║    ═══╪══╪═╪═╪═══╪════════════════════════════════════════════    ║
                   ║                                                                   ║
                   ║               Professional Network Profile Scraper                ║
                   ║                ━━━ Weaving Through Networks ━━━                   ║
                   ║                                                                   ║
                   ╚═══════════════════════════════════════════════════════════════════╝
