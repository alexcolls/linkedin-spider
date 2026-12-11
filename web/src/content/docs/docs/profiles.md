---
title: Profiles
description: Find LinkedIn profiles through Google Search, collect their public details, and export them.
---

```bash
linkedin-spider search "Python Developer" "Barcelona" --max-pages 5   # → data/profile_urls.txt
linkedin-spider scrape --format csv                                    # → data/profiles_<timestamp>.csv
```

- **Resume:** every profile is saved the moment it's scraped. If a run stops (Ctrl+C, a login wall, five failures in a row), `linkedin-spider sessions` lists it and `scrape --resume <session>` carries on and retries the failures.
- **Dry run:** `scrape --dry-run` shows what would be scraped, without opening a browser.
- **CAPTCHAs:** when Google shows one, solve it in the browser window and the search continues by itself.
- **Guided connect:** menu option 3 asks before each connection request, up to 10 per run.

Exports are CSV, JSON or Excel (`--format`, or `export.default_format` in [config.yaml](/docs/configuration/)).

:::caution
Scraped profiles are personal data. Laws such as GDPR and CCPA may apply to collecting, storing and using them, even when the profile is public. Read [Responsible use](/docs/responsible-use/).
:::
