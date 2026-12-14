---
title: Your files
description: What linkedin-spider saves, and where.
---

Everything is saved in `~/.local/share/linkedin-spider/data/` (under `$XDG_DATA_HOME` when it's set), whichever folder you run linkedin-spider from, and only you can read it. The first time, a `data/` folder from an older version is copied there.

| File | |
|---|---|
| `jobs_<timestamp>.csv` | Jobs found, with fit scores |
| `me.json` | Your profile: the source of every CV and answer. Edit freely. |
| `notes.md` | Facts about you beyond your profile (`linkedin-spider notes`) |
| `preferences.md` | Changes you asked for on CVs and letters, followed from then on. Edit freely. |
| `photo.jpg` | Your profile photo for CVs and letters. Replace it with any JPEG or PNG. |
| `cvs/`, `cover-letters/` | PDFs (and `.docx`, `.txt`, `.json`, `.style.json`) per job |
| `jobs/` | Each job's posting, and what its application sent |
| `chats/`, `tasks/` | Chat conversations, and a log per chat task |
| `answers.yaml` | Answers you've given to application questions. Edit freely. |
| `applications.csv` | Every application outcome and status change |
| `messages.csv` | Every LinkedIn conversation answered, skipped or left for you |
| `conversations.json` | Each LinkedIn conversation: what was said, your answers, what was sent and what's pending |
| `messages-memory.md` | Choices you told it to remember for replies. Edit freely. |
| `profile_urls.txt`, `profiles_<timestamp>.*` | Profile search and scrape results |
| `.progress_<session>.json` | Scraping sessions you can resume |

Logs go to `logs/linkedin-spider.log`.
