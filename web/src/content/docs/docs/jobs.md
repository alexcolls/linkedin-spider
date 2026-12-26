---
title: Find jobs
description: Describe the job you want in plain words; Claude searches LinkedIn, ranks the results by fit and saves them.
---

The job hunter has three steps: **find jobs**, [write CVs](/docs/cv/) and [apply](/docs/apply/). Each one is a command, a menu item, and something you can ask for in [the chat](/docs/chat/) or [your AI app](/docs/mcp/).

```bash
linkedin-spider jobs "remote senior Python backend roles in Spain, posted this week, Easy Apply only"
```

:::tip
Set LinkedIn's language to **English** (Spanish works too). When LinkedIn's pages lack the hooks Easy Apply is driven by, its buttons are found by their text.
:::

## What to ask for

Write the request the way you'd tell a recruiter. Claude reads it into LinkedIn's own search filters:

| You say | It searches with |
|---|---|
| the role, the stack, the field | keywords, often several searches with synonyms |
| a city, a country, "the EU" | a location per search |
| "remote", "hybrid", "on-site" | workplace type |
| "junior", "senior", "lead", "director" | experience level: internship, entry, associate, mid-senior, director, executive |
| "contract", "part-time", "internship" | job type: full-time, part-time, contract, temporary, internship |
| "this week", "last 24 hours", "this month" | how recently it was posted |
| "Easy Apply only" | only jobs you can apply to on LinkedIn |
| "about 30 jobs" | how many to collect (or pass `--max`) |

Some requests that work well:

```bash
linkedin-spider jobs "senior platform engineer, Kubernetes and Terraform, remote in Europe, posted this week"
linkedin-spider jobs "junior data analyst in Berlin or remote in Germany, full-time, Easy Apply only"
linkedin-spider jobs "product designer at a fintech in London, hybrid is fine"
linkedin-spider jobs "enfermera en Barcelona, jornada completa"   # any language
linkedin-spider jobs "freelance React contracts in the EU" --max 40 --min-fit 6
```

## Questions first

If something that changes the search is unclear, Claude asks before it searches, in up to three rounds:

```
? Which seniority are you after?
  1. Mid-senior
  2. Senior and above
  3. Any
➤ Pick a number, or type your own answer: 2
```

## The search plan

You then see the plan and confirm it:

```
╭─────────────────────────── Search plan ───────────────────────────╮
│ Senior Python backend roles, remote from Spain, posted this week  │
│                                                                   │
│ 🔍 Senior Python Backend Engineer  📍 Spain                       │
│ 🔍 Senior Software Engineer Python Django  📍 Spain               │
│ 🔍 Backend Developer Python FastAPI  📍 Spain                     │
│ Workplace: remote                                                 │
│ Experience: mid_senior                                            │
│ Posted: last 7 days                                               │
│ Easy Apply only: yes                                              │
│ Max results: 30                                                   │
╰───────────────────────────────────────────────────────────────────╯
? Search with this plan? [Y/n]
```

The search runs on LinkedIn's public job pages, so it needs no login. Jobs you've already applied to are left out.

## Ranking

Claude scores each job from 0 to 10 by how well it fits your request and, once you've run [`me`](/docs/cv/#your-profile), your profile. Each score comes with a one-line reason. Jobs below `--min-fit` (default 4) are dropped, and the rest are shown best first:

```
                              Jobs (12 total)
┏━━━━━━┳━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┳━━━━━━━━━━━━━━━┳━━━━━━━━━━━━┓
┃ #    ┃ Fit ┃ Title                      ┃ Company    ┃ Location      ┃ Posted     ┃
┡━━━━━━╇━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━╇━━━━━━━━━━━━╇━━━━━━━━━━━━━━━╇━━━━━━━━━━━━┩
│ 1    │   9 │ Senior Backend Engineer    │ Acme Pay   │ Spain         │ 2026-12-20 │
│ 2    │   8 │ Senior Python Developer    │ Northwind  │ Madrid (Remo… │ 2026-12-19 │
│ …    │     │                            │            │               │            │
└──────┴─────┴────────────────────────────┴────────────┴───────────────┴────────────┘
✓ Saved 12 jobs to ~/.local/share/linkedin-spider/data/jobs_20261222_091500.csv
```

## The jobs file

Each run writes a new `jobs_<timestamp>.csv` to [your data folder](/docs/files/). [`cv`](/docs/cv/) and [`apply`](/docs/apply/) use the newest one unless you pass `--jobs`.

| Column | |
|---|---|
| `job_id` | LinkedIn's job id |
| `url` | `https://www.linkedin.com/jobs/view/<job_id>/` |
| `title`, `company`, `location`, `posted` | From the listing |
| `easy_apply` | `yes` or `no`, once known |
| `fit`, `fit_reason` | Claude's score (0–10) and why |
| `search` | The search that found it |

You can edit it before the next step: delete the rows you don't want, or keep only the best few. You can also pass a plain text file of job URLs that you picked yourself, one per line:

```text title="picked.txt"
https://www.linkedin.com/jobs/view/4123456789/
https://www.linkedin.com/jobs/view/4123987654/
```

```bash
linkedin-spider cv --jobs picked.txt
```

## Options

| Option | Default | |
|---|---|---|
| `--max`, `-n` | Claude's plan | Collect at most this many jobs |
| `--min-fit` | `4` | Keep only jobs ranked this or better (0–10) |
| `--no-rank` | | Keep everything, unranked |
| `--output`, `-o` | `jobs` | File name before the timestamp |

If nothing fits, you're told: try `--min-fit 0` or a broader request.

Next: [write a CV for each job](/docs/cv/).
