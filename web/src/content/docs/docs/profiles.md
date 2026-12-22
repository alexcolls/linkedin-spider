---
title: People and outreach
description: Build an organised list of the people you need, then write each one a short message of their own.
---

Describe who you need, let linkedin-spider find and read their profiles, then write to each one about what you need. It takes three commands, and each list is kept in a file of its own:

```bash
linkedin-spider search doctors "Doctors in Barcelona who run their own private clinic"
linkedin-spider scrape doctors
linkedin-spider outreach doctors "I'm building appointment software for small clinics and want 15 minutes of feedback"
linkedin-spider people doctors     # who's in the list, how well each fits, who was contacted
```

`doctors` is the list's name: pick any, such as `cto-fintech` or `investors-climate`. Run [`linkedin-spider me`](/docs/cv/#your-profile) first, because messages are written from your profile.

## 1. Search

```bash
linkedin-spider search doctors "Doctors in Barcelona who run their own private clinic"
```

Claude turns your description into several Google searches, with synonyms and the local languages ("médico", "metge" as well as "doctor"), and shows them for you to confirm (`--yes` skips that). It then screens what Google shows about each result, so only likely matches are opened on LinkedIn.

A later `search doctors` tries new searches, adding to the same list. You can also add profiles you found yourself:

```text title="found-by-hand.txt"
https://www.linkedin.com/in/someone/
https://www.linkedin.com/in/someone-else/
```

```bash
linkedin-spider search doctors --urls found-by-hand.txt
```

When Google shows a CAPTCHA, solve it in the browser window and the search continues by itself.

## 2. Scrape

```bash
linkedin-spider scrape doctors
```

This opens the likely matches on LinkedIn, best first, up to 50 per run (`--max`). Results that fit less than 5/10 are left out (`--min-fit`). For each person, Claude keeps:

- their role, employer and location;
- a short About, their experience and education;
- specific facts worth mentioning in a message;
- their connection degree;
- how well they fit the list, from 0 to 10, and why.

Run it again to carry on. A run that stops (Ctrl+C, a login wall, five failures in a row) loses nothing.

## 3. Outreach

```bash
linkedin-spider outreach doctors "I'm building appointment software for small clinics and want 15 minutes of feedback"
```

For each person who fits well (`--min-fit`, default 6), Claude drafts a message from your profile, your notes and what you said you need. It opens with something specific from their profile, says who you are in a clause, and makes one easy ask, in their language when you speak it well.

- **Your connections** get a message of up to 400 characters.
- **Everyone else** gets a connection request with a note of up to 200.

```
╭──────────── Dra. Laura Puig · connection request with this note ────────────╮
│ Dermatologist and founder, Clínica Puig                                     │
│ Fit 9/10: Runs her own dermatology clinic in Gràcia, 2 locations            │
│ Uses: opened a second clinic in 2025                                        │
│                                                                             │
│ Hola Laura, enhorabona per la segona clínica! Sóc enginyer i estic creant   │
│ un programari de cites per a clíniques petites. Tindries 15 minuts per      │
│ donar-me la teva opinió?                                                    │
╰─────────── 171 characters · https://www.linkedin.com/in/laura-puig/ ────────╯
? Send it? [y]es / [n]o, never contact them / or type what to change (n):
```

Say yes to send it, say no to never contact them, or type what to change. Changes are kept with the list, and its later drafts follow them. A run sends at most 10 (`--max` raises that, up to 100). Nobody is contacted twice, from any list.

The goal is kept with the list, so later runs need only `outreach doctors`.

## LinkedIn's limits

Free accounts get a few notes on connection requests a month, and about 100 requests a week.

- Once the notes are used up, requests go without one: you see who each one is for and say yes or no.
- When they accept, the next outreach run writes them a message first, for you to approve like any other. It looks among your 80 or so newest connections, so run it every week or two.
- Requests stop at 100 in 7 days, counted across your lists, or sooner if LinkedIn says you've hit its limit. Your connections still get messages.

## Your lists

```bash
linkedin-spider people           # every list: who it's for, people found, read and contacted
linkedin-spider people doctors   # everyone in one, best fit first
```

Each person's status is one of `found` (from a search, not read yet), `read`, `invited` (a connection request sent), `contacted` (a message sent), `declined` (you said never) or `failed`.

Each list is one file, `data/people/<list>.json`, saved after every change. It holds who the list is for and what you need, the searches run, and what was found, read and sent for each person.

## More examples

```bash
# Hiring: engineering managers at Series A–B startups in Berlin
linkedin-spider search em-berlin "Engineering managers at Series A or B startups in Berlin"
linkedin-spider scrape em-berlin --max 30
linkedin-spider outreach em-berlin "I'm a senior backend engineer moving to Berlin and would love to hear how your team works"

# User research: product managers at fintechs in London, only the strongest fits
linkedin-spider search pm-fintech "Product managers at fintech companies in London" --yes
linkedin-spider scrape pm-fintech --min-fit 7
linkedin-spider outreach pm-fintech "15 minutes of feedback on a budgeting API" --min-fit 8 --max 5
```

:::caution
Profiles are personal data. Laws such as GDPR and CCPA may apply to collecting, storing and using them, even when the profile is public. Outreach is for people your request is relevant to, not bulk messaging. Read [Responsible use](/docs/responsible-use/).
:::
