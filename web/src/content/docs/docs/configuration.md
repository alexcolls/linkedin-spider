---
title: Configuration
description: The .env and config.yaml files, every setting with its default and environment variable, and example setups.
---

Settings come from three places. When the same one is set in more than one, the first wins:

1. **An environment variable**, e.g. `HEADLESS=true linkedin-spider jobs "…"`
2. **`config.yaml`** in the folder you run the command in
3. **The default** listed below

`linkedin-spider init` writes both files for you. Because they're read from the current folder, each folder can have settings of its own. Your [data](/docs/files/) is shared by every folder, unless you set `export.data_dir`.

AI apps start `linkedin-spider mcp` in whatever project they have open, so it doesn't read that folder's files. It uses the ones in `~/.local/share/linkedin-spider`, or in the folder you pass with [`--folder`](/docs/mcp/#settings).

## `.env`

Holds secrets. `init` creates it so that only you can read it. Keep it out of version control.

```bash title=".env"
# Secrets for linkedin-spider. Settings live in config.yaml.
LINKEDIN_EMAIL='you@example.com'
LINKEDIN_PASSWORD='your-password'
# ANTHROPIC_API_KEY='sk-ant-...'
```

| Variable | Used for |
|---|---|
| `LINKEDIN_EMAIL`, `LINKEDIN_PASSWORD` | Logging in to LinkedIn. A visible browser waits up to 5 minutes for 2FA or a security check. Optional: without them you log in once in the browser window, and the session is kept. |
| `ANTHROPIC_API_KEY` | Optional. Overrides the key or sign-in saved by [`linkedin-spider login`](/docs/commands/#login), which works in every folder. |

## `config.yaml`

Holds everything else. This is the [full template](https://github.com/alexcolls/linkedin-spider/blob/main/config.yaml) that `init` writes, with each setting's default:

```yaml title="config.yaml"
scraper:
  min_delay: 10           # random wait between pages, in seconds
  max_delay: 25
  max_search_pages: 5     # Google result pages per people search
  scroll_duration: 15     # seconds spent scrolling each profile so it loads

browser:
  headless: false         # true: no window, so no solving CAPTCHAs or 2FA
  window_width: 1920
  window_height: 1080
  user_agent: ""          # empty: Chrome's own
  binary: ""              # e.g. /usr/bin/chromium; empty: Google Chrome
  profile_dir: ""         # empty: ~/.local/share/linkedin-spider/chrome-profile; "none": fresh each time

ai:
  model: "claude-opus-5-5"

cv:
  design: true            # the designer agent
  photo: true             # your profile photo on CVs and letters
  theme: ""               # a linkedin-cv theme in place of the designer, e.g. modern
  review: true            # the reviewer agent

apply:
  cover_letters: true     # write one when a form has a place for it
  auto: false             # no previews, questions or confirmations

messages:
  auto: false             # send replies that commit you to nothing without asking

outreach:
  auto: false             # send outreach, investors and clients drafts without showing them

export:
  data_dir: "data"        # relative: inside ~/.local/share/linkedin-spider
  timestamp_filenames: true

logging:
  level: "INFO"           # DEBUG, INFO, WARNING, ERROR or CRITICAL
  file: "logs/linkedin-spider.log"
  console: true
```

## Every setting

| Setting | Environment variable | Default | |
|---|---|---|---|
| `scraper.min_delay` | `MIN_DELAY` | `10` | Shortest random wait between pages, in seconds |
| `scraper.max_delay` | `MAX_DELAY` | `25` | Longest random wait between pages, in seconds |
| `scraper.max_search_pages` | `MAX_SEARCH_PAGES` | `5` | Google result pages read per people search |
| `scraper.scroll_duration` | `SCROLL_DURATION` | `15` | Seconds spent scrolling each profile so it loads |
| `browser.headless` | `HEADLESS` | `false` | Run Chrome without a window. You can't solve CAPTCHAs or 2FA then. |
| `browser.window_width` / `window_height` | `WINDOW_WIDTH` / `WINDOW_HEIGHT` | `1920` / `1080` | Browser window size |
| `browser.user_agent` | `USER_AGENT` | Chrome's own | A custom user agent |
| `browser.binary` | `CHROME_BINARY` | Google Chrome | Chrome or Chromium to use, e.g. `/usr/bin/chromium` |
| `browser.profile_dir` | `CHROME_PROFILE` | `~/.local/share/linkedin-spider/chrome-profile` | Where Chrome keeps its profile, so your LinkedIn login lasts between runs. `none` starts a fresh, logged-out profile every time. |
| `ai.model` | `AI_MODEL` | `claude-opus-5-5` | Claude model for everything. `claude-sonnet-5-5` costs about half. |
| `cv.review` | `CV_REVIEW` | `true` | The reviewer agent checks each CV and letter against the job |
| `cv.design` | `CV_DESIGN` | `true` | The designer agent styles each CV |
| `cv.photo` | `CV_PHOTO` | `true` | Your profile photo on CVs and letters |
| `cv.theme` | `CV_THEME` | | Print CVs with a [linkedin-cv](https://github.com/alexcolls/linkedin-cv) theme in place of the designer, e.g. `modern`, `classic`, `minimal` or `midnight` |
| `apply.cover_letters` | `COVER_LETTERS` | `true` | Write a cover letter when an application form has a place for one |
| `apply.auto` | `AUTO_APPLY` | `false` | [Automatic mode](/docs/apply/#automatic-mode): no previews, questions or confirmations |
| `messages.auto` | `AUTO_REPLY` | `false` | Send [inbox](/docs/apply/#answer-your-messages) replies that commit you to nothing without showing them first |
| `outreach.auto` | `AUTO_OUTREACH` | `false` | Send [outreach](/docs/profiles/#automatic-mode), `investors` and `clients` drafts without showing them first. A person Claude would skip is never contacted. |
| `export.data_dir` | `DATA_DIR` | `data` | Where everything is saved. A relative path is inside `~/.local/share/linkedin-spider` (or `$XDG_DATA_HOME/linkedin-spider`). |
| `export.timestamp_filenames` | `TIMESTAMP_FILENAMES` | `true` | Add a timestamp to jobs CSV names |
| `logging.level` | `LOG_LEVEL` | `INFO` | `DEBUG` shows every step |
| `logging.file` | `LOG_FILE` | `logs/linkedin-spider.log` | Log file, relative to the folder you run in |
| `logging.console` | | `true` | Also log to the terminal |

`true` and `false` in environment variables are read as on and off, and numbers as numbers.

## Examples

### A cheaper setup

Sonnet costs about half as much as Opus. With the reviewer and designer off, each CV takes fewer calls, and a [linkedin-cv theme](/docs/cv/#themes) still gives it a clean design:

```yaml title="config.yaml"
ai:
  model: "claude-sonnet-5-5"
cv:
  review: false
  design: false
  theme: "modern"
```

### Chromium on Linux

```yaml title="config.yaml"
browser:
  binary: "/usr/bin/chromium"
```

### Two separate job hunts

Each folder can keep its own data, for example one search for yourself and one for a friend, each with its own `me.json`, CVs and applications:

```yaml title="~/hunt-friend/config.yaml"
export:
  data_dir: "friend"   # ~/.local/share/linkedin-spider/friend
browser:
  profile_dir: "~/.local/share/linkedin-spider/chrome-friend"   # their own LinkedIn login
```

### One-off overrides

```bash
AI_MODEL=claude-sonnet-5-5 linkedin-spider cv          # a cheaper model, this run only
LOG_LEVEL=DEBUG linkedin-spider apply                  # every step in the log
DATA_DIR=/tmp/try linkedin-spider jobs "…"             # try something without touching your data
```

:::caution[Keep the delays]
`min_delay` and `max_delay` limit the load on LinkedIn and make your account less likely to be restricted. Lowering them is the fastest way to lose access. Read [Responsible use](/docs/responsible-use/).
:::
