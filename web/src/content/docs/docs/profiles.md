---
title: People and outreach
description: Build an organised list of the people you need, then write each one a short message of their own.
---

Build a list of the people you need, then write to them:

```bash
linkedin-spider search doctors "Doctors in Barcelona who run their own private clinic"
linkedin-spider scrape doctors
linkedin-spider outreach doctors "I'm building appointment software for small clinics and want 15 minutes of feedback"
linkedin-spider people doctors     # who's in the list, how well each fits, who was contacted
```

- **search:** Claude turns your description into several Google searches, with synonyms and the local languages ("médico", "metge" as well as "doctor"), and shows them for you to confirm. It then screens what Google shows about each result, so only likely matches are opened on LinkedIn. A later `search doctors` tries new searches. `--urls file.txt` adds profiles you found yourself instead.
- **scrape:** opens the likely matches on LinkedIn, best first, up to 50 per run (`--max`). For each one, Claude keeps their role, employer, location, a short About, experience, education, specific facts worth mentioning, their connection degree and how well they fit the list. Run it again to carry on: a run that stops (Ctrl+C, a login wall, five failures in a row) loses nothing.
- **outreach:** for each person who fits well (`--min-fit`, default 6), Claude drafts a message from your profile (`me.json`), your notes and what you said you need. It opens with something specific from their profile, says who you are in a clause, and makes one easy ask, in their language when you speak it well. Your connections get a message of up to 400 characters, and everyone else a connection request with a note of up to 200. Say yes to send it, no to never contact them, or type what to change: changes are kept with the list and followed by its later drafts. A run sends at most 10 (`--max` up to 100), and nobody is contacted twice, from any list.
- **LinkedIn's limits:** free accounts get a few notes on connection requests a month, and about 100 requests a week. Once the notes are used up, requests go without one: you see who each one is for and say yes or no. When they accept, the next outreach run writes them a message first, for you to approve like any other (it looks among your 80 or so newest connections, so run it every week or two). Requests stop at 100 in 7 days, counted across your lists, or sooner if LinkedIn says you've hit its limit. Your connections still get messages.
- **CAPTCHAs:** when Google shows one, solve it in the browser window and the search continues by itself.

Each list is one file, `data/people/<list>.json`, saved after every change: who it's for and what you need, the searches run, and for each person what was found, read and sent.

:::caution
Profiles are personal data. Laws such as GDPR and CCPA may apply to collecting, storing and using them, even when the profile is public. Outreach is for people your request is relevant to, not bulk messaging. Read [Responsible use](/docs/responsible-use/).
:::
