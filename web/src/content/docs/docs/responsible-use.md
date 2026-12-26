---
title: Responsible use
description: LinkedIn's terms, the limits built in, personal data, and what reaches real people. Read this before you start.
---

linkedin-spider acts on LinkedIn as you, and what it sends reaches real people. These are the rules it's built around, and the ones it relies on you to keep.

## LinkedIn's terms

LinkedIn's terms prohibit automated access, and using this tool can get your account restricted. **You're responsible for how you use it.**

## The limits built in

linkedin-spider runs in a real, visible browser, at a human pace, and caps what each run can do:

| What | Limit |
|---|---|
| Wait between pages | 10–25 seconds, at random (`scraper.min_delay` / `max_delay`) |
| Applications | 10 per run |
| Replies to messages | 10 per run |
| Outreach messages, InMail and requests | 10 per run by default, at most 100 |
| Connection requests | 100 in 7 days, across all your lists, or fewer if LinkedIn says so |
| Profiles read | 50 per `scrape` run by default |

Keep the delays. Lowering them is the fastest way to have your account restricted. Don't run several copies at once, including a terminal and an AI app, because they share one LinkedIn session.

## Personal data

Profiles are personal data, even when they're public. Laws such as GDPR and CCPA may apply to collecting, storing and using them. If they apply to you:

- **Collect only what you need.** Build a list for a purpose you can name ("15 minutes of feedback from clinic owners"), not to collect profiles.
- **Keep it safe.** Your data folder is readable only by your user. Don't copy lists to shared drives or send them to others.
- **Delete what you no longer need.** Delete a list with its file, `data/people/<list>.json`. To honour someone's request to delete their data, remove their entry from every list file. That also removes the record that they were contacted, so don't add them again.

Your own data (your profile, notes, applications and messages) stays on your machine, except what's sent to Claude to write and check documents. See [Where does my data go?](/docs/faq/#where-does-my-data-go)

## Reaching real people

Applications, messages and connection requests go out from your account, in your name.

- **Read before you confirm.** Read each CV, answer and message, and only send what you'd send by hand. Press `v` before Submit to open the exact documents.
- **Write only to people your request is relevant to.** Outreach is for a specific need, not bulk messaging or advertising.
- **Respect a no.** Answer "no, never contact them" for anyone who shouldn't hear from you, and don't write again to someone who didn't answer.
- **Apply only to jobs you'd take.** Every application takes a recruiter's time. Use `--min-fit` to keep to the jobs that fit.

## AI-written documents

CVs, cover letters, answers and replies are drafted by Claude from your profile and notes, and checked against your profile. You're still responsible for what you send. Keep `data/me.json` and `data/notes.md` accurate. Correct anything wrong before you approve it, and don't approve claims you can't back up in an interview.

## AI apps

From an [AI app](/docs/mcp/), an agent does the work for you, with the same limits, and nothing goes out without your yes. In apps with MCP dialogs, you accept each send there. In other apps, the agent shows you the text and passes on your answer, so keep the app asking you before it runs `confirm_send` and the tools that send: don't let them run without asking. Read what it shows you as you would in the terminal. The agent is told never to guess a form answer, and every answer is in what you confirm before Submit.

## Automatic mode

Automatic mode (`--auto` on `apply`, `inbox`, `outreach`, `investors` or `clients`, or `apply.auto`, `messages.auto` or `outreach.auto` in `config.yaml`) skips the previews and confirmations above. It keeps every limit in the table. Only turn it on once you've read enough of what linkedin-spider produces to trust it. Check `data/applications.csv`, `data/conversations.json` and your lists (`linkedin-spider people <list>`) afterwards.

---

LinkedIn Spider is not affiliated with, endorsed or sponsored by LinkedIn Corporation. LinkedIn is a trademark of LinkedIn Corporation.
