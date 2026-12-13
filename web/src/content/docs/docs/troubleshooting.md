---
title: Troubleshooting
description: Fixes for the problems people run into most.
---

## `linkedin-spider`: command not found, right after installing

Open a new terminal: the installer added its folder to your PATH, and open terminals don't see that yet. If it's still not found, run `uv tool update-shell` (or `pipx ensurepath`) and open another one.

## "Chrome is already open with linkedin-spider's profile"

Another run, or a Chrome window it left open, still uses the saved browser profile. Close that window or let the other run finish, then try again.

## Chrome won't start ("session not created", "only supports Chrome version …")

The `chromedriver` on your PATH belongs to a different Chrome version. Point `browser.binary` in `config.yaml` at a matching browser (e.g. `/usr/bin/chromium`), or update or remove that chromedriver so Selenium fetches the right one. `linkedin-spider doctor` shows which versions it found.

## Claude: "Run `linkedin-spider login`"

Run `linkedin-spider login` (or `/login` in the chat). It signs you in with your browser when the `ant` CLI is installed, and otherwise checks the API key you paste and saves it in your user's config folder, readable only by you, so it works from any folder. An `ANTHROPIC_API_KEY` in your environment or `.env` wins over both. `linkedin-spider doctor` tells you which one it found.

## LinkedIn login fails or a run stops at a login wall

Use a visible browser (`browser.headless: false`), so you can complete 2FA or a security check in the window. A scraping run that stops is saved: resume it with `scrape --resume <session>`.

## Easy Apply buttons aren't found

Set LinkedIn's language to English or Spanish. If LinkedIn changed its layout, [open an issue](https://github.com/alexcolls/linkedin-spider/issues) with the job URL and the log from `logs/`.
