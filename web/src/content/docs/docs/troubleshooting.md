---
title: Troubleshooting
description: Fixes for the problems people run into most, by the message you see.
---

Start with `linkedin-spider doctor`: it checks your files, LinkedIn login, Claude access and Chrome, and says how to fix what it finds. For more detail on any run, look in `logs/linkedin-spider.log` in the folder you ran it from (for an [AI app](/docs/mcp/), in `~/.local/share/linkedin-spider/logs/`), or run it again with `LOG_LEVEL=DEBUG`.

## Installing

### `linkedin-spider`: command not found, right after installing

Open a new terminal. The installer added its folder to your PATH, and terminals that were already open don't see that yet. If it's still not found, run `uv tool update-shell` (or `pipx ensurepath`) and open another one.

### "linkedin-spider X is out. Update with: …" on Windows

Windows can't replace a program while it runs, so updates there aren't automatic. Run the line it shows, which is the same one you installed with.

## Chrome

### "Chrome is already open with linkedin-spider's profile"

Another run, or a Chrome window it left open, still uses the saved browser profile. That includes a task an AI app started. Close that window, or let the other run finish or stop it, then try again.

### Chrome won't start ("session not created", "only supports Chrome version …")

The `chromedriver` on your PATH belongs to a different Chrome version. Point `browser.binary` in `config.yaml` at a matching browser (e.g. `/usr/bin/chromium`), or update or remove that chromedriver so Selenium fetches the right one. `linkedin-spider doctor` shows which versions it found.

### A CAPTCHA or security check appears

Solve it in the browser window: the run waits, then carries on by itself. That needs a visible browser, so keep `browser.headless: false`. To give up on a LinkedIn check or a Google CAPTCHA instead, `/stop` in the chat, or ask your AI app to stop the task.

## Claude

### "Run `linkedin-spider login`" or "Claude rejected the credentials"

Run `linkedin-spider login` (or `/login` in the chat). It signs you in with your browser when the `ant` CLI is installed. Otherwise it checks the API key you paste and saves it in your user's config folder, readable only by you, so it works from any folder. An `ANTHROPIC_API_KEY` in your environment or `.env` wins over both, so remove an old one there. `linkedin-spider doctor` tells you which one it found.

### "Claude's rate limit was reached"

Wait a minute and run the same command again: work that's already saved is kept, and jobs that already have a CV skip ahead. If it happens often, your API plan's limits are low for three CVs at a time. Try `ai.model: claude-sonnet-5-5` or `--no-review --no-design`.

### "Claude API error 400: … credit balance is too low"

Add credits on the [Claude Platform](https://platform.claude.com), then run it again.

## LinkedIn

### LinkedIn login fails, or a run stops at a login wall

Use a visible browser (`browser.headless: false`), so you can complete 2FA or a security check in the window. It waits up to 5 minutes, or until you stop the task. A `scrape` that stops keeps what it read: run it again to carry on.

### Easy Apply buttons aren't found

Set LinkedIn's language to English or Spanish. If LinkedIn changed its layout, [open an issue](https://github.com/alexcolls/linkedin-spider/issues) with the job URL and the log from `logs/`.

### Connection requests stop going out

LinkedIn allows about 100 connection requests a week. linkedin-spider stops at 100 in 7 days, or sooner if LinkedIn says so. Your connections still get messages. See [LinkedIn's limits](/docs/profiles/#linkedins-limits).

### "No InMail this month: connection requests instead"

LinkedIn refused InMail: there's no Premium on your account, or this month's credits are used up. People you aren't connected to get connection requests instead, and InMail is tried again next month. If you've just added credits, delete `data/inmail-limit.txt` to try it now.

## Job hunter

### "No profile yet. Run: linkedin-spider me …"

`cv`, `apply` and `inbox` need your profile. Run `linkedin-spider me`, check `data/me.json`, then try again.

### "No jobs file. Run `linkedin-spider jobs` or pass --jobs"

`cv` and `apply` use the newest `jobs_*.csv` in [your data folder](/docs/files/). Run `linkedin-spider jobs "…"` first, or pass `--jobs` with a CSV or a text file of job URLs.

### "No jobs found" or "No job fits well enough"

Widen the request: a bigger area, a longer time ("this month" in place of "this week"), or no "Easy Apply only". To see everything it found, use `--min-fit 0` or `--no-rank`.

### A job is skipped with questions left for you

Its form asked something your profile, notes and saved answers don't say. Run `linkedin-spider questions`, answer once, then run `apply` again. [How questions are answered](/docs/apply/#how-questions-are-answered).

### "CV themes need the linkedin-cv command"

Install it with `uv tool install git+https://github.com/alexcolls/linkedin-cv`, or set `cv.theme: ""` to use the designer agent.

### A CV has something wrong in it

Fix the fact in `data/me.json` or `data/notes.md`, then delete that CV's PDF from `data/cvs/` and run `linkedin-spider cv` again (or `cv --rebuild` to write them all again). For a change in style, type it when the CV opens for your approval: it's saved in `data/preferences.md` for every later CV.

## AI apps (MCP)

### The app doesn't show linkedin-spider's tools

Apps load their servers when they start: open a new session, or restart the app. Check the line you added: run `linkedin-spider mcp` in a terminal and paste the one it prints, which has the full path. In Claude Code, `claude mcp get linkedin-spider` shows whether it connects. The server takes a few seconds to start.

### A send never goes out from `claude -p` or a script

An app that runs without you, such as `claude -p`, closes every confirmation dialog, so nothing is sent and the question stays open. Do it in an interactive session, where you can answer.

### It uses other settings than your terminal

The server reads `config.yaml` and `.env` from `~/.local/share/linkedin-spider`, never from the project the app has open. Copy yours there, or add the server with `--folder`: run `linkedin-spider mcp --folder ~/job-hunt` for the lines to paste. See [Settings](/docs/mcp/#settings).

### It runs an older version

The server doesn't update itself. Run `linkedin-spider version` in a terminal, which does, then restart the app.

## Still stuck?

[Open an issue](https://github.com/alexcolls/linkedin-spider/issues) with what you ran, what you expected, the output of `linkedin-spider doctor` and the relevant part of the log. Remove personal details first.
