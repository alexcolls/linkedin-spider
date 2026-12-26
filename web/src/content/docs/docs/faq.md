---
title: FAQ
description: Cost, privacy, safety, languages and what linkedin-spider will and won't do.
---

## Does anything get sent without my approval?

No, unless you ask for it. Every CV and cover letter opens for you first, every application waits for your yes before Submit, and every message, reply and connection request is shown to you before it's sent. Only automatic mode skips those checks: `--auto` on [`apply`](/docs/apply/#automatic-mode), [`inbox`](/docs/apply/#answer-your-messages), [`outreach`](/docs/profiles/#automatic-mode), `investors` or `clients`, or `apply.auto`, `messages.auto` or `outreach.auto` in `config.yaml`. The chat never turns it on unless you ask. From an [AI app](/docs/mcp/), you confirm each send in the app, and the app can't turn it on.

## How much does it cost?

linkedin-spider is free and open source, under the [MIT license](https://github.com/alexcolls/linkedin-spider/blob/main/LICENSE). You pay only for what it uses of Claude, on your own API account. With the default model, a CV or a cover letter costs a few cents. Planning and ranking a search, or answering a form, cost less. `ai.model: claude-sonnet-5-5` costs about half, and `--no-review` and `--no-design` save a few calls per document. See [a cheaper setup](/docs/configuration/#a-cheaper-setup).

## Where does my data go?

Everything is saved on your machine, in [your data folder](/docs/files/), readable only by you. Your LinkedIn credentials stay in your `.env`. To write and check documents, linkedin-spider sends Claude your profile, your notes and the job postings or profiles it works on, through your own API account. Besides LinkedIn itself, people searches go through Google, and each command you run checks GitHub for a newer release. Nothing goes anywhere else. When you use it from an [AI app](/docs/mcp/), what its tools return, such as your profile, jobs and drafts, also goes to that app and the model it uses.

## Will my LinkedIn account be restricted?

It can be. LinkedIn's terms prohibit automated access. linkedin-spider runs in a real browser, waits 10 to 25 seconds between pages, and caps every run: 10 applications, 10 replies and 10 outreach messages by default, and 100 connection requests a week. Automatic mode keeps the same caps. Keep those limits, keep the delays, and read [Responsible use](/docs/responsible-use/). You're responsible for how you use it.

## Can it make things up on my CV?

It's built not to. Every CV is written only from your profile (`me.json`) and your notes, then checked against your profile: employers, titles, schools, degrees, dates and languages that aren't there are sent back to be fixed. You also see every document before it's used. Keep `me.json` accurate, because it's the source of every fact.

## Which languages does it work in?

- **The chat and requests** work in any language.
- **CVs and cover letters** are written in the posting's language if you speak it well, and otherwise in English or your strongest language.
- **Outreach messages** are written in the person's language when you speak it well.
- **LinkedIn itself** should be set to English or Spanish, so Easy Apply's buttons can be found.

## Do I need LinkedIn Premium?

No. Job searches use LinkedIn's public job pages. Everything else works with a free account, within LinkedIn's limits on connection requests and notes. With Premium, outreach to people you aren't connected to goes as InMail while you have credits, instead of a connection request. See [LinkedIn's limits](/docs/profiles/#linkedins-limits).

## Do I need a Claude account?

Yes, for the chat, the job hunter and outreach: an [Anthropic API key](https://platform.claude.com/keys/api-keys), or a sign-in with the `ant` CLI. Run [`linkedin-spider login`](/docs/commands/#login). That holds from an AI app too: the work itself uses your Claude access, whichever model the app runs on.

## Which sites can it apply on?

LinkedIn Easy Apply, and with `--external` also **Greenhouse** and **Lever** company sites. Jobs on other sites (Workday, Taleo, company portals) are logged with their link in `data/applications.csv`, for you to apply by hand.

## Can I run it on a server, or without a window?

You can set `browser.headless: true`, but then you can't solve a CAPTCHA, 2FA or LinkedIn security check, so runs stop when one appears. linkedin-spider is made to run on your own machine, with you there to confirm what it sends.

## Can I use it from Claude Code, Cursor or another AI app?

Yes. `linkedin-spider mcp` is an MCP server that Claude Code, Cursor, VS Code, Codex, Claude Desktop and other apps start themselves. Run it once in a terminal for the line that adds it to yours. You still confirm every send, and the same limits apply. See [AI apps (MCP)](/docs/mcp/).

## Can I use it for more than one person?

Yes, with one work folder each. Give each folder its own `export.data_dir` and `browser.profile_dir`, so each person has their own profile, CVs, applications and LinkedIn login. See [Two separate job hunts](/docs/configuration/#two-separate-job-hunts).

## How do I update or uninstall it?

Updates are automatic: each time it starts, it installs the newest release. On Windows it tells you the line to run. The [MCP server](/docs/mcp/) doesn't update itself: run `linkedin-spider version` in a terminal, then restart your AI app. Uninstall with `uv tool uninstall linkedin-spider-package` (or `pipx uninstall linkedin-spider-package`). Your data folder is kept. [Delete it](/docs/files/#back-up-move-or-start-over) too if you want.

## Is it affiliated with LinkedIn?

No. LinkedIn Spider is not affiliated with, endorsed or sponsored by LinkedIn Corporation. LinkedIn is a trademark of LinkedIn Corporation.

## How can I help?

Report bugs and ideas in [GitHub issues](https://github.com/alexcolls/linkedin-spider/issues), and send pull requests to the [repository](https://github.com/alexcolls/linkedin-spider). Every release is listed in the [changelog](/docs/changelog/).
