---
title: Configuration
description: The .env and config.yaml files, and every setting.
---

Both files are read from the folder you run the command in, and `linkedin-spider init` writes both.

## `.env`

Holds secrets, readable only by you:

| Variable | Used for |
|---|---|
| `LINKEDIN_EMAIL`, `LINKEDIN_PASSWORD` | Logging in to LinkedIn. A visible browser waits up to 5 minutes for 2FA or a check. |
| `ANTHROPIC_API_KEY` | Optional. Overrides the key or sign-in from `linkedin-spider login`, which work in every folder. |

## `config.yaml`

Holds everything else ([full template](https://github.com/alexcolls/linkedin-spider/blob/main/config.yaml)). An environment variable with a setting's name in capitals overrides it, e.g. `HEADLESS=true`.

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
