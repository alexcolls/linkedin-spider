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
3. otherwise you're asked, and your answer is saved for next time.

## Before every Submit

You see the answers and documents; press **v** to open the CV and cover letter that will be sent. **Nothing is sent until you say yes.** A run stops after 10 submitted applications.

## Company sites

With `--external`, jobs without Easy Apply follow their Apply link. **Greenhouse** and **Lever** forms are filled the same way, still waiting for your yes. If a CAPTCHA appears, solve it in the browser window. Other sites (Workday, Taleo, company portals) are logged with their link for you to apply by hand.

Every outcome is recorded in `data/applications.csv`, and jobs you've applied to are skipped next time.

## Automatic mode

With `--auto` (or `apply.auto: true`), applications are sent with no previews, questions or confirmations, still at most 10 per run. Jobs with questions that your profile and saved answers can't answer are skipped.

:::caution
Only use automatic mode once you trust the CVs and answers it produces. Applications reach real people.
:::

## Cost

With the default model, a CV or a cover letter costs a few cents. The reviewer and designer add a few calls per document; `--no-review` and `--no-design` spend less. Planning and ranking a search, or answering a form, cost less.
