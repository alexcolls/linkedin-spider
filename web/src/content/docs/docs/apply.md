---
title: Apply and follow up
description: Fill and submit applications with each job's CV and your answers, track where each one stands, and answer the messages that come back.
---

```bash
linkedin-spider apply
```

For each job in the newest jobs file (or `--jobs <file>`), the job's CV is attached and every question answered. A cover letter is attached too when the form has a place for one: an existing one, or one written there and then. Turn that off with `--no-cover-letters`. Jobs with no CV yet get one written on the way, as with [`cv`](/docs/cv/).

## How questions are answered

1. **From `data/answers.yaml`**, the answers you've given before:

   ```yaml title="data/answers.yaml"
   Are you legally authorized to work in Spain?: 'Yes'
   How many years of experience do you have with Python?: '6'
   Will you now or in the future require sponsorship?: 'No'
   ```

2. **Otherwise by Claude**, from your profile and notes only, e.g. years of experience with a skill. Salary, notice period, visas and other personal questions are never guessed.
3. **Otherwise you're asked**, and your answer is saved for next time:

   ```
   ? What is your expected annual salary (EUR)?
   ➤ Answer: 80000
   ```

   Leave it empty and the job waits. The run ends by asking what its waiting jobs need, in a few general questions. You can also run `linkedin-spider questions` at any time. Your answers go in [your notes](/docs/cv/#your-notes), and the next run tries those jobs again.

Edit `answers.yaml` freely to correct an answer.

## Before every Submit

You see the answers and documents first:

```
╭──────────── Senior Backend Engineer at Acme Pay ─────────────╮
│ Email address                         alex@example.com       │
│ Mobile phone number                   +34 600 000 000        │
│ Years of experience with Python       6                      │
│ Authorized to work in Spain?          Yes                    │
│ Expected annual salary (EUR)          80000                  │
╰── 4123456789-acme-pay-senior-backend-engineer.pdf + 4123… ───╯
https://www.linkedin.com/jobs/view/4123456789/
? Submit this application? [y]es / [n]o / [v]iew documents (n):
```

Press **v** to open the exact CV and cover letter that will be sent. **Nothing is sent until you say yes.** A run stops after 10 submitted applications.

## One CV for every job

If you'd rather send the same CV everywhere, pass it with `--cv`. No CVs are written, and cover letters are written only when a form requires one:

```bash
linkedin-spider apply --cv ~/Documents/cv-2026.pdf
```

## Faster runs

Jobs are taken in batches. Each batch's CVs are written three at a time while the browser reads the postings, so you approve them first and then confirm each Submit. LinkedIn's pages still load at the usual pace (`scraper.min_delay`/`max_delay`). Jobs whose posting has no Easy Apply get no CV unless you pass `--external`. Postings are kept in `data/jobs/`, so none is read twice.

## Company sites

With `--external`, jobs without Easy Apply follow their Apply link. **Greenhouse** and **Lever** forms are filled the same way, and still wait for your yes. If a CAPTCHA appears, solve it in the browser window. Other sites (Workday, Taleo, company portals) are logged with their link, for you to apply by hand.

```bash
linkedin-spider apply --external
```

Every outcome is recorded in `data/applications.csv`. Jobs you've applied to are skipped next time and left out of new searches. Each application's answers and documents are kept with its posting in `data/jobs/<job id>.json`.

## Automatic mode

With `--auto` (or `apply.auto: true`), applications are sent with no previews, questions or confirmations, still at most 10 per run. Jobs with questions that your profile and saved answers can't answer are skipped, and listed for `linkedin-spider questions`.

```bash
linkedin-spider apply --auto
```

:::caution
Only use automatic mode once you trust the CVs and answers it produces. Applications reach real people.
:::

## Options

| Option | Default | |
|---|---|---|
| `--jobs`, `-j` | newest jobs file | A jobs CSV, or a text file of LinkedIn job URLs |
| `--external` | off | Also apply on Greenhouse and Lever company sites |
| `--cv <file.pdf>` | | Send this CV to every job |
| `--no-cover-letters` | `apply.cover_letters` | Don't write cover letters |
| `--auto` | `apply.auto` | No previews, questions or confirmations |
| `--pages 1` | `2` | Most pages for CVs written on the way |
| `--no-review`, `--no-design`, `--no-photo`, `--theme` | as in `config.yaml` | For CVs and letters written on the way |

## Track your applications

```bash
linkedin-spider applications --check
```

`applications` lists every application with the date, the documents sent and where it stands:

```
                         Applications (3)
┏━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━┓
┃ Applied    ┃ Title                   ┃ Company   ┃ Status     ┃ Sent         ┃
┡━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━┩
│ 2026-12-18 │ Senior Backend Engineer │ Acme Pay  │ downloaded │ CV + letter  │
│ 2026-12-18 │ Senior Python Developer │ Northwind │ viewed     │ CV           │
│ 2026-12-17 │ Backend Engineer        │ Globex    │ rejected   │ CV + letter  │
└────────────┴─────────────────────────┴───────────┴────────────┴──────────────┘
```

With `--check`, it first reads your applied jobs on LinkedIn: `viewed`, `downloaded` (your resume), `rejected` or `closed`. Changes are added to `data/applications.csv`, and jobs you applied to outside linkedin-spider are remembered too. Applications on Greenhouse or Lever sites aren't on LinkedIn's list: news about those comes by email.

## Answer your messages

```bash
linkedin-spider inbox
```

`inbox` scrolls through your LinkedIn inbox, up to 200 conversations, and picks the ones waiting on your reply. For each one, Claude drafts a reply from your profile, notes and applications, and shows who wrote and what they want:

```
╭──────────────────────────── Maria Recruiter ────────────────────────────╮
│ Recruiter at Acme Pay asks for a call this week about the backend role. │
│                                                                         │
│ Hi Maria, thanks for reaching out! I'd be glad to talk about the role.  │
│ Would Thursday at 16:00 CET work for you?                               │
╰──────────── https://www.linkedin.com/messaging/thread/2-abc… ───────────╯
? Send this reply? [y]es / [n]o / or type what to change (n):
```

Say yes to send it or no to skip it, or type what to change. A run sends at most 10 replies.

When Claude can't answer something on its own, such as a date, a salary or an offer, it asks you first and writes the reply with your answer. Some choices hold for other conversations too, such as your salary range or "decline unpaid tests". Those are saved in `data/messages-memory.md` and used in every later reply, so you're not asked again:

```markdown title="data/messages-memory.md"
- Salary range for full-time roles: €75,000–85,000 gross a year.
- Politely decline take-home tests longer than 4 hours.
- Prefer calls on weekdays after 15:00 CET.
```

Edit the file to change or drop any. Each conversation is kept in `data/conversations.json`: what was said, your answers, what was sent and what's still pending. `inbox --list` shows them without opening a browser.

With `--auto` (or `messages.auto: true`), replies that commit you to nothing are sent without being shown first. Claude still asks you about dates, interviews, money, offers, documents or anything else it can't settle. It shows you the reply it writes with your answers before sending it. A reply that contains your email or phone number is left for you and listed at the end.

:::caution
Messages reach real people, in your name. Read a few drafts before you turn on automatic replies.
:::

## Cost

With the default model, a CV or a cover letter costs a few cents. The reviewer and designer add a few calls per document; `--no-review` and `--no-design` spend less, and `ai.model: claude-sonnet-5-5` costs about half. Planning and ranking a search, or answering a form, cost less. See [a cheaper setup](/docs/configuration/#a-cheaper-setup).
