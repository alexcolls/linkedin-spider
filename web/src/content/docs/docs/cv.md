---
title: CVs and cover letters
description: A tailored, reviewed and designed CV for every job, written only from your own LinkedIn profile.
---

```bash
linkedin-spider me                                 # once
linkedin-spider cv --pages 1 --cover-letters
```

## Your profile

`me` finds your profile from the logged-in session (or pass its URL) and reads it (About, experience, education, skills, languages, certifications, projects, volunteering, honors and courses) into `data/me.json`. It also saves your profile photo to `data/photo.jpg` and asks for the contact details to print.

:::caution[Review and edit `me.json`]
It's the only source of facts for every CV, cover letter and form answer. Run `me --refresh` after you update LinkedIn, or `me --photo-only` to save just the photo.
:::

## Your notes

`linkedin-spider notes` opens `data/notes.md` for what LinkedIn doesn't show: achievements with numbers, projects, an old CV pasted in, your notice period, salary expectations or work permit. CVs, cover letters, form answers and message replies use them as facts. Roles, schools and their dates still come only from your profile.

## The CVs

`cv` takes the newest jobs file (or `--jobs <file>`, which can also be a text file of job URLs) and writes, for each job:

- a summary rewritten from your About, aimed at the job;
- your most relevant roles and bullets first, rephrased toward what the job asks for;
- skills ordered by the job's keywords, so applicant tracking systems find them;
- the posting's key terms an applicant tracking system searches for, checked word by word: missing ones your profile or notes support go back to the writer once;
- all of it in the posting's language when you speak it well, otherwise in English (or your strongest language), on 1 or 2 A4 pages.

When you already have a CV for a similar job (by title), the writer starts from it, and its design is reused when it fits. That's faster, and cheaper.

## Three agents

Three agents work on each one:

- The **writer** drafts it from your profile.
- The **reviewer** checks it against the job: aimed at what the posting asks, strongest evidence first, nothing inappropriate to send, no facts missing from your profile. It sends concrete changes back to the writer.
- The **designer** looks at the rendered PDF and picks a layout, accent colour and styling for the employer, without changing the text. The main column stays first in the file, so applicant tracking systems read it the same way.

Cover letters get the same review and the design of their CV.

**Nothing made up:** every CV is checked against your profile. Employers, titles, schools, degrees, dates and languages that aren't in it are sent back to be fixed.

Each new CV and letter then **opens for you**: say yes, no, or type what to change and it's revised (up to 3 times). What you ask for is kept in `data/preferences.md`, and every later CV and letter follows it. Edit that file to drop anything that was about one job only.

Three CVs are written at once while the browser reads the postings one by one, at its usual pace. New documents still come to you one at a time.

## Options

| Option | |
|---|---|
| `--pages 1` | Fit on one page (default: two) |
| `--cover-letters` | Also write a one-page cover letter, as PDF and plain text |
| `--docx` | Also save a Word version of each CV |
| `--rebuild` | Write new ones for jobs that already have them |
| `--no-review`, `--no-design`, `--no-photo` | Skip the reviewer, the designer or the photo |
| `--theme modern` | Print with a [linkedin-cv](https://github.com/alexcolls/linkedin-cv) theme in place of the designer (install it with `uv tool install git+https://github.com/alexcolls/linkedin-cv`; `linkedin-cv --list-themes` lists them). Headings and labels follow the CV's language |
| `--auto` | Don't open each document for your approval |

Next: [apply](/docs/apply/).
