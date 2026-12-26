---
title: The chat
description: Say what you want in your own words; Claude proposes a task, and runs it in the background once you confirm.
---

With no command, `linkedin-spider` opens a chat. Say what you want, in any language:

```
› Read my LinkedIn profile
› Find remote Python backend jobs in Spain posted this week
› Build CVs and cover letters for the best 5 jobs, then apply
› Write CVs for the Acme Pay and Globex jobs, then apply to them
› Check my applications and answer my LinkedIn messages
› Find product managers at fintechs in London and ask them for 15 minutes of feedback
```

## How a task runs

Claude looks at what's saved (your profile, jobs, CVs, applications, lists), asks a short question if something that changes the task is unclear, and proposes a task: the steps, built from the [commands](/docs/commands/). **Nothing runs until you confirm it.**

```
› Find remote Python backend jobs in Spain from this week and write one-page CVs for them

╭─────────── Task: Find remote Python jobs in Spain and build CVs ───────────╮
│ 1. find_jobs  request: "remote Python backend jobs in Spain, posted this   │
│    week"                                                                   │
│ 2. build_cvs  pages: 1                                                     │
╰──────────── runs in the background · asks you here when it needs you ──────╯
? Run this task? [y]es / [n]o / or say what to change (n): add cover letters too
```

Type `y` to run it, `n` to drop it, or say what to change and Claude proposes it again. Steps that send something on your behalf (apply, outreach, messages) are marked with a warning. To find investors or clients, just ask: Claude asks what you're raising or selling, to whom and what to ask them, then sets up the search, scrape and outreach steps. Claude never turns on automatic mode or company-site applications unless you ask for them.

Your yes starts it: an apply step doesn't ask again before it starts, though every Submit still waits for you. The task then runs in the background while you keep chatting, and the bottom bar shows its step and its last line. When a step needs you, such as a question, a CV to approve or a Submit to confirm, it asks right there in the chat, under a `task ›` prompt. When it finishes, you see what it did (`✓ Task #1 done: …`), and Claude knows the results the next time you write.

Each task's log goes to `data/tasks/`. The conversation is saved in `data/chats/`, and the next chat carries on from it.

## What the chat can do

| Step | Same as |
|---|---|
| `me` | [`linkedin-spider me`](/docs/commands/#me) |
| `find_jobs` | [`linkedin-spider jobs`](/docs/commands/#jobs) |
| `build_cvs` | [`linkedin-spider cv`](/docs/commands/#cv) |
| `apply` | [`linkedin-spider apply`](/docs/commands/#apply) |
| `check_applications` | [`linkedin-spider applications --check`](/docs/commands/#applications) |
| `questions` | [`linkedin-spider questions`](/docs/commands/#questions) |
| `messages` | [`linkedin-spider inbox`](/docs/commands/#inbox) |
| `search_profiles`, `scrape_profiles`, `outreach` | [`search`](/docs/commands/#search), [`scrape`](/docs/commands/#scrape), [`outreach`](/docs/commands/#outreach) |

`build_cvs` and `apply` take every job in the newest jobs file, or only the ones you name: say "the first three", name the companies, or paste LinkedIn job links. The jobs you name are saved as `data/picked_<timestamp>.csv`. `me` keeps a saved profile, unless you ask to read it again, for example after you change it on LinkedIn.

One task runs at a time. For options the chat doesn't take, such as `apply --cv` or `outreach --max 50`, use the command in a terminal.

## Chat commands

| Command | |
|---|---|
| `/status` | What's saved: profile, jobs, CVs, applications, lists |
| `/task` | The running or last task, with its log |
| `/stop` | Stop the running task, even while it waits for you to log in to LinkedIn or solve a Google CAPTCHA |
| `/login` | Sign in to Claude, as [`linkedin-spider login`](/docs/commands/#login) |
| `/menu` | The classic menu (not while a task is using the browser) |
| `/clear` | Start a new conversation. The next chat continues the newest one. |
| `/help` | What you can ask, and these commands |
| `/exit`, `/quit` | Leave. A running task is stopped, after you confirm. |

Ctrl+D leaves too. The chat needs [Claude access](/docs/commands/#login).

To ask from Claude Code, Cursor or another AI app instead, see [AI apps (MCP)](/docs/mcp/).
