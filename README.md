# 🕷️ LinkedIn Spider

<div align="center">

![LinkedIn Spider](https://img.shields.io/badge/LinkedIn-Spider-blue?style=for-the-badge&logo=linkedin)
[![Python](https://img.shields.io/badge/Python-3.11+-blue?style=for-the-badge&logo=python)](https://www.python.org)
[![Poetry](https://img.shields.io/badge/Poetry-Dependency%20Manager-blue?style=for-the-badge&logo=poetry)](https://python-poetry.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

**A CLI for LinkedIn: find profiles, find jobs, build tailored CVs with Claude, and apply through Easy Apply**

> **📦 PyPI Package Name:** This project is available on PyPI as [`linkedin-tarantula`](https://pypi.org/project/linkedin-tarantula/) because `linkedin-spider` was already taken by another project. The GitHub repository remains `linkedin-spider`.

</div>

---

## 📖 Overview

LinkedIn Spider is a command-line tool with two halves. Both run on one machine, in a real browser, with delays between pages.

- **Profiles:** find LinkedIn profiles through Google Search, then open each one to collect its data.
- **Job hunter:** describe the job you want in your own words, get the open jobs as a CSV, build a CV for each one from your own LinkedIn profile, and apply through Easy Apply, confirming every application.

## ✨ Features

- 💼 **Job Search from a Prompt** - Describe the job you want; Claude asks about anything unclear, ranks what it finds by fit, and the open jobs go to a CSV
- 📄 **Tailored CVs** - A 1-2 page PDF per job (and optionally a Word file and a cover letter), written only from your LinkedIn profile and focused on that job
- 🚀 **Guided Applications** - Fills Easy Apply, or a Greenhouse or Lever form on the company's site, with the job's CV and your answers, and waits for your yes before every Submit
- 🔍 **Smart Search** - Find profiles via Google Search
- 🎨 **Beautiful CLI** - Interactive arrow-key menu navigation with ASCII art
- 📊 **Data Export** - Export to CSV, JSON, or Excel formats, safe to open in a spreadsheet
- 🔐 **Secure** - Credentials from the environment, and output files only you can read
- 🛑 **Stops When Blocked** - Stops at a login wall or after repeated failures, ready to resume
- 🤖 **CAPTCHA Handler** - Detects CAPTCHAs, waits for you to solve them, then carries on
- 🎮 **Interactive Menu** - Navigate with arrow keys (↑↓) and Enter
- 💾 **Resume Support** - Interrupt and resume scraping sessions without losing anything
- 🤝 **Guided Connect** - Send connection requests one at a time, confirming each person
- 🔍 **Dry Run Mode** - Preview URLs before scraping
- 📊 **Smart Statistics** - Detailed progress and success rate tracking
- 🔧 **Debug Mode** - Verbose logging for troubleshooting

## 📦 Installation

### Option 1: PyPI Installation (Recommended)

> **Note:** The PyPI package is named `linkedin-tarantula` (not `linkedin-spider`) because the latter name was already taken.

```bash
# Install from PyPI
pip install linkedin-tarantula

# Or with Excel export support
pip install linkedin-tarantula[excel]
```

This installs the `linkedin-spider` command globally.

### Option 2: Quick Install from Source

```bash
# Clone the repository
git clone https://github.com/alexcolls/linkedin-spider.git
cd linkedin-spider

# Run the installation script
./install.sh
```

The installation script provides three options:

1. **System Installation** - Installs globally as `linkedin-spider` command
2. **Development Installation** - Installs locally with Poetry for testing
3. **Both** - Installs both system and development modes

### Option 3: Development Installation

```bash
# Install from source with Poetry
poetry install

# Optional: Install with Excel support
poetry install -E excel

# Run it
poetry run linkedin-spider
```

### Option 4: Install from GitHub (Direct)

```bash
# Install directly from GitHub
pip install git+https://github.com/alexcolls/linkedin-spider.git

# Or with Excel support
pip install "linkedin-tarantula[excel] @ git+https://github.com/alexcolls/linkedin-spider.git"
```

## ⚙️ Configuration

### 1. Environment Variables

```bash
cp .env.sample .env
# Edit .env with your LinkedIn credentials
```

`.env` holds secrets only and is read from the folder you run `linkedin-spider` in:

- `LINKEDIN_EMAIL` / `LINKEDIN_PASSWORD` - needed to scrape profiles and for the job hunter
- `ANTHROPIC_API_KEY` - needed for the job hunter ([get one](https://console.anthropic.com)). Not needed if you've run `ant auth login`.

### 2. Configuration File

Edit `config.yaml` for everything else (delays, export format, logging, etc.). An environment variable with the same name overrides it.

- `ai.model` - the Claude model for the job hunter (default `claude-opus-5-5`; `claude-sonnet-5-5` costs about half)
- `browser.binary` - the Chrome or Chromium to use, e.g. `/usr/bin/chromium`. Set it if Chrome won't start because the `chromedriver` on your PATH is for a different Chrome version.

## 🎯 Usage

### Quick Start

```bash
# If installed from PyPI (pip install linkedin-tarantula)
linkedin-spider

# If installed from source with system mode
linkedin-spider

# If installed with development mode
./run.sh

# Or with Poetry directly
poetry run python -m linkedin_spider
```

### Interactive Mode

The CLI provides an interactive menu with ASCII art and arrow-key navigation:

```bash
linkedin-spider  # or ./run.sh for development
```

**Navigation:**

- Use **↑↓ arrow keys** to navigate
- Press **Enter** to select
- Or type the **number** directly

Menu options:

1. 🔍 Search & Collect Profile URLs
2. 📊 Scrape Profile Data
3. 🤝 Auto-Connect to Profiles
4. 📁 View/Export Results
5. 💼 Find Jobs → CSV
6. 📄 Build Tailored CVs
7. 🚀 Guided Easy Apply
8. ⚙️ Configure Settings
9. ❓ Help
0. 🚪 Exit

### Command-Line Mode

```bash
# Search for profiles
linkedin-spider search "Python Developer" "San Francisco" --max-pages 10

# Scrape profiles from file
linkedin-spider scrape --urls data/profile_urls.txt --output results --format csv

# Dry run - preview URLs without scraping
linkedin-spider scrape --urls data/profile_urls.txt --dry-run

# Resume interrupted scraping
linkedin-spider scrape --resume session_20250110_143022

# Custom session name with debug mode
linkedin-spider scrape --urls data/profile_urls.txt --session my-scrape --debug

# Job hunter (see below)
linkedin-spider jobs "remote senior Python backend roles in Spain, posted this week"
linkedin-spider me https://www.linkedin.com/in/your-name
linkedin-spider cv --jobs data/jobs_20261130_101500.csv --pages 1 --cover-letters --docx
linkedin-spider apply --jobs data/jobs_20261130_101500.csv --external

# List active sessions
linkedin-spider sessions

# Clean up session files
linkedin-spider sessions --cleanup

# Show version
linkedin-spider version
```

## 💼 Job Hunter

Three steps, each its own command and menu item. They need your LinkedIn login and Claude credentials (see Configuration). Set LinkedIn's language to English: Easy Apply is driven by English button labels.

### 1. Find jobs → CSV

```bash
linkedin-spider jobs "remote senior Python backend roles in Spain, posted this week, Easy Apply only"
```

Claude turns your request into LinkedIn job searches. If something that changes the search is unclear, it asks first, the way a person would:

```
? Which seniority are you after?
  1. Mid-senior
  2. Senior and above
  3. Any
➤ Pick a number, or type your own answer: 2
```

You see the plan (keywords, locations, filters) and confirm it. The search reads LinkedIn's public job pages, so it doesn't need a login. `--max 20` caps the number of jobs.

Claude then ranks what was found from 0 to 10 by how well each job fits your request, and your profile if you've captured it (step 2). It only sees titles, companies and locations, so this is a quick first sort. Jobs below `--min-fit` (default 4) are dropped; `--no-rank` keeps everything unranked.

The jobs are saved to `data/jobs_<timestamp>.csv`, best first (`job_id, url, title, company, location, posted, easy_apply, fit, fit_reason, search`).

### 2. Tailored CVs

```bash
linkedin-spider me https://www.linkedin.com/in/your-name   # once
linkedin-spider cv --jobs data/jobs_<timestamp>.csv --pages 1 [--cover-letters] [--docx]
```

`me` reads your profile once: About, experience, education, skills, languages, certifications, projects, volunteering, honors and courses. Claude structures it into `data/me.json`, and you're asked for the contact details to print. **Review and edit `data/me.json`**: it's the only source of facts for every CV and form answer. Run `me --refresh` after you update LinkedIn.

`cv` writes a CV for each job in the file (or a text file of job URLs):

- your About rewritten into a summary aimed at the job
- the most relevant roles and bullets first, rephrased toward what the job asks for
- skills ordered by the job's keywords, so applicant tracking systems find them
- in the job posting's language, on 1 or 2 A4 pages (`--pages`, default 2)

Nothing is made up. Each CV is checked against your profile, and any employer, job title, school, degree, date or language not in it is sent back to Claude to fix. A CV that's too long is shortened. PDFs go to `data/cvs/<job_id>-<company>-<title>.pdf`, with the structured CV next to each as JSON.

- `--docx` also saves a Word version, for sites that want one or for your own edits. It's built from the same CV, so adding it later costs nothing.
- `--cover-letters` also writes a one-page cover letter per job, from the same profile and the posting, to `data/cover-letters/` as PDF and plain text.
- Jobs that already have a CV are skipped; `--rebuild` writes new ones.

### 3. Guided applications

```bash
linkedin-spider apply --jobs data/jobs_<timestamp>.csv [--external] [--cover-letters]
```

For each job, the CV is built first if it doesn't exist yet. Its cover letter is attached too when there is one; `--cover-letters` writes any that are missing. The Easy Apply form is opened, the documents uploaded, and each question answered:

1. from `data/answers.yaml`, answers you've given before;
2. otherwise by Claude, only from your profile (years of experience with X, for example). Salary, notice period, visas and other personal questions are never guessed;
3. otherwise you're asked, and your answer is saved to `data/answers.yaml` for next time.

Before Submit you see every answer and the documents, and nothing is sent until you say yes. A run stops after 10 submitted applications.

**Company sites.** Jobs without Easy Apply send you to the company's own site. With `--external`, the tool follows the job's Apply link. If it leads to a **Greenhouse** or **Lever** form, single pages that need no account, it fills that form the same way and again waits for your yes. If a CAPTCHA appears after Submit, solve it in the browser window and the run carries on. Other sites (Workday, Taleo, company portals) are logged as `external` with their link, for you to apply by hand.

Every outcome (`applied`, `declined`, `external`, `skipped`) is appended to `data/applications.csv` with the company-site link when there is one, and jobs already applied to are skipped next time.

**Cost:** with `claude-opus-5-5`, a CV or a cover letter costs a few cents. Planning and ranking a search, or answering a form, cost less.

## 🚀 Advanced Features

### Resume Interrupted Scraping

If your scraping session is interrupted (Ctrl+C, network issues, etc.), you can resume exactly where you left off:

```bash
# Start scraping
linkedin-spider scrape --urls data/profile_urls.txt

# If interrupted, list sessions to find your session name
linkedin-spider sessions

# Resume from where you left off
linkedin-spider scrape --resume session_20250110_143022
```

Each profile is saved to the session as soon as it's scraped, so an interruption loses nothing. Ctrl+C exports what you have so far, and resuming retries failed URLs and exports the whole session.

A run also stops by itself, ready to resume, if LinkedIn shows a login wall or 5 profiles fail in a row.

### Guided Connect

Menu option 3 goes through your collected profiles and asks before each request, showing the person's name. It sends at most 10 requests per run. If it can't find a Connect button clearly belonging to that person, it skips them.

### Dry Run Mode

Preview what will be scraped before starting:

```bash
linkedin-spider scrape --urls data/profile_urls.txt --dry-run
```

This shows:
- ✅ List of URLs to scrape
- ✅ Total count
- ✅ No actual scraping or login

### Debug Mode

Get detailed logs for troubleshooting:

```bash
linkedin-spider scrape --urls data/profile_urls.txt --debug
```

### Session Management

View all active progress sessions:

```bash
# List all sessions with statistics
linkedin-spider sessions

# Delete all session files, including unfinished ones
linkedin-spider sessions --cleanup
```

### Custom Session Names

Use memorable session names instead of timestamps:

```bash
linkedin-spider scrape --urls data/profile_urls.txt --session my-project-name
linkedin-spider scrape --resume my-project-name
```

## 🗑️ Uninstallation

To remove LinkedIn Spider from your system:

```bash
./uninstall.sh
```

This will:

- Remove the system command (if installed)
- Clean up Poetry virtual environments
- Optionally remove .env and data files

## 🔧 Key Features Explained

### CAPTCHA Handling

LinkedIn Spider automatically detects and handles Google CAPTCHA challenges:

- **Automatic Detection**: Instantly detects when CAPTCHA appears
- **Clear Instructions**: Shows what to do in the terminal
- **Auto-Resume**: Automatically continues when CAPTCHA is solved (no manual Enter press needed!)
- **Progress Updates**: Shows elapsed time every 10 seconds
- **Smart Polling**: Checks every 2 seconds for resolution
- **Timeout Protection**: 5-minute maximum wait with fallback
- **Headless Mode**: Stops the search straight away, since nobody can solve a CAPTCHA there

### Data Directory

All data is saved in the `data/` folder in your current working directory:

- Profile URLs: `data/profile_urls.txt`
- Jobs: `data/jobs_YYYYMMDD_HHMMSS.csv`
- Your profile for CVs: `data/me.json`
- Tailored CVs: `data/cvs/`
- Cover letters: `data/cover-letters/`
- Saved form answers: `data/answers.yaml`
- Application log: `data/applications.csv`
- Exported profiles: `data/profiles_YYYYMMDD_HHMMSS.csv/json/xlsx`
- Session progress, including scraped profiles: `data/.progress_<session>.json`
- Logs: `logs/linkedin-spider.log`

Exports, session files, the job hunter's files and the log are readable only by you, because they hold personal data.

### Distributed Deployment (Unsupported)

The Docker and Kubernetes files, the `worker` command, cookie extraction and VPN switching are unsupported, and the distributed setup doesn't work. They're kept for reference, and only security problems get fixed. See [README-K8S.md](README-K8S.md).

## ⚠️ Legal & Ethical Considerations

- **Terms of Service**: LinkedIn's User Agreement prohibits automated access, and using this tool can get your account restricted. You're responsible for how you use it.
- **Personal Data**: Scraped profiles are personal data. Laws such as GDPR and CCPA may apply to collecting, storing and using them, even when the profile is public.
- **Connection Requests**: Requests reach real people. Only send ones you'd send by hand.
- **Job Applications**: Applications reach real recruiters. Read each CV and the answers before you confirm, and only apply where you'd apply by hand.
- **AI-written CVs**: Claude writes from your profile and is checked against it, but you're responsible for what you send. Keep `data/me.json` accurate.
- **Rate Limiting**: Keep the delays. They limit the load you put on the site.

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

Built with [Selenium](https://www.selenium.dev/), [Typer](https://typer.tiangolo.com/), [Rich](https://rich.readthedocs.io/), [Poetry](https://python-poetry.org/) and [Claude](https://www.anthropic.com/claude).

---

## 📞 Support

- **Issues**: [GitHub Issues](https://github.com/alexcolls/linkedin-spider/issues)
- **Discussions**: [GitHub Discussions](https://github.com/alexcolls/linkedin-spider/discussions)

---

## ⭐ Show Your Support

If this project helped you, please consider:

- ⭐ **Starring the repository**
- 🐛 **Reporting bugs**
- 💡 **Suggesting features**
- 🤝 **Contributing code**
- 📢 **Sharing with others**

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

---

<p align="center">
  <b>Made with ❤️ and 🐍 Python</b><br>
  <i>Get Linkedin profiles at scale</i>
</p>

<p align="center">
  <sub>© 2022 LinkedIn Spider | MIT License</sub>
</p>
