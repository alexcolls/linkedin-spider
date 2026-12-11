---
title: The chat
description: Say what you want; Claude proposes a task, and runs it in the background once you confirm.
---

With no command, `linkedin-spider` opens a chat. Say what you want, for example:

```
› Read my LinkedIn profile
› Find remote Python backend jobs in Spain posted this week
› Build CVs and cover letters for the best 5 jobs, then apply
```

Claude reads what's saved and proposes a task: the steps, built from the [commands](/docs/commands/). **Nothing runs until you confirm it.** A task then runs in the background while you keep chatting. Its log goes to `data/tasks/`, and when a step needs you (a question, a CV to approve, a Submit to confirm) it asks in the chat.

## Chat commands

| Command | |
|---|---|
| `/status` | What's saved: profile, jobs, CVs, applications |
| `/task` | The running or last task, with its log |
| `/stop` | Stop the running task |
| `/menu` | The classic menu |
| `/clear` | Start a new conversation |
| `/help`, `/exit` | |
