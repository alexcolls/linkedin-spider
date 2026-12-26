---
title: Recipes
description: Short, copy-and-paste answers to "how do I…", for the job hunter, follow-up, outreach and settings.
---

Each recipe is a few commands you can paste. Run them in your [work folder](/docs/quick-start/). In [the chat](/docs/chat/), you can ask for most of them in your own words.

## Job hunter

### Apply to jobs you picked yourself

Collect the job URLs from LinkedIn in a text file, one per line, and pass it with `--jobs`:

```text title="picked.txt"
https://www.linkedin.com/jobs/view/4123456789/
https://www.linkedin.com/jobs/view/4123987654/
```

```bash
linkedin-spider cv --jobs picked.txt --cover-letters
linkedin-spider apply --jobs picked.txt
```

In the chat or an AI app, paste the links or name the jobs instead.

### Send one CV you already have to every job

```bash
linkedin-spider jobs "data engineer, remote in the EU, posted this week"
linkedin-spider apply --cv ~/Documents/cv-2026.pdf
```

No CVs are written. Cover letters are written only when a form requires one.

### Apply only to the best few

Keep just the strongest fits, then apply:

```bash
linkedin-spider jobs "staff engineer, fintech, London or remote UK" --min-fit 8 --max 10
linkedin-spider apply
```

Or edit the newest `jobs_*.csv` in [your data folder](/docs/files/) and delete the rows you don't want.

### Apply on company sites too

```bash
linkedin-spider apply --external
```

Greenhouse and Lever forms are filled like Easy Apply. Other sites are logged in `data/applications.csv` with their link, for you to apply by hand.

### Write CVs in Word format

```bash
linkedin-spider cv --docx
```

Each CV is saved as `.docx` next to its PDF in `data/cvs/`.

### Write a CV again after you change your profile

```bash
linkedin-spider me --refresh
linkedin-spider cv --rebuild
```

### Spend less on Claude

```bash
AI_MODEL=claude-sonnet-5-5 linkedin-spider cv --no-review --theme modern
```

Or set it for good in [`config.yaml`](/docs/configuration/#a-cheaper-setup).

### Run a full search from a script

Every command exits with `1` when it fails, so you can chain them:

```bash
#!/usr/bin/env bash
set -e
cd ~/job-hunt
linkedin-spider applications --check
linkedin-spider jobs "remote senior Python backend roles in Spain, posted this week" --min-fit 6
linkedin-spider apply
```

`apply` still asks you before every Submit. To leave you out entirely, add `--auto`, but read [Automatic mode](/docs/apply/#automatic-mode) first.

## Follow-up

### Your weekly routine

```bash
linkedin-spider applications --check   # what changed on LinkedIn
linkedin-spider inbox                  # answer recruiters
linkedin-spider questions              # unblock jobs that wait on you
```

### See your conversations without opening a browser

```bash
linkedin-spider inbox --list
```

### Stop being asked the same thing in messages

Tell Claude when it asks, for example "always decline unpaid tests". It's kept in `data/messages-memory.md`. You can also write there yourself:

```markdown title="data/messages-memory.md"
- Decline relocation outside the EU.
- I'm available to start from 1 February 2027.
```

### Correct an answer a form was given

Edit `data/answers.yaml`. The next application that asks the same question uses your new answer.

## Outreach

### Ask experts for feedback

```bash
linkedin-spider search clinics "Owners of small physiotherapy clinics in Madrid"
linkedin-spider scrape clinics --max 30
linkedin-spider outreach clinics "I'm building booking software for small clinics and want 15 minutes of feedback"
```

### Reach hiring managers at the companies you applied to

```bash
linkedin-spider search hm-backend "Engineering managers and heads of backend at Acme Pay, Northwind and Globex"
linkedin-spider scrape hm-backend
linkedin-spider outreach hm-backend "I applied for the senior backend role on your team and would love to hear what matters most for it"
```

### Add people you found yourself

```bash
linkedin-spider search clinics --urls more-clinics.txt
linkedin-spider scrape clinics
```

### Follow up with people who accepted your request

Run `outreach` on the list again every week or two. People who accepted get a message first, for you to approve:

```bash
linkedin-spider outreach clinics
```

### Find investors for a round

```bash
linkedin-spider investors "pre-seed for a B2B scheduling app for clinics, Spain"
```

Claude asks what it needs to know (the round, the amount, the kind of investor), finds and reads matching profiles, and drafts each message for you. Run `linkedin-spider investors` again every day or two to carry on.

### Find your first clients

```bash
linkedin-spider clients "owners of physiotherapy clinics in Madrid, for our booking software"
```

### Keep a campaign going every day

Once you trust its drafts, run it daily from cron, with `browser.headless: true` in your work folder's `config.yaml`:

```bash
0 10 * * * cd ~/job-hunt && ~/.local/bin/linkedin-spider clients --auto
```

See [Every day](/docs/profiles/#every-day) for what it can't do without a window.

## AI apps

### Add it to Claude Code

```bash
claude mcp add --scope user linkedin-spider -- linkedin-spider mcp
```

Open a new Claude Code session and ask "Read my LinkedIn profile". For other apps, `linkedin-spider mcp` prints the line to paste, with the full path. [More about AI apps](/docs/mcp/).

### Use your work folder's settings in an AI app

```bash
cd ~/job-hunt
linkedin-spider mcp --folder .
```

Remove the one you added before (in Claude Code, `claude mcp remove linkedin-spider -s user`), then paste the line it prints.

## Settings

### Use Chromium instead of Chrome

```yaml title="config.yaml"
browser:
  binary: "/usr/bin/chromium"
```

### Keep two job hunts apart

Give each folder its own data and browser profile. See [Two separate job hunts](/docs/configuration/#two-separate-job-hunts).

### Try something without touching your data

```bash
DATA_DIR=/tmp/try linkedin-spider jobs "…"
```

### Log out of LinkedIn

```bash
rm -rf ~/.local/share/linkedin-spider/chrome-profile
```

The next run that needs LinkedIn logs in again with the email and password in `.env`, or asks you to log in in the browser window if there are none.
