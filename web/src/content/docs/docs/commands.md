---
title: Commands
description: Every linkedin-spider command at a glance.
---

Run `linkedin-spider` with no command for [the chat](/docs/chat/) (`/menu` there opens the classic menu), or `linkedin-spider <command> --help` for every option.

| Command | What it does |
|---|---|
| `init` | Write `config.yaml` and a private `.env` to the current folder |
| `login` | Sign in to Claude, or save an API key for every folder |
| `doctor` | Check Chrome, credentials and settings |
| `jobs "<request>"` | [Find, rank and save open jobs](/docs/jobs/) |
| `me [profile-url]` | [Capture your profile](/docs/cv/#your-profile) into `data/me.json`, and your photo |
| `cv` | [Write a tailored, reviewed and designed CV](/docs/cv/) (and cover letter) per job |
| `apply` | [Fill and submit applications](/docs/apply/), with your confirmation or automatically |
| `applications [--check]` | [List your applications](/docs/apply/#follow-up) and where each stands |
| `inbox [--list]` | [Draft replies](/docs/apply/#follow-up) to the LinkedIn messages waiting on you, and send them; `--list` shows what's answered and pending |
| `notes` | [Edit your notes](/docs/cv/#your-notes): facts beyond your LinkedIn profile |
| `questions` | [Answer once](/docs/apply/#how-questions-are-answered) what your waiting applications ask, kept in your notes |
| `search <list> ["who"]` | [Find people for a list](/docs/profiles/) through Google; `--urls` adds them from a file |
| `scrape <list>` | Read the profiles a list found, best fit first |
| `outreach <list> ["what you need"]` | Write to the people in a list: you send, change or decline each one; `--max` sends more than 10 |
| `people [list]` | Show your lists, or the people in one |
| `version` | Show the version |
