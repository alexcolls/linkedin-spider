---
title: Your files
description: What linkedin-spider saves, and where.
---

Everything is saved under `data/` in your working folder, readable only by you.

| File | |
|---|---|
| `jobs_<timestamp>.csv` | Jobs found, with fit scores |
| `me.json` | Your profile: the source of every CV and answer. Edit freely. |
| `photo.jpg` | Your profile photo for CVs and letters. Replace it with any JPEG or PNG. |
| `cvs/`, `cover-letters/` | PDFs (and `.docx`, `.txt`, `.json`, `.style.json`) per job |
| `tasks/` | A log per chat task |
| `answers.yaml` | Answers you've given to application questions. Edit freely. |
| `applications.csv` | Every application outcome |
| `profile_urls.txt`, `profiles_<timestamp>.*` | Profile search and scrape results |
| `.progress_<session>.json` | Scraping sessions you can resume |

Logs go to `logs/linkedin-spider.log`.
