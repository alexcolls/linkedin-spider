# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
From 0.5.0, entries are written by python-semantic-release from Conventional Commits.

<!-- version list -->

## v0.15.0 (2026-12-26)

### Bug Fixes

- **browser**: Let a task be stopped while it waits for a login or a CAPTCHA
  ([`caf8cea`](https://github.com/alexcolls/linkedin-spider/commit/caf8ceacfd4c5ea228713262bc0933f33b59a03f))

### Documentation

- **web**: Document the MCP server
  ([`24636c5`](https://github.com/alexcolls/linkedin-spider/commit/24636c52c772dea27d18c211f9756fee39933d2f))

### Features

- **chat**: Pick the jobs a CV or apply step works on
  ([`89a9969`](https://github.com/alexcolls/linkedin-spider/commit/89a99695e7bd0931953fed60b4189be8bdbda82f))

- **mcp**: Let AI apps use linkedin-spider through an MCP server
  ([`33e155a`](https://github.com/alexcolls/linkedin-spider/commit/33e155aefce3bfa49897769421c77f561e6ffbcd))

### Performance Improvements

- **chat**: Load anthropic the first time you chat
  ([`f995ea1`](https://github.com/alexcolls/linkedin-spider/commit/f995ea180170f821dbc05b3f6bef0489c1cc5d08))


## v0.14.2 (2026-12-23)

### Bug Fixes

- **outreach**: Keep the sender's role and company facts as written
  ([`0182364`](https://github.com/alexcolls/linkedin-spider/commit/0182364a73ffac2924bf553e73afd035e36f20ce))

- **people**: Ask for the fit after its reason when reading a profile
  ([`9205d0b`](https://github.com/alexcolls/linkedin-spider/commit/9205d0b44428de432aec1e12ec51d0db200f299b))


## v0.14.1 (2026-12-22)

### Bug Fixes

- **outreach**: Run the printed cron line from the work folder by its full path
  ([`f201267`](https://github.com/alexcolls/linkedin-spider/commit/f20126790582b6b11296503877fb5ae21962b820))

### Documentation

- **web**: Document investors, clients, InMail and automatic outreach
  ([`4bae1ea`](https://github.com/alexcolls/linkedin-spider/commit/4bae1ea617a6e1ed40a0234437f1ab9af5351b9c))

- **web**: Give cron the full linkedin-spider path
  ([`dc0465c`](https://github.com/alexcolls/linkedin-spider/commit/dc0465cc7c5ff6d13265132beca9569af45709b3))


## v0.14.0 (2026-12-22)

### Documentation

- **web**: Add a walkthrough, recipes and an FAQ
  ([`a10619e`](https://github.com/alexcolls/linkedin-spider/commit/a10619efbf31ebad6684ba2be05d28c6fcb3712a))

- **web**: Add examples and sample output to every guide
  ([`f70d2e9`](https://github.com/alexcolls/linkedin-spider/commit/f70d2e91c002f121d85abbee0bdada570a5fdcd0))

- **web**: List every command option and setting in the reference
  ([`bb9446a`](https://github.com/alexcolls/linkedin-spider/commit/bb9446ac7dfc0a740b225def21c54ed61079d677))

### Features

- Find investors or clients and write to them
  ([`fb2d955`](https://github.com/alexcolls/linkedin-spider/commit/fb2d955bb49ed8e53f99681f5e6e448adf9a81df))

- **outreach**: Message whoever accepts a request sent with a note
  ([`b8def5d`](https://github.com/alexcolls/linkedin-spider/commit/b8def5d76334e153b1b4e059c9c8aa1b515c86b6))

- **outreach**: Send drafts without showing them with --auto
  ([`58f9f6f`](https://github.com/alexcolls/linkedin-spider/commit/58f9f6f405ef19729fb33e17023fa663a469b652))

- **outreach**: Send InMail to people you aren't connected to
  ([`40abe46`](https://github.com/alexcolls/linkedin-spider/commit/40abe46f0ae761f57f5c9071dec79a542ce8bba3))

### Refactoring

- **jobs**: Share the loop that asks what a request leaves unclear
  ([`7804646`](https://github.com/alexcolls/linkedin-spider/commit/780464612a4bbac0c23c9f02f7eebda389019e0f))


## v0.13.2 (2026-12-21)

### Bug Fixes

- **apply**: Leave optional questions empty when your notes say required only
  ([`d16ca57`](https://github.com/alexcolls/linkedin-spider/commit/d16ca572e8cad3e96c943cbfe91335a70dc2c142))


## v0.13.1 (2026-12-20)

### Bug Fixes

- **apply**: Log an application as sent when only Submit seemed to fail
  ([`d9a0850`](https://github.com/alexcolls/linkedin-spider/commit/d9a08502033e8b76a095fe562841c5af674c933d))

- **apply**: Say when a job has no Apply button
  ([`4adc710`](https://github.com/alexcolls/linkedin-spider/commit/4adc7107f267d2a2b05af0acf0cf45a22e2b8e86))

- **apply**: Write a cover letter when its upload button is required
  ([`2dbdb78`](https://github.com/alexcolls/linkedin-spider/commit/2dbdb7887ec1af6b216f9e89ab6dbf122a4169a8))


## v0.13.0 (2026-12-18)

### Bug Fixes

- **apply**: Let Claude rewrite an answer the form rejected
  ([`8d213e5`](https://github.com/alexcolls/linkedin-spider/commit/8d213e5e639c2fc94084e60a8d7ca4947edfab10))

- **apply**: Recognise a question Claude copies with its hint
  ([`9897955`](https://github.com/alexcolls/linkedin-spider/commit/989795515f10b6117ec48cb779c02b8912cd7acc))

### Documentation

- Explain the questions command
  ([`4ab02cb`](https://github.com/alexcolls/linkedin-spider/commit/4ab02cb4a274dd452dbf9858bf82829fab8f93b2))

- **web**: Explain the questions command
  ([`f5a0f38`](https://github.com/alexcolls/linkedin-spider/commit/f5a0f386a132ee534a7ce35567de41cb0dc2e755))

### Features

- Ask once what waiting applications need to know
  ([`7801f22`](https://github.com/alexcolls/linkedin-spider/commit/7801f22d85bea3fc529cfa9b5d082e684cd069cf))

- **apply**: Set a salary your notes' way, from the job's country and pay
  ([`6aff2ef`](https://github.com/alexcolls/linkedin-spider/commit/6aff2efe907ae3ed746603247efea5183a90c3bc))


## v0.12.1 (2026-12-17)

### Bug Fixes

- **apply**: Answer LinkedIn's date picker in its own format
  ([`09ff876`](https://github.com/alexcolls/linkedin-spider/commit/09ff8769a3c68840fbff1f7d66e143608959b76f))


## v0.12.0 (2026-12-17)

### Bug Fixes

- **apply**: Get past LinkedIn's job search safety reminder
  ([`64209ef`](https://github.com/alexcolls/linkedin-spider/commit/64209ef7eff83960e85f6c17b80ad0f2db06b6ad))

- **apply**: Let Claude answer a step that shows errors from the start
  ([`4d656db`](https://github.com/alexcolls/linkedin-spider/commit/4d656db31b044554193296635bca0c74142f7387))

- **apply**: Pick an option that ends in a non-breaking space
  ([`e4a7b5f`](https://github.com/alexcolls/linkedin-spider/commit/e4a7b5fc9ad0fc1b8eede19db1b949e9d9927331))

- **apply**: Read a question that has a note under it
  ([`9cc96a9`](https://github.com/alexcolls/linkedin-spider/commit/9cc96a9b10bab9a1d7fd283123e4489ab82c60a3))

- **apply**: Stop taking a section heading for a question's label
  ([`50dc2de`](https://github.com/alexcolls/linkedin-spider/commit/50dc2de26b16aa6fbf8995fc222172655db497bb))

### Features

- **apply**: Say why a form couldn't be finished
  ([`4c7b900`](https://github.com/alexcolls/linkedin-spider/commit/4c7b90007bfb42409e8ddcba49dbf25a97723d03))


## v0.11.1 (2026-12-16)

### Bug Fixes

- **ai**: Share one Claude client between worker threads
  ([`61b5ef6`](https://github.com/alexcolls/linkedin-spider/commit/61b5ef6b6cdeff2c89de63690694a21f753597f5))

- **apply**: Clear a cover letter LinkedIn kept from another job
  ([`1a38fe3`](https://github.com/alexcolls/linkedin-spider/commit/1a38fe3a28973de566dcd37a7b010279c490ef35))

- **apply**: Click buttons that a sticky footer or dialog covers
  ([`c8e179f`](https://github.com/alexcolls/linkedin-spider/commit/c8e179f6b9ad0ad410c52e801f792edc640f0eda))

- **apply**: Skip a job whose form shows it needs office days
  ([`7fde858`](https://github.com/alexcolls/linkedin-spider/commit/7fde858660613508922c1ef521fcbfb2944bc276))

- **apply**: Stop taking "recovery" and "coverage" for a cover letter
  ([`856b22d`](https://github.com/alexcolls/linkedin-spider/commit/856b22d6dbe3c78d398e75ccedd97bfb1818e70d))


## v0.11.0 (2026-12-15)

### Bug Fixes

- **apply**: Ask for missing answers one at a time
  ([`182bce4`](https://github.com/alexcolls/linkedin-spider/commit/182bce49e8a5b5c1682bdde1255a95377113fbf1))

- **apply**: Count a hybrid work model with office days as a requirement
  ([`c87d6d3`](https://github.com/alexcolls/linkedin-spider/commit/c87d6d3c2a2a3d77bacbee3248f2125220fcf297))

- **apply**: Count an application sent when Chrome died on Submit
  ([`9f79b8d`](https://github.com/alexcolls/linkedin-spider/commit/9f79b8d448dd40558a3fe66a8d9d02b7bd6f7c2b))

- **apply**: Wait for each form step and its dialogs to finish drawing
  ([`ccfa713`](https://github.com/alexcolls/linkedin-spider/commit/ccfa713ae745cf917736cd92211dc3b760eb2c33))

- **browser**: Reopen Chrome when it dies under a page load
  ([`099fab1`](https://github.com/alexcolls/linkedin-spider/commit/099fab1f7de486ab1a78eed333400ff79948ece0))

### Features

- **apply**: Send one CV to every job with --cv
  ([`144ef8a`](https://github.com/alexcolls/linkedin-spider/commit/144ef8a36a91c1babd1ea4a6c21a5509c225c530))


## v0.10.0 (2026-12-15)

### Bug Fixes

- **browser**: Scroll the panels newer LinkedIn pages scroll, and stop once nothing loads
  ([`2935e71`](https://github.com/alexcolls/linkedin-spider/commit/2935e71ad7cf8a38e380646e04b877ae31ff1db6))

- **browser**: Stop a run when Chrome closes or stops answering
  ([`464a8fb`](https://github.com/alexcolls/linkedin-spider/commit/464a8fb78555cfd388ce628b2eadb655c10e1ac3))

- **jobs**: Run every search in a plan, each with its share of the results
  ([`99c5090`](https://github.com/alexcolls/linkedin-spider/commit/99c5090431b1ce8ff4b73ab888db6a7b12b74ec3))

### Documentation

- Document CV themes
  ([`7050631`](https://github.com/alexcolls/linkedin-spider/commit/70506313105ce0e218be8915e82edd6298d9158b))

- Explain lists of people and outreach
  ([`6a8b385`](https://github.com/alexcolls/linkedin-spider/commit/6a8b385366a2598b1be4713c9a622e80515c7d7b))

- **web**: Document CV themes
  ([`2801c2c`](https://github.com/alexcolls/linkedin-spider/commit/2801c2cc47e1e7ff65e0214199ec6e2c44260347))

- **web**: Explain lists of people and outreach
  ([`be07f99`](https://github.com/alexcolls/linkedin-spider/commit/be07f99fa40fd2a8d7ed002c93fbd7b2c9d08dca))

### Features

- **apply**: Skip jobs you can't take, and keep going through long runs
  ([`8f7b08b`](https://github.com/alexcolls/linkedin-spider/commit/8f7b08ba8cab676e123ddf2416d7377212fb5106))

- **cv**: Leave the photo out when a posting asks, and localize the location
  ([`c01fde2`](https://github.com/alexcolls/linkedin-spider/commit/c01fde2740dc0c8b7c803b3fb2b9f5f63bdadb4d))

- **cv**: Print CVs with linkedin-cv themes
  ([`f90b066`](https://github.com/alexcolls/linkedin-spider/commit/f90b066142053115256fd571a8a84aac76d3143b))

- **people**: Build organised lists of people and write each one a message
  ([`5553a39`](https://github.com/alexcolls/linkedin-spider/commit/5553a39383c0f1060ba306899271f01693b6e761))

### Performance Improvements

- **cv**: Aim each shortening round at a word count
  ([`10e497e`](https://github.com/alexcolls/linkedin-spider/commit/10e497e101115e7d08eb89b78882f52f41db7d85))

### Breaking Changes

- **people**: Search and scrape take a list name. profile_urls.txt, the CSV, JSON and Excel profile
  exports, export.default_format, scrape --resume and --dry-run, and the sessions command are gone.
  Add the profiles you had with: search <list> "who they are" --urls profile_urls.txt


## v0.9.0 (2026-12-15)

### Bug Fixes

- **messages**: Don't guess people's pronouns in reply summaries
  ([`46ceacc`](https://github.com/alexcolls/linkedin-spider/commit/46ceaccaa523f835c78fccb4d7869d9b13b81686))

### Documentation

- Explain how inbox asks, remembers your choices and keeps conversations
  ([`0f37b79`](https://github.com/alexcolls/linkedin-spider/commit/0f37b79a44455db5f654bdc2b767fca21002ce42))

- Use uv for development setup, checks and manual publishing
  ([`87d4148`](https://github.com/alexcolls/linkedin-spider/commit/87d41481bba1d5e0d834188c99dee0c83f529d75))

- **web**: Explain how inbox asks, remembers your choices and keeps conversations
  ([`6893a7c`](https://github.com/alexcolls/linkedin-spider/commit/6893a7c08381ca6825675588a98ba72c0e6957ed))

### Features

- **messages**: Ask what Claude can't answer, remember your choices and keep each conversation
  ([`b764566`](https://github.com/alexcolls/linkedin-spider/commit/b7645662e043e24fb4bd6e8f63f0b84341b02493))

- **messages**: Go through the whole inbox, not only its top 20
  ([`780d925`](https://github.com/alexcolls/linkedin-spider/commit/780d925f9e5dc5b3a4d6c039805b11650e6958e6))


## v0.8.0 (2026-12-13)

### Documentation

- Explain the data folder, follow-up and smarter CVs
  ([`54c2daa`](https://github.com/alexcolls/linkedin-spider/commit/54c2daaae97de5eac4fd56bd74e137794f346585))

- **web**: Explain the data folder, follow-up and smarter CVs
  ([`905ae99`](https://github.com/alexcolls/linkedin-spider/commit/905ae99bf420572d840d53fcd4da6e99e6e5ac5c))

### Features

- **applications**: Keep every application and check its status on LinkedIn
  ([`9564d30`](https://github.com/alexcolls/linkedin-spider/commit/9564d3098c3dadcca2875c6a43a8fba1ef548e57))

- **apply**: Write CVs several at a time and keep what each application sent
  ([`5c3bcd0`](https://github.com/alexcolls/linkedin-spider/commit/5c3bcd0d0bfa537e78a0e21056b85f1903b8dd22))

- **chat**: Continue the last conversation, and check applications and messages
  ([`5478600`](https://github.com/alexcolls/linkedin-spider/commit/5478600fa207b18df5f53642068b224f47ef985f))

- **cv**: Learn from your notes and feedback, check key terms and reuse similar CVs
  ([`f41370b`](https://github.com/alexcolls/linkedin-spider/commit/f41370bffbf7f9dd5de11509de1679156d6486d1))

- **data**: Keep your data in one folder, whichever folder you run from
  ([`52dd4c7`](https://github.com/alexcolls/linkedin-spider/commit/52dd4c7768e8e32153e06c7f5ed65e4bf8549659))

- **messages**: Answer the LinkedIn messages waiting on you
  ([`c36fb12`](https://github.com/alexcolls/linkedin-spider/commit/c36fb12e1eae98766a45b65062a40d0f11e334fe))


## v0.7.1 (2026-12-13)

### Bug Fixes

- **cv**: Write CVs and cover letters only in languages you speak well
  ([`b3546e0`](https://github.com/alexcolls/linkedin-spider/commit/b3546e04696ccee6b7ab44a94002d4b79b212336))

### Documentation

- Explain which language CVs are written in
  ([`2db2277`](https://github.com/alexcolls/linkedin-spider/commit/2db2277281132de95158f6bc3abe5c42b1056bd1))

- **web**: Explain which language CVs are written in
  ([`631a0c5`](https://github.com/alexcolls/linkedin-spider/commit/631a0c59bcc2f526bc876c3a7c0773282b83a998))


## v0.7.0 (2026-12-13)

### Documentation

- Explain signing in to Claude with `linkedin-spider login`
  ([`7ef9ec9`](https://github.com/alexcolls/linkedin-spider/commit/7ef9ec92a5f442e5c02e3e367af9ac0b264e27ec))

- **web**: Explain signing in to Claude with `linkedin-spider login`
  ([`ddb105e`](https://github.com/alexcolls/linkedin-spider/commit/ddb105eaac7b92ab1a05135f546a8e2d161b1e4e))

### Features

- **auth**: Sign in to Claude with `login` and keep the API key per user
  ([`0fb323a`](https://github.com/alexcolls/linkedin-spider/commit/0fb323ad3ef6d415aa1581b4bd77a482d09ba963))


## v0.6.0 (2026-12-13)

### Features

- **cli**: Animate the spider in the intro, while thinking, in the toolbar and the menu
  ([`251c9bc`](https://github.com/alexcolls/linkedin-spider/commit/251c9bce0b6dadee19c1d7fa1eed29fdb74e1311))

- **cli**: Draw a 3D spider in braille dots
  ([`c096c8a`](https://github.com/alexcolls/linkedin-spider/commit/c096c8a815a55a9bb9acd52d5b763f8120600c56))

### Refactoring

- **cli**: Check for Windows before the menu reads keys
  ([`e7e2f8f`](https://github.com/alexcolls/linkedin-spider/commit/e7e2f8ff66c8ddcffcaa97325e0752be44946abf))


## v0.5.1 (2026-12-11)

### Bug Fixes

- **install**: Tell users to delete the old install folder, not run its uninstall.sh
  ([`0065199`](https://github.com/alexcolls/linkedin-spider/commit/0065199bc624e6e6fc07bef8ce5e3bc33b5bb763))


## v0.5.0 (2026-12-11)

### Bug Fixes

- **cli**: Line up the right border of the settings menu row
  ([`9cd7400`](https://github.com/alexcolls/linkedin-spider/commit/9cd7400a1303639cb74ac666658afb7002d4cdcc))

- **cv**: Fail when no cv could be built
  ([`4f66ecc`](https://github.com/alexcolls/linkedin-spider/commit/4f66ecc9df93d5338dd7775cbbb7f0313c3af463))

- **cv**: Keep every page-fitting try after the review rounds
  ([`c8ebb0c`](https://github.com/alexcolls/linkedin-spider/commit/c8ebb0cc1de4a630f800373b1ddd328da5aac22b))

- **cv**: Keep the languages the job or its location uses
  ([`36bb3f1`](https://github.com/alexcolls/linkedin-spider/commit/36bb3f19c236041dbfa1fe834b9f3dc98a448851))

- **cv**: Print dates and language names in the cv's language
  ([`7147792`](https://github.com/alexcolls/linkedin-spider/commit/71477929e4708979b576fc03ad68f058b8be3b59))

- **deps**: Require soupsieve 4 for three security advisories
  ([`c7e2751`](https://github.com/alexcolls/linkedin-spider/commit/c7e27518f9ab2f6032e6d9859ec53945e0a3c7d9))

- **me**: Check claude access before reading the profile
  ([`6186160`](https://github.com/alexcolls/linkedin-spider/commit/6186160b2770b1419ec4d5d5b22f2caf37af140b))

- **me**: Download the profile photo with the browser's user agent
  ([`7cd5aab`](https://github.com/alexcolls/linkedin-spider/commit/7cd5aab83a5eec7c6eb7c088f3c43e352cae207f))

### Documentation

- Describe releases by python-semantic-release
  ([`e246a72`](https://github.com/alexcolls/linkedin-spider/commit/e246a722564b2b9adbe81fcb1b4ebc819663f609))

- **changelog**: Add 0.4.0
  ([`e7707c8`](https://github.com/alexcolls/linkedin-spider/commit/e7707c8fdaf3f8d97dcb9c35f2427379d9edd5ed))

- **readme**: Install from linkedin-spider.com and link the site
  ([`2f3e0d4`](https://github.com/alexcolls/linkedin-spider/commit/2f3e0d45b79652b54179fcae86dd2da582370551))

- **web**: Add a download page for each os and serve the installers
  ([`0bb6321`](https://github.com/alexcolls/linkedin-spider/commit/0bb63217037cc7e22fd66748c7510e038466ace6))

- **web**: Add the landing page, with a spider web that reacts to you
  ([`768b21b`](https://github.com/alexcolls/linkedin-spider/commit/768b21bb9da69f31a7652b59e7f6bdba3bb9ee73))

- **web**: Port the readme to the docs, with the changelog
  ([`82f6225`](https://github.com/alexcolls/linkedin-spider/commit/82f62257c071f0e0464ead3a98b5d41328cb8c3e))

### Features

- **cli**: Update to the latest release before running
  ([`d7c0178`](https://github.com/alexcolls/linkedin-spider/commit/d7c01785a78e0f3c80f1143ffc3a0b645c25ea53))


## [0.4.0] - 2026-12-10

### Changed
- **Breaking:** the PyPI package is now `linkedin-spider-package` (it was `linkedin-tarantula`), and its alias command is `linkedin-spider-package`. The `linkedin-spider` command is unchanged
- The one-line installers install the latest GitHub release instead of `main`, and remove an installed `linkedin-tarantula` first. `uninstall.sh` removes either package
- Releases are uploaded to PyPI with trusted publishing, from a job that runs apart from the tests and build

## [0.3.0] - 2026-11-30

### Added
- Chat: running `linkedin-spider` with no command opens a chat. Claude reads what's saved and proposes a task built from the app's commands, which runs in the background once you confirm it. Its questions, document approvals and Submit confirmations come up in the chat, and its log goes to `data/tasks/`. `/status`, `/task`, `/stop`, `/menu`, `/clear`, `/help` and `/exit`
- Review agent: checks each CV and cover letter against the job and sends concrete changes back to the writer (`cv.review`, `--[no-]review`)
- Design agent: looks at each rendered CV and restyles it without changing the text; cover letters take the design of their CV (`cv.design`, `--[no-]design`)
- Your LinkedIn profile photo on CVs and cover letters, saved by `me`, or alone with `me --photo-only` (`cv.photo`, `--[no-]photo`)
- Each new CV and cover letter opens for you to accept, turn down or send back with your changes, up to 3 times
- Automatic apply mode (`apply.auto`, `--auto`): no previews, questions or confirmations, still at most 10 applications per run; jobs with questions your profile and saved answers can't answer are skipped. `cv --auto` builds documents without asking
- Press **v** at the Submit prompt to open the CV and cover letter that will be sent
- `me` finds your profile from the logged-in session, so the URL is optional
- Chrome keeps its own profile (`browser.profile_dir`), so you log in to LinkedIn once; without credentials, a visible browser waits for you to log in
- One-line installers for macOS, Linux (`install.sh`, also piped from GitHub) and Windows (`install.ps1`); they install uv when it's missing

### Changed
- Cover letters are written only when an application form has a place for one, and `apply` writes them by default (`apply.cover_letters`, `--[no-]cover-letters`)
- The classic menu moved behind `/menu` in the chat
- `prompt-toolkit` is a new dependency
- CI runs the tests on Linux, macOS and Windows, and installs the command on all three

### Fixed
- Easy Apply follows LinkedIn's redesigned form: the new Apply button and dialog, uploads through its upload buttons, question labels and errors, Next, Review and Discard buttons in English and Spanish, steps that don't move on without saying why, and waiting for the form to fill in
- Discarding an application now waits for LinkedIn's "discard?" question, and a skipped application's form is discarded
- A clear message when another window or run already has Chrome's profile open
- `me` waits for LinkedIn to redirect `/in/me/` to your profile
- The banner and `config.yaml` are read as UTF-8, which Windows didn't do

### Security
- The Next button could match a visible Submit button on the last Easy Apply step and send the application without your confirmation; only Submit after your yes sends it now
- Selenium Manager no longer sends usage stats to plausible.io, and no longer prefers an old chromedriver on your PATH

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

[0.4.0]: https://github.com/alexcolls/linkedin-spider/compare/v0.3.0...v0.4.0
[0.3.0]: https://github.com/alexcolls/linkedin-spider/releases/tag/v0.3.0
[0.1.2]: https://github.com/alexcolls/linkedin-spider/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/alexcolls/linkedin-spider/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/alexcolls/linkedin-spider/releases/tag/v0.1.0
