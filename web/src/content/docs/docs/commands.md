---
title: Command reference
description: Every linkedin-spider command, with its arguments, options, defaults and examples.
---

```
linkedin-spider [COMMAND] [ARGUMENTS] [OPTIONS]
```

Run `linkedin-spider` with no command to open [the chat](/docs/chat/), and `/menu` there for the classic menu. `linkedin-spider <command> --help` prints the options below from the version you have installed.

Every command but [`mcp`](#mcp) reads `config.yaml` and `.env` from the folder you run it in, and saves to [your data folder](/docs/files/). It exits with status `1` when it fails, so you can chain commands with `&&` in scripts.

## At a glance

| Command | What it does |
|---|---|
| [`init`](#init) | Write `config.yaml` and a private `.env` to the current folder |
| [`login`](#login) | Sign in to Claude, or save an API key for every folder |
| [`doctor`](#doctor) | Check Chrome, credentials and settings |
| [`jobs`](#jobs) | Find, rank and save open jobs from a plain-language request |
| [`me`](#me) | Capture your LinkedIn profile and photo |
| [`notes`](#notes) | Edit the facts about you that LinkedIn doesn't show |
| [`cv`](#cv) | Write a tailored, reviewed and designed CV (and cover letter) per job |
| [`apply`](#apply) | Fill and submit applications |
| [`questions`](#questions) | Answer once what your waiting applications ask |
| [`applications`](#applications) | List your applications and where each stands |
| [`inbox`](#inbox) | Draft and send replies to the LinkedIn messages waiting on you |
| [`search`](#search) | Find people for a list through Google |
| [`scrape`](#scrape) | Read the profiles a list found |
| [`outreach`](#outreach) | Write to the people in a list |
| [`investors`](#investors-and-clients) | Find investors and write to them, in one command |
| [`clients`](#investors-and-clients) | Find clients and write to them, in one command |
| [`people`](#people) | Show your lists, or the people in one |
| [`mcp`](#mcp) | Let AI apps such as Claude Code or Cursor use linkedin-spider |
| [`version`](#version) | Show the version |

## Setup

### `init`

Set up the current folder: write `config.yaml` from the [template](/docs/configuration/#configyaml), then ask for your LinkedIn email, password and Anthropic API key. The email and password go in a `.env` that only you can read. The API key is checked with Claude and saved for your user, so every folder can use it.

```bash
linkedin-spider init
linkedin-spider init --force   # start over: overwrite both files
```

| Option | Default | |
|---|---|---|
| `--force` | off | Overwrite an existing `.env` and `config.yaml`. Without it, existing files are kept. |

Press Enter at any prompt to skip it. Without a LinkedIn password you log in once in the browser window, and the session is kept.

### `login`

Sign in to Claude. If the [`ant` CLI](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart) is installed, you can sign in with your browser (`ant auth login`). Otherwise paste an [API key](https://platform.claude.com/keys/api-keys): it's checked, then saved where only you can read it (see [Your files](/docs/files/#outside-the-data-folder)).

```bash
linkedin-spider login
```

An `ANTHROPIC_API_KEY` in your environment or `.env` wins over both, and `login` warns you when one is set. In the chat, `/login` does the same.

### `doctor`

Check what linkedin-spider needs, without calling LinkedIn or Claude: `config.yaml` and `.env` in this folder, a writable data folder, a LinkedIn login, Claude access, and that Chrome starts.

```bash
linkedin-spider doctor
linkedin-spider doctor --no-chrome   # skip starting Chrome
```

```
✓ .env           found in /home/you/job-hunt
✓ config.yaml    found in /home/you/job-hunt
✓ Data folder    /home/you/.local/share/linkedin-spider/data
✓ LinkedIn login saved browser session in /home/you/.local/share/linkedin-spider/chrome-profile
✓ Claude         API key set, model claude-opus-5-5
✓ Chrome         chrome 143.0.7499.40, chromedriver 143.0.7499.40
✓ All set
```

| Option | Default | |
|---|---|---|
| `--chrome` / `--no-chrome` | `--chrome` | Also start Chrome, without a window, to check it works |

`✓` is fine, `⚠` means a feature needs that setup, and `✗` must be fixed first. Each line says how to fix it, and `doctor` exits with `1` when anything is `✗`.

## Job hunter

### `jobs`

```bash
linkedin-spider jobs "<request>" [OPTIONS]
```

Turn a plain-language request into LinkedIn job searches, run them, rank each job from 0 to 10 by how well it fits your request and [your profile](#me), and save the jobs best first to `data/jobs_<timestamp>.csv` in [your data folder](/docs/files/). [More about finding jobs](/docs/jobs/).

| Argument | |
|---|---|
| `REQUEST` | Required. What you're looking for, in your own words: role, seniority, location, remote or on-site, job type, how recent, Easy Apply only. |

| Option | Default | |
|---|---|---|
| `--max`, `-n` | Claude's plan | Most jobs to collect |
| `--min-fit` | `4` | Drop ranked jobs that fit less (0–10) |
| `--rank` / `--no-rank` | `--rank` | Have Claude rank the jobs. `--no-rank` keeps everything, unranked. |
| `--output`, `-o` | `jobs` | File name, without extension: `jobs_<timestamp>.csv` |

```bash
linkedin-spider jobs "remote senior Python backend roles in Spain, posted this week, Easy Apply only"
linkedin-spider jobs "junior data analyst, Berlin or remote in Germany" --max 40 --min-fit 6
linkedin-spider jobs "freelance React contracts in the EU" --no-rank -o react-contracts
```

### `me`

```bash
linkedin-spider me [PROFILE_URL] [OPTIONS]
```

Read your LinkedIn profile into `data/me.json`: About, experience, education, skills, languages, certifications, projects, volunteering, honors and courses. Your profile photo goes to `data/photo.jpg`, and you're asked for the contact details to print. [More about your profile](/docs/cv/#your-profile).

| Argument | |
|---|---|
| `PROFILE_URL` | Optional. Your profile URL. By default it's found from the logged-in session. |

| Option | Default | |
|---|---|---|
| `--refresh` | off | Read it again from LinkedIn, after you change your profile there |
| `--photo-only` | off | Only save your profile photo |

```bash
linkedin-spider me
linkedin-spider me https://www.linkedin.com/in/your-name/
linkedin-spider me --refresh
```

### `notes`

Open `data/notes.md` in `$VISUAL`, `$EDITOR` or your system's text editor. It holds facts LinkedIn doesn't show, such as achievements with numbers, an old CV, notice period, salary expectations or work permit. CVs, cover letters, form answers and message replies use them. [See an example](/docs/cv/#your-notes).

```bash
linkedin-spider notes
EDITOR=nano linkedin-spider notes
```

### `cv`

```bash
linkedin-spider cv [OPTIONS]
```

For each job in the newest jobs file, write a CV from your profile and notes. A reviewer agent checks it against the job and a designer agent styles it, then it opens for your approval. [More about CVs](/docs/cv/).

| Option | Default | |
|---|---|---|
| `--jobs`, `-j` | newest `data/jobs_*.csv` | A jobs CSV from `jobs`, or a text file with one LinkedIn job URL per line |
| `--pages`, `-p` | `2` | Most pages per CV: `1` or `2` |
| `--cover-letters` | off | Also write a one-page cover letter per job, as PDF and plain text |
| `--docx` | off | Also save a Word version of each CV |
| `--rebuild` | off | Write new ones for jobs that already have them |
| `--review` / `--no-review` | `cv.review` | The reviewer agent |
| `--design` / `--no-design` | `cv.design` | The designer agent |
| `--photo` / `--no-photo` | `cv.photo` | Your photo on CVs and letters |
| `--theme` | `cv.theme` | Print with a [linkedin-cv](https://github.com/alexcolls/linkedin-cv) theme in place of the designer, e.g. `modern`. `--theme ''` uses linkedin-spider's own design. |
| `--auto` / `--no-auto` | `apply.auto` | Don't open each document for your approval |

```bash
linkedin-spider cv --pages 1 --cover-letters
linkedin-spider cv --jobs ~/.local/share/linkedin-spider/data/jobs_20261222_091500.csv --docx
linkedin-spider cv --jobs picked.txt --no-design --theme modern
```

### `apply`

```bash
linkedin-spider apply [OPTIONS]
```

For each job, fill the application form with the job's CV, a cover letter when the form takes one, and your answers, then show you everything before Submit. CVs missing on the way are written first. [More about applying](/docs/apply/).

| Option | Default | |
|---|---|---|
| `--jobs`, `-j` | newest `data/jobs_*.csv` | A jobs CSV, or a text file of LinkedIn job URLs |
| `--external` | off | Also apply on Greenhouse and Lever company sites for jobs without Easy Apply |
| `--cv` | | Send this PDF to every job instead of writing a CV for each. Cover letters are then written only when a form requires one. |
| `--cover-letters` / `--no-cover-letters` | `apply.cover_letters` | Write a cover letter when a form has a place for one |
| `--auto` / `--no-auto` | `apply.auto` | No previews, questions or confirmations: submit by itself |
| `--pages`, `-p` | `2` | Most pages for CVs written on the way |
| `--review`, `--design`, `--photo`, `--theme` | as for `cv` | For CVs and letters written on the way |

```bash
linkedin-spider apply
linkedin-spider apply --external --no-cover-letters
linkedin-spider apply --jobs picked.txt --cv ~/Documents/cv-2026.pdf
```

A run submits at most **10 applications**. When it ends, you're asked what its waiting jobs need (see [`questions`](#questions)).

### `questions`

Some forms ask what your profile, notes and saved answers can't settle, such as salary, notice period or years with a tool. Those jobs wait. `questions` puts what they ask to you in at most 8 general questions, keeps your answers in your notes, and the next `apply` tries those jobs again. Jobs posted more than 30 days ago are left out.

```bash
linkedin-spider questions
```

### `applications`

List every application with the date, the documents sent and where it stands.

```bash
linkedin-spider applications
linkedin-spider applications --check
```

| Option | Default | |
|---|---|---|
| `--check` | off | First read your applied jobs on LinkedIn, and record what changed |

The statuses are `applied`, `viewed`, `downloaded` (your resume), `rejected`, `closed` and `other`. With `--check`, jobs you applied to outside linkedin-spider are added too.

### `inbox`

Scroll your LinkedIn inbox (up to 200 conversations), pick the ones waiting on your reply, and draft each reply from your profile, notes and applications. You send, skip or change each one, at most **10 per run**. [More about the inbox](/docs/apply/#answer-your-messages).

| Option | Default | |
|---|---|---|
| `--auto` / `--no-auto` | `messages.auto` | Send replies that commit you to nothing without showing them first |
| `--list` | off | Only list the conversations kept (answered, skipped or pending), without opening a browser |

```bash
linkedin-spider inbox
linkedin-spider inbox --list
```

## People and outreach

A *list* is a name you choose, like `doctors` or `cto-fintech`. It's kept in `data/people/<list>.json` with who it's for, what you need from them, and everyone found, read and contacted. [More about people and outreach](/docs/profiles/).

### `search`

```bash
linkedin-spider search <LIST> ["who you're looking for"] [OPTIONS]
```

Claude turns your description into several Google searches, with synonyms and local languages, and shows them for you to confirm. It then screens the results, so only likely matches are opened on LinkedIn later.

| Argument | |
|---|---|
| `LIST` | Required. The list's name. |
| `AUDIENCE` | Who you're looking for, kept with the list. Needed the first time. |

| Option | Default | |
|---|---|---|
| `--max-pages`, `-n` | `scraper.max_search_pages` (5) | Google result pages per search |
| `--urls`, `-u` | | Add the profile URLs in this file, one per line, instead of searching |
| `--yes`, `-y` | off | Run Claude's searches without asking |

```bash
linkedin-spider search doctors "Doctors in Barcelona who run their own private clinic"
linkedin-spider search doctors              # more, with new searches
linkedin-spider search doctors --urls found-by-hand.txt
```

### `scrape`

```bash
linkedin-spider scrape <LIST> [OPTIONS]
```

Open the list's likely matches on LinkedIn, best first. For each person, Claude keeps their role, employer, location, a short About, experience, education, facts worth mentioning, connection degree and how well they fit the list. Run it again to carry on where it stopped.

| Option | Default | |
|---|---|---|
| `--max`, `-n` | `50` | Profiles to read in this run |
| `--min-fit` | `5` | Leave out search results that fit less (0–10) |

### `outreach`

```bash
linkedin-spider outreach <LIST> ["what you need"] [OPTIONS]
```

For each person who fits well, draft a message from your profile, your notes and what you need. Your connections get a message of up to 400 characters. Everyone else gets InMail of up to 400 when LinkedIn lets you send it (Premium, or a free message to an open profile), and otherwise a connection request with a note of up to 200. You send, change or decline each one. People who accepted a request get their message on a later run.

| Argument | |
|---|---|
| `LIST` | Required. The list's name. |
| `GOAL` | What you need from them, kept with the list. Needed the first time. |

| Option | Default | |
|---|---|---|
| `--min-fit` | `6` | Leave out people who fit the list less (0–10) |
| `--max`, `-n` | `10` | Most to send this run, up to 100. Connection requests stop at 100 a week anyway. |
| `--auto` / `--no-auto` | `outreach.auto` | Send each draft without showing it. A person Claude would skip is never contacted. |

Nobody is contacted twice, from any list.

### `investors` and `clients`

```bash
linkedin-spider investors ["what you need"] [OPTIONS]
linkedin-spider clients ["what you need"] [OPTIONS]
```

The whole of [`search`](#search), [`scrape`](#scrape) and [`outreach`](#outreach) in one command, for two common needs. Claude asks what it can't tell from your profile and notes. For investors, that's what you're raising, the round, the sector and the kind of investor. For clients, it's what you sell, to whom, and who decides. It then shows who it will look for and what it will ask them, for you to confirm. After that it searches only when the people found so far run out, reads their profiles, and drafts each message.

Run it again, for example every day, to carry on: people who accepted get their message, and the next ones are contacted. The list is called `investors` or `clients`, unless you pass `--list`.

| Argument | |
|---|---|
| `REQUEST` | Optional. What you need, in your own words. Claude asks about the rest. Needed again only to change who you look for. |

| Option | Default | |
|---|---|---|
| `--max`, `-n` | `10` | Most to contact this run, up to 100 |
| `--auto` / `--no-auto` | `outreach.auto` | Send each draft without showing it, and search without asking |
| `--list`, `-l` | `investors` / `clients` | The list to keep them in, for more than one campaign |
| `--yes`, `-y` | off | Search without asking you first |

```bash
linkedin-spider investors "pre-seed for a B2B scheduling app for clinics, €500k, Spain"
linkedin-spider clients "clinic owners in Barcelona for our booking software" --list clinics-bcn
linkedin-spider investors                  # carry on: message who accepted, contact the next ones
```

### `people`

```bash
linkedin-spider people           # your lists
linkedin-spider people doctors   # who's in one, how well each fits, who was contacted
```

## Other

### `mcp`

```bash
linkedin-spider mcp [OPTIONS]
```

The [MCP server](/docs/mcp/) that AI apps start. Run it yourself to see the line that adds it to Claude Code, Codex, VS Code, Cursor and others.

| Option | Default | |
|---|---|---|
| `--folder` | `~/.local/share/linkedin-spider` | The folder with your `config.yaml` and `.env`. The folder an app has open is never read. |

### `version`

```bash
linkedin-spider version
```

### Updates

Each time it starts, `linkedin-spider` checks GitHub for a newer release (except as [`mcp`](#mcp)). If there is one, it installs it and carries on with it. On Windows it tells you the line to run instead. A copy installed from a source checkout is never updated.
