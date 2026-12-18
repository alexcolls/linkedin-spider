---
title: Apply
description: Fill and submit applications with each job's CV and your answers, with your confirmation before every Submit.
---

```bash
linkedin-spider apply --external
```

For each job, the CV is attached and every question answered. A cover letter is attached too when the form has a place for one: an existing one, or one written there and then (turn that off with `--no-cover-letters`).

## How questions are answered

1. from `data/answers.yaml`, answers you've given before;
2. otherwise by Claude, from your profile only, e.g. years of experience with a skill. Salary, notice period, visas and other personal questions are never guessed;
3. otherwise you're asked, and your answer is saved for next time. Leave it empty and the job waits: the run ends by asking what its waiting jobs need in a few general questions, or run `linkedin-spider questions` any time. Your answers go in your notes, and the next run tries those jobs again.

## Before every Submit

You see the answers and documents; press **v** to open the CV and cover letter that will be sent. **Nothing is sent until you say yes.** A run stops after 10 submitted applications.

## Faster runs

Jobs are taken in batches. The batch's CVs are written three at a time while the browser reads the postings, so you approve them first and then confirm each Submit. LinkedIn's pages load at the same pace as before (`scraper.min_delay`/`max_delay`). Jobs whose posting has no Easy Apply get no CV unless you pass `--external`. Postings are kept in `data/jobs/`, so none is read twice.

## Company sites

With `--external`, jobs without Easy Apply follow their Apply link. **Greenhouse** and **Lever** forms are filled the same way, still waiting for your yes. If a CAPTCHA appears, solve it in the browser window. Other sites (Workday, Taleo, company portals) are logged with their link for you to apply by hand.

Every outcome is recorded in `data/applications.csv`, and jobs you've applied to are skipped next time and left out of new searches. Each application's answers and documents are kept with its posting in `data/jobs/<job id>.json`.

## Automatic mode

With `--auto` (or `apply.auto: true`), applications are sent with no previews, questions or confirmations, still at most 10 per run. Jobs with questions that your profile and saved answers can't answer are skipped.

:::caution
Only use automatic mode once you trust the CVs and answers it produces. Applications reach real people.
:::

## Follow up

```bash
linkedin-spider applications --check
linkedin-spider inbox
```

`applications` lists every application with the date, the documents sent and where it stands. With `--check` it first reads your applied jobs on LinkedIn: viewed, resume downloaded, rejected, or closed. Changes are added to `data/applications.csv`, and jobs you applied to outside linkedin-spider are remembered too. Applications on Greenhouse or Lever sites aren't on LinkedIn's list: their news comes by email.

`inbox` scrolls through your LinkedIn inbox, up to 200 conversations, and picks the ones that wait on your reply. For each one Claude drafts a reply from your profile, notes and applications, and shows who wrote and what they want. Say yes to send it, no to skip it, or type what to change. A run sends at most 10 replies.

When Claude can't answer something on its own, such as a date, a salary or an offer, it asks you first and writes the reply with your answer. Choices that hold for other conversations, such as your salary range or "decline unpaid tests", are saved in `data/messages-memory.md`. They're used in every later reply, so you're not asked again. Edit the file to change or drop any. Each conversation is kept in `data/conversations.json`: what was said, your answers, what was sent and what's still pending. `inbox --list` shows them without opening a browser.

With `--auto` (or `messages.auto: true`), replies that commit you to nothing are sent without being shown first. Claude still asks you about dates, interviews, money, offers, documents or anything else it can't settle, and shows you the reply it writes with your answers before sending it. A reply that contains your email or phone number is left for you and listed at the end.

:::caution
Messages reach real people, in your name. Read a few drafts before you turn on automatic replies.
:::

## Cost

With the default model, a CV or a cover letter costs a few cents. The reviewer and designer add a few calls per document; `--no-review` and `--no-design` spend less. Planning and ranking a search, or answering a form, cost less.
