---
title: Find jobs
description: Describe the job you want in plain words; Claude searches LinkedIn, ranks the results by fit and saves them.
---

The job hunter is three steps: **find jobs**, [write CVs](/docs/cv/) and [apply](/docs/apply/). Each is a command, a menu item, and something you can ask for in the chat.

:::tip
Set LinkedIn's language to **English** (Spanish works too): when LinkedIn's pages lack the hooks Easy Apply is driven by, its buttons are found by their text.
:::

```bash
linkedin-spider jobs "remote senior Python backend roles in Spain, posted this week, Easy Apply only"
```

Claude turns your request into LinkedIn job searches. If something that changes the search is unclear, it asks first:

```
? Which seniority are you after?
  1. Mid-senior
  2. Senior and above
  3. Any
➤ Pick a number, or type your own answer: 2
```

You confirm the plan, the search runs on LinkedIn's public job pages (no login needed), and Claude ranks what it finds from 0 to 10 by how well each job fits your request and your profile. Jobs below `--min-fit` (default 4) are dropped. The rest are saved best first to `data/jobs_<timestamp>.csv`.

| Option | |
|---|---|
| `--max 20` | Collect at most 20 jobs |
| `--min-fit 6` | Keep only jobs ranked 6/10 or better |
| `--no-rank` | Keep everything, unranked |

Next: [write a CV for each job](/docs/cv/).
