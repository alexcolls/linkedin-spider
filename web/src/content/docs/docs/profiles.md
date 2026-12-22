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
- **Everyone else** gets InMail of up to 400 characters when LinkedIn lets you send it: with Premium credits, or a free message to an open profile.
- **Otherwise** they get a connection request with a note of up to 200. Once they accept, a later run sends them their message.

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

### Automatic mode

With `--auto` (or `outreach.auto: true`), each draft is sent without being shown to you. If Claude's draft says it would skip a person, for example because they don't fit after all, that person is never contacted. The limits stay the same: 10 per run unless you pass `--max`, 100 connection requests a week, and nobody contacted twice. Each run's log lists who was contacted and who was skipped.

```bash
linkedin-spider outreach doctors --auto
```

:::caution
Messages go out in your name, to real people. Approve a few runs by hand first, and only turn on automatic mode once the drafts are ones you'd send yourself.
:::

## Investors and clients

`investors` and `clients` do all three steps in one command. Claude first asks what it can't tell from your profile and notes:

```bash
linkedin-spider investors "pre-seed for a B2B scheduling app for clinics"
```

```
? How much are you raising, and in which round?
  1. Pre-seed, under €500k
  2. Pre-seed, €500k–1M
  3. Seed, €1–3M
➤ Pick a number, or type your own answer: 1
? Which kind of investors?
  1. Angels
  2. VC partners
  3. Both
➤ Pick a number, or type your own answer: 3

╭─────────────────────────────── investors: investors ───────────────────────────────╮
│ Angels and VC partners in Spain for a €400k pre-seed in a clinic scheduling app    │
│                                                                                    │
│ Who: Angel investors and partners at pre-seed and seed VC funds in Spain that      │
│ invest in B2B SaaS or health tech.                                                 │
│ What you ask them: 20 minutes to look at the deck.                                 │
╰────────────────────────────────────────────────────────────────────────────────────╯
? Look for them like this? [Y/n]
```

For investors, it asks about what you're building, its stage and traction, the round, the sector and the kind of investor. For clients, it asks what you sell, to whom, who decides and pays, the industry, company size and country. Figures, traction and names come only from your profile, notes and answers.

It then searches when it needs more people, reads their profiles, and drafts each message for you to send, change or decline, as in [Outreach](#3-outreach). Run it again to carry on. People who accepted get their message first, and then the next ones are contacted:

```bash
linkedin-spider investors                       # carry on with the same list
linkedin-spider clients "clinic owners in Barcelona for our booking software" --list clinics-bcn
```

To keep separate campaigns, give each one its own list with `--list`. All the [options](/docs/commands/#investors-and-clients) are in the command reference.

### Every day

Once you trust the drafts, a daily run keeps a campaign going. Point it at your work folder, so it reads your `config.yaml` and `.env`, and set `browser.headless: true` there. cron only searches a short PATH, so give the full path that `which linkedin-spider` prints:

```bash
# crontab -e: every day at 10:00
0 10 * * * cd ~/job-hunt && ~/.local/bin/linkedin-spider investors --auto
```

Each `investors` or `clients` run ends by printing this line for the folder you ran it in, ready to paste.

A run without a window can't solve a CAPTCHA or a LinkedIn security check, so it stops when one appears. Run it by hand once to get past it.

## LinkedIn's limits

Free accounts get a few notes on connection requests a month, and about 100 requests a week.

- Once the notes are used up, requests go without one: you see who each one is for and say yes or no.
- When they accept a request, with a note or without one, the next outreach run writes them a message first, for you to approve like any other. It looks among your 80 or so newest connections, so run it every week or two.
- **InMail** needs Premium credits, or a profile that accepts free messages. When LinkedIn refuses InMail, that month's runs send connection requests instead, and InMail is tried again the next month.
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
