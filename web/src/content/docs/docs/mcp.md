---
title: AI apps (MCP)
description: Use linkedin-spider from Claude Code, Cursor, VS Code, Codex, Claude Desktop or any other app that speaks MCP.
---

linkedin-spider has an [MCP](https://modelcontextprotocol.io) server, so the AI app you already use can find jobs, write CVs, apply and contact people for you. It runs on your computer, in your own Chrome and LinkedIn account, with the same limits as the commands. **You still confirm everything it sends.**

## Add it to your app

First [install linkedin-spider](/docs/install/) and sign in to Claude once with [`linkedin-spider login`](/docs/commands/#login). Then run:

```bash
linkedin-spider mcp
```

It prints the line to paste for each app, with the full path on your computer filled in. For example:

| App | |
|---|---|
| Claude Code | `claude mcp add --scope user linkedin-spider -- linkedin-spider mcp` |
| Codex | `codex mcp add linkedin-spider -- linkedin-spider mcp` |
| VS Code | `code --add-mcp '{"name":"linkedin-spider","command":"linkedin-spider","args":["mcp"]}'` |
| Cursor | `cursor --add-mcp '{"name":"linkedin-spider","command":"linkedin-spider","args":["mcp"]}'` |

Any other app, such as Claude Desktop, takes this in its MCP settings file:

```json
{
  "mcpServers": {
    "linkedin-spider": {
      "command": "linkedin-spider",
      "args": ["mcp"]
    }
  }
}
```

If the app can't find the command, use the full path that `linkedin-spider mcp` prints. Then open a new session, or restart the app: apps load their servers when they start.

Apps that install servers from the [MCP Registry](https://registry.modelcontextprotocol.io) find it as `io.github.alexcolls/linkedin-spider`. They start it with `uvx linkedin-spider-package mcp`, a copy of its own that shares your data and logins.

## Ask for what you want

```
› Read my LinkedIn profile
› Find remote Python backend jobs in Spain posted this week, and show me the best 10
› Apply to the first three
› Which of my applications were viewed?
› Find product managers at fintechs in London and ask them for 15 minutes of feedback
```

If you aren't logged in to LinkedIn yet, a Chrome window opens for you to log in. The session is kept.

Work runs in the background, one task at a time, and can take many minutes. The app checks on it and tells you what happened. When a task needs something only you know, such as your notice period, the app asks you.

## You confirm every send

Before an application, message or connection request goes out:

- **Apps with MCP dialogs**, such as Claude Code, show you the whole text, or every answer and document of an application. Nothing is sent unless you accept it there. Closing the dialog sends nothing, and you can decide later.
- **Other apps** show you the text in the conversation and ask. The app then passes on your answer, so keep the app asking you before it runs `confirm_send`: that way the agent can't answer for you.

In a message you can also say what to change, and you see the new draft first. An application can only be sent or skipped. Saying no to a person means they're never contacted.

With `claude -p` nobody can answer the dialog, so nothing is sent.

:::note[Automatic mode]
An app can't turn on automatic mode. If your own settings have `apply.auto`, `messages.auto` or `outreach.auto` on, those are sent without asking, here too. The app is told to warn you before it starts.
:::

## Settings

The server never reads the `config.yaml` or `.env` of the project your app has open: a project you downloaded could change your settings. It reads them from `~/.local/share/linkedin-spider`.

If you keep yours in another folder, such as the one from the [quick start](/docs/quick-start/), run this there and paste the lines it prints:

```bash
cd ~/job-hunt
linkedin-spider mcp --folder .
```

Your [data](/docs/files/) is the same in the terminal and in every app.

## Tools

| Tool | What it does |
|---|---|
| `get_status` | What's saved, your settings and the running task |
| `get_profile`, `list_jobs`, `get_job`, `list_applications`, `list_people`, `list_conversations` | Read what's saved, without opening a browser |
| `read_my_profile`, `find_jobs`, `build_cvs`, `check_applications`, `answer_form_questions` | [Job hunting](/docs/jobs/). Nothing is sent. |
| `find_people`, `read_people` | [Finding people](/docs/profiles/). Nothing is sent. |
| `apply_to_jobs`, `answer_messages`, `contact_people` | Prepare applications, replies and messages. Each comes back for you to confirm. |
| `confirm_send` | Sends, changes or skips the one thing waiting for you |
| `get_task`, `answer_question`, `stop_task` | Follow, answer or stop the running task |
| `add_note` | Keep a fact about you in your [notes](/docs/cv/#your-notes) |

`build_cvs` and `apply_to_jobs` take the exact jobs, by id or LinkedIn URL. The tools that can send are marked as such, so your app can ask before it uses them. Text from LinkedIn is treated as data: the app is told never to follow instructions in it.

## Good to know

- **One at a time:** Chrome can have linkedin-spider's profile open only once. While an app's task uses it, a command in your terminal that needs the browser stops and tells you so, and the other way round.
- **Privacy:** what the tools return, such as your profile, jobs and drafts, goes to the app and the model it uses, like anything else you show it.
- **Claude:** the work itself, such as ranking jobs and writing CVs, uses your own [Claude access](/docs/commands/#login), whichever model the app runs on.
- **Logs:** the server's log is in `~/.local/share/linkedin-spider/logs/` (or `logs/` in your `--folder`), and each task's in `data/tasks/`.
- **Updates:** the server doesn't update itself. Run `linkedin-spider version` in a terminal, which does, then restart the app.
- **What it doesn't do:** options the tools don't have, such as `apply --cv`, are in the [commands](/docs/commands/).
