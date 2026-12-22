---
title: CVs and cover letters
description: A tailored, reviewed and designed CV for every job, written only from your own LinkedIn profile and notes.
---

```bash
linkedin-spider me                                 # once
linkedin-spider notes                              # optional, recommended
linkedin-spider cv --pages 1 --cover-letters
```

## Your profile

`me` finds your profile from the logged-in session (or pass its URL) and reads it into `data/me.json`: About, experience, education, skills, languages, certifications, projects, volunteering, honors and courses. It also saves your profile photo to `data/photo.jpg` and asks for the contact details to print on your CVs.

```json title="data/me.json (excerpt)"
{
  "name": "Alex Example",
  "headline": "Senior Backend Engineer · Python, Go, AWS",
  "location": "Barcelona, Spain",
  "about": "Backend engineer who likes boring, reliable systems…",
  "experience": [
    {
      "title": "Senior Backend Engineer",
      "company": "Acme Pay",
      "start": "Mar 2022",
      "end": "Present",
      "location": "Barcelona",
      "description": "Payments platform serving 4M users…"
    }
  ],
  "skills": ["Python", "FastAPI", "PostgreSQL", "AWS", "Kubernetes"],
  "languages": [{ "name": "English", "proficiency": "Full professional" }]
}
```

:::caution[Review and edit `me.json`]
It's the only source of facts for every CV, cover letter and form answer. Fix anything that's wrong there, or on LinkedIn and then run `me --refresh`. `me --photo-only` saves just the photo. To use another photo, replace `data/photo.jpg` with any JPEG or PNG.
:::

## Your notes

`linkedin-spider notes` opens `data/notes.md` for what LinkedIn doesn't show. CVs, cover letters, form answers and message replies use these notes as facts, as written. Roles, schools and their dates still come only from your profile.

```markdown title="data/notes.md"
## Achievements
- At Acme Pay, cut p99 checkout latency from 900 ms to 180 ms by moving fraud checks to an async queue.
- Led the migration of 40 services from EC2 to Kubernetes, with no downtime, in 5 months.
- Mentored 4 engineers; two were promoted to senior.

## Practical
- Notice period: 1 month.
- Salary expectations: €75,000–85,000 gross a year, for full-time roles in Spain.
- EU citizen, no visa sponsorship needed. Open to relocating within the EU.
- Available for interviews on weekdays after 15:00 CET.

## Answers to application questions
- 6 years of professional Python, 3 of Go, 4 of AWS.
```

[`questions`](/docs/apply/#how-questions-are-answered) adds what you answer to the last section, so the same question isn't asked again.

## The CVs

`cv` takes the newest jobs file (or `--jobs <file>`, which can also be a text file of job URLs). For each job it writes:

- a summary rewritten from your About, aimed at the job;
- your most relevant roles and bullets first, rephrased toward what the job asks for;
- your skills, ordered by the job's keywords so applicant tracking systems find them;
- a word-by-word check for the key terms an applicant tracking system searches for in the posting. Missing terms that your profile or notes support go back to the writer once;
- everything in the posting's language if you speak it well, otherwise in English (or your strongest language), on 1 or 2 A4 pages.

When you already have a CV for a similar job title, the writer starts from it and reuses its design when that fits. That makes it faster, and cheaper.

## Three agents

Three agents work on each CV:

- The **writer** drafts it from your profile and notes.
- The **reviewer** checks it against the job. Is it aimed at what the posting asks? Does the strongest evidence come first? Is there anything inappropriate to send, or any fact missing from your profile? It sends concrete changes back to the writer.
- The **designer** looks at the rendered PDF and picks a layout, an accent colour and styling for the employer, without changing the text. The main column stays first in the file, so applicant tracking systems read it in the same order.

Cover letters get the same review, and the design of their CV.

**Nothing made up:** every CV is checked against your profile. Employers, titles, schools, degrees, dates and languages that aren't in it are sent back to be fixed.

## Your approval

Each new CV and letter then **opens for you** in your PDF viewer:

```
Your CV is open: ~/.local/share/linkedin-spider/data/cvs/4123456789-acme-pay-senior-backend-engineer.pdf
? Use this CV? [Y]es / [n]o / or type what to change: drop the photo and put the AWS certification near the top
```

Say yes or no, or type what to change and it's revised, up to 3 times. What you ask for is kept in `data/preferences.md`, and every later CV and letter follows it:

```markdown title="data/preferences.md"
- No photo on CVs.
- Put certifications near the top.
- Keep the summary to 3 lines.
```

Edit that file to drop anything that was about one job only.

Three CVs are written at once while the browser reads the postings one by one, at its usual pace. New documents still come to you one at a time.

## What you get

For each job, named `<job id>-<company>-<title>`:

| File | |
|---|---|
| `cvs/<name>.pdf` | The CV |
| `cvs/<name>.docx` | A Word version, with `--docx` |
| `cvs/<name>.json`, `.style.json` | The CV's content and design, which later CVs start from |
| `cover-letters/<name>.pdf`, `.txt` | The cover letter, as PDF and plain text, with `--cover-letters` |

## Themes

To print CVs with a [linkedin-cv](https://github.com/alexcolls/linkedin-cv) theme instead of the designer agent, install linkedin-cv (version 1.2.0 or later) and pick a theme:

```bash
uv tool install git+https://github.com/alexcolls/linkedin-cv
linkedin-cv --list-themes
linkedin-spider cv --theme modern
```

Set `cv.theme` in [`config.yaml`](/docs/configuration/) to always use one. Headings and labels follow the CV's language.

## Options

| Option | Default | |
|---|---|---|
| `--jobs`, `-j` | newest jobs file | A jobs CSV, or a text file of job URLs |
| `--pages 1` | `2` | Fit on one page |
| `--cover-letters` | off | Also write a one-page cover letter, as PDF and plain text |
| `--docx` | off | Also save a Word version of each CV |
| `--rebuild` | off | Write new ones for jobs that already have them |
| `--no-review`, `--no-design`, `--no-photo` | on | Skip the reviewer, the designer or the photo |
| `--theme modern` | | Print with a linkedin-cv theme in place of the designer |
| `--auto` | off | Don't open each document for your approval |

## Examples

```bash
# One-page CVs and letters for the newest jobs
linkedin-spider cv --pages 1 --cover-letters

# Word versions too, for recruiters who ask for .docx
linkedin-spider cv --docx

# You updated your profile: write them all again
linkedin-spider me --refresh && linkedin-spider cv --rebuild

# Cheaper and faster: no reviewer, a fixed theme
linkedin-spider cv --no-review --theme classic
```

Next: [apply](/docs/apply/).
