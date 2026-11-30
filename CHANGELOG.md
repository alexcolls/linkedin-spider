# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-11-30

### Added
- `jobs`: find open LinkedIn jobs from a request in your own words. Claude asks clarifying questions, plans the searches and ranks the results by fit; the jobs are saved as CSV
- `me`: capture your LinkedIn profile (About, experience, education, skills, languages and more) into an editable `data/me.json`
- `cv`: a 1-2 page PDF CV per job, written only from your profile and focused on the job, checked against the profile for invented facts; optional Word version (`--docx`) and cover letter (`--cover-letters`), and `--rebuild`
- `apply`: guided Easy Apply that uploads the job's CV, answers questions from saved answers, your profile or you, and asks before every Submit (10 per run); `--external` fills Greenhouse and Lever forms on company sites the same way
- Menu items for the job search, CVs and applications
- `init`: write `config.yaml` and a private `.env` with your credentials to the current folder
- `doctor`: check Chrome, credentials and settings without calling LinkedIn or Claude
- `ai.model` and `browser.binary` settings

### Fixed
- Logging in again in the same session always failed
- `.env` was never read when installed with pip
- `.env.sample` silently overrode `config.yaml`
- The installed `linkedin-spider` command resolved paths, `.env` and `config.yaml` in its install directory
- Decimal delays crashed scraping and let connection requests exceed the per-run limit
- Ctrl+C left a dead browser that later menu actions reused
- Ctrl+C during a Google search threw away the URLs already found
- Error pages were saved as profiles
- Profile fields broke when LinkedIn added extra classes
- The log file was readable by other users
- Interactive export ignored the configured default format
- `${...}` in a `.env` value, such as a password, was expanded instead of kept as written

- Interrupted or blocked scraping runs keep everything scraped so far and can be resumed
- Location was saved as company; false CAPTCHA waits in Google search; page scrolling and delays
- Passwords from `.env` are kept exactly as written, and `config.yaml` settings are honoured

### Security
- Only LinkedIn profile and job URLs are ever opened in the logged-in browser
- Exports and session files are private to your user, and spreadsheet formulas in scraped text are neutralized
- Session cookies are stored as JSON instead of pickle; VPN commands run without a shell
- The Chrome sandbox stays on outside containers; no default database credentials or public ports
- lxml 6.1+ to exclude a known XXE issue

### Changed
- **Breaking:** Python 3.11+ is required; pandas, webdriver-manager and black are no longer dependencies
- **Breaking:** Guided Connect asks before each connection request and sends at most 10 per run
- **Breaking:** profile URLs are canonicalized (`https://www.linkedin.com/in/<slug>`) and other hosts are dropped
- Nothing is created on disk at import time
- **Breaking:** `install.sh` installs the command with uv or pipx instead of copying the repository to `~/.linkedin-spider-installation`; run it again to migrate, and `uninstall.sh` removes the old copy
- `run.sh` runs the checkout through Poetry from your current folder
- The README is rewritten around installing with uv or pipx, `init` and `doctor`; the distributed docs moved to `docs/distributed/`
- Issue forms for bug reports and feature requests
- CI runs lint, types and tests on every change and before publishing
- The Docker/Kubernetes distributed setup is marked unsupported

## [0.1.0] - 2025-01-12

### Added
- Initial release of LinkedIn Spider
- Interactive CLI with ASCII art and menu system
- Google Search integration for finding LinkedIn profiles
- Profile scraping with data extraction (name, title, company, location, about, followers)
- LinkedIn login integration with anti-detection features
- Export functionality (CSV, JSON, Excel)
- Configuration via environment variables (.env) and YAML (config.yaml)
- Optional VPN integration for IP rotation
- Progress bars and rich formatting for terminal output
- Auto-connect feature for sending connection requests
- Comprehensive logging system
- Profile data models with validation and deduplication
- Browser management with Selenium WebDriver
- Random delays and user agent rotation for anti-detection
- **Installation scripts** (install.sh, run.sh, uninstall.sh)
- System-wide installation option with global `linkedin-spider` command
- Development installation mode with Poetry
- Automatic dependency installation (Python, Poetry, Chrome/Chromium)
- Interactive installation wizard with multiple installation modes

### Features
- 🔍 Smart search via Google to avoid LinkedIn rate limits
- 🎨 Beautiful interactive CLI interface
- 📊 Multiple data export formats
- 🔐 Secure credential management
- 🌐 Optional VPN support
- ⚡ Progress tracking and batch processing
- 🛡️ Anti-detection measures
- 🚀 Easy installation with interactive wizard
- 🔧 System and development installation modes
- 🗑️ Clean uninstallation script

### Documentation
- Comprehensive README with installation and usage instructions
- Quick start guide with installation scripts
- Configuration examples and best practices
- Legal and ethical considerations
- Troubleshooting guide
- MIT License
- Contributing guidelines
- Detailed CHANGELOG

### Installation
- Three installation modes: system, development, or both
- Automatic dependency detection and installation
- Support for both Poetry and pip workflows
- Chrome/Chromium automatic setup
- Environment configuration wizard

## [0.1.1] - 2025-01-13

### Added
- 🤖 **CAPTCHA Detection**: Automatic detection of Google CAPTCHA challenges
- 🛑 **CAPTCHA Handler**: Interactive user-guided CAPTCHA resolution with pause/resume
- ✨ **Auto-Resume**: Automatic detection when CAPTCHA is resolved (no manual Enter press required!)
- ⏱️ **Smart Polling**: Checks every 2 seconds for CAPTCHA resolution with progress updates
- 📂 **Smart Data Directory**: Data folder now created in user's current working directory instead of installation path
- 🔄 **Environment Variable Preservation**: Wrapper script preserves user's working directory via `LINKEDIN_SPIDER_CWD`
- 🛡️ **Timeout Protection**: 5-minute maximum wait for CAPTCHA with intelligent fallback

### Fixed
- 🐛 Fixed CLI not running interactive menu by default when no command provided
- 🐛 Fixed data directory pointing to installation path instead of user's working directory
- 🐛 Fixed page iteration breaking when Google shows CAPTCHA
- 🐛 Fixed scraper continuing without results when CAPTCHA is present
- 🐛 Fixed pagination stopping after CAPTCHA resolution due to poor error handling
- 🐛 Improved next page navigation with explicit exception handling and logging

### Changed
- 📝 Updated README with enhanced CAPTCHA handling and data directory explanations
- 🔧 Improved wrapper script to capture and preserve user context
- 🎯 Changed CLI callback to properly handle subcommands and default interactive mode
- ⏲️ Increased wait times after CAPTCHA resolution and page navigation for stability

### Technical Details
- Added `_detect_captcha()` method with multiple detection strategies (iframes, selectors, keywords)
- Enhanced `_wait_for_captcha_resolution()` method with automatic polling and timeout handling
- Integrated CAPTCHA checks in `_scrape_current_page()` and `_go_to_next_page()` methods
- Modified `config.data_dir` property to use `LINKEDIN_SPIDER_CWD` environment variable
- Updated install.sh wrapper script to export user's working directory
- Improved `_go_to_next_page()` with granular error handling and better logging

## [0.1.2] - 2025-01-14

### Added
- 🎮 **Interactive Arrow-Key Navigation**: Navigate menu with ↑↓ arrow keys and Enter
- 🎨 **Enhanced Welcome Screen**: New spider ASCII art displayed before banner
- 📁 **src/ Layout**: Moved package to `src/linkedin_spider/` following modern Python best practices

### Changed
- 🎯 Menu navigation now supports arrow keys with visual selection indicator (▶)
- 🕷️ Updated banner design with improved spider ASCII art and layout
- 🏗️ Project structure refactored to use src/ layout for better separation of concerns
- 📝 Updated all documentation with new features and navigation

### Technical Details
- Implemented `get_key()` function using `termios` and `tty` for raw keyboard input
- Added `interactive_menu_select()` with arrow key detection and menu redrawing
- Modified `pyproject.toml` to use `packages = [{include = "linkedin_spider", from = "src"}]`
- Moved all source files from `linkedin_spider/` to `src/linkedin_spider/`

[0.1.2]: https://github.com/alexcolls/linkedin-spider/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/alexcolls/linkedin-spider/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/alexcolls/linkedin-spider/releases/tag/v0.1.0
