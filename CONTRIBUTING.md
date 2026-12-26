# Contributing

Thanks for helping improve LinkedIn Spider. This guide covers the development setup, the conventions the project follows, and how releases are made.

## Reporting bugs and ideas

Search the [issues](https://github.com/alexcolls/linkedin-spider/issues) first, then open one with the matching template. For a bug, include the command you ran, what happened, your OS and Python version, the output of `linkedin-spider doctor`, and the relevant part of `logs/linkedin-spider.log`. Remove credentials and other people's personal data first.

## Development setup

You need [uv](https://docs.astral.sh/uv/) and Chrome or Chromium. uv fetches Python 3.11.5+ itself if yours is older.

```bash
git clone https://github.com/<you>/linkedin-spider.git
cd linkedin-spider
uv sync
uv run linkedin-spider --help     # or ./run.sh from any folder
```

## Checks

CI runs these on Python 3.11 and 3.14 on Linux, and 3.14 on macOS and Windows. Every pull request must pass them:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
uv run pytest
```

CI also installs the command with `install.sh` on Linux and macOS and `install.ps1` on Windows, then runs it. Test changes to either script the same way, with `UV_TOOL_DIR` and `UV_TOOL_BIN_DIR` pointing at a scratch folder so your own install isn't replaced.

## Project layout

```
src/linkedin_spider/
├── ai.py                 # Claude client, errors and structured answers
├── cli/                  # Typer commands, chat, MCP server, interactive menu, init and doctor
├── core/
│   ├── browser.py        # Chrome and the LinkedIn login
│   ├── jobs.py           # Job search, ranking and CSV
│   ├── cv.py             # Profile and photo capture, CVs, cover letters, PDF and Word output
│   ├── agents.py         # Review and design agents for CVs and cover letters
│   ├── apply.py          # Easy Apply and Greenhouse/Lever forms
│   ├── messages.py       # Answering LinkedIn messages
│   ├── people.py         # Lists of people: Google search, screening, reading profiles
│   ├── outreach.py       # Personal messages and connection requests to a list
│   ├── google_search.py  # Google Search for profile URLs
│   └── profile_parser.py # Login walls; the unsupported worker's profile parser
├── models/               # Profile model and URL checks
└── utils/                # Config, private files, logging
```

## Conventions

- **Tests:** every behaviour change comes with a test. Tests never touch the network, a real browser or Claude: they use fakes for the browser and for `ai.ask`, as the existing tests show. Each test runs in an empty temporary folder.
- **Safety:** anything that reaches real people, such as applications, messages or connection requests, needs a human confirmation and a per-run limit. Only LinkedIn URLs, plus Greenhouse and Lever forms when asked, are opened in the logged-in browser. Files with personal data are created readable only by their owner, and spreadsheet formulas are neutralised.
- **AI apps:** the MCP server's tests talk to it through the SDK's in-memory client. To try it with a real app, replace every action in `chat.RUNNERS` with a stand-in, and point `XDG_DATA_HOME` and `CHROME_PROFILE` at a scratch folder: an agent calls any tool it can, and one real action opens LinkedIn.
- **AI output:** facts come from the user's profile only, and are checked deterministically where possible (see `check_grounded`).
- **Commits** follow [Conventional Commits](https://www.conventionalcommits.org): `feat(jobs): …`, `fix(browser): …`, `docs: …`, `test: …`, `refactor: …`. Mark breaking changes with `!` or a `BREAKING CHANGE:` footer.
- **Branches:** work lands on `dev`, then goes to `stg` and `main` through pull requests from `dev`. Pull requests explain the why, and update `README.md` when users would notice the change. Don't edit `CHANGELOG.md` or the version: releases write them.

The Docker, Kubernetes, queue, database, worker and VPN code is unsupported. Only security fixes are accepted there, and nothing that adds scale, stealth or evasion.

## Releasing

Merging `dev` into `main` releases it. On each push to `main`, the [release workflow](.github/workflows/pypi.yaml) runs the tests, then [python-semantic-release](https://python-semantic-release.readthedocs.io) reads the Conventional Commits since the last tag: a `fix` or `perf` makes a patch release, a `feat` a minor one, and a breaking change a minor one while on 0.x. It bumps `pyproject.toml`, `uv.lock` and both versions in `server.json`, adds the release to `CHANGELOG.md`, commits `chore(release): <version>` to `main`, tags `v<version>` and creates the GitHub release. The one-line installers and `linkedin-spider` itself update to it, `linkedin-spider-package` is uploaded to PyPI, and `server.json` lists the new version in the MCP Registry (see [.github/PYPI_SETUP.md](.github/PYPI_SETUP.md)).

Commits that are only `build`, `chore`, `ci`, `docs`, `refactor`, `style` or `test` release nothing. With squash merges, the squashed message must be a Conventional Commit too. Merge `main` back into `dev` after a release, so `dev` has its version and changelog.

To see what the next release would be: `uvx --from python-semantic-release semantic-release --noop version --print` on `main`.

## License

By contributing you agree that your contributions are licensed under the [MIT License](LICENSE).
