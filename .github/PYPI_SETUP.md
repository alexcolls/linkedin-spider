# 📦 PyPI Publishing Setup Guide

This guide explains how to publish **linkedin-spider** to PyPI, automatically through GitHub Actions or by hand.

> **Note:** The PyPI package name is `linkedin-spider-package` (not `linkedin-spider`) because that name was already taken by another project. Up to 0.3.0 it was `linkedin-tarantula`. The CLI command remains `linkedin-spider`.

---

## 🔐 Trusted publishing

The workflow uploads with PyPI's [trusted publishing](https://docs.pypi.org/trusted-publishers/), so there's no token to store in GitHub. Set it up once:

1. Open [linkedin-spider-package's publishing settings](https://pypi.org/manage/project/linkedin-spider-package/settings/publishing/) on PyPI. Before the project's first upload, add it under [pending publishers](https://pypi.org/manage/account/publishing/) instead.
2. Add a GitHub publisher:
   - Owner: `alexcolls`
   - Repository name: `linkedin-spider`
   - Workflow name: `pypi.yaml`
   - Environment name: `pypi`

GitHub creates the `pypi` environment the first time the workflow runs. In the repository's **Settings → Environments → pypi** you can require your approval before each upload.

For TestPyPI, add the same publisher at [test.pypi.org](https://test.pypi.org/manage/account/publishing/) with environment `testpypi`.

---

## 🚀 Publishing Methods

### Method 1: Automatic (on every push to `main`) ⭐ Recommended

Merge `dev` into `main`. The workflow runs the tests, and python-semantic-release works out the version from the Conventional Commits since the last tag, bumps `pyproject.toml`, `uv.lock` and `server.json`, writes `CHANGELOG.md`, tags `v<version>` and creates the GitHub release. The build is then published to PyPI, and the release is listed in the [MCP Registry](#-mcp-registry). Pushes with only `build`, `chore`, `ci`, `docs`, `refactor`, `style` or `test` commits release nothing. See [CONTRIBUTING.md](../CONTRIBUTING.md#releasing).

### Method 2: Manual Workflow Trigger

This publishes the current version again, and doesn't touch the MCP Registry.

1. Go to **Actions** → **📦 Release**
2. Click **"Run workflow"**
3. Choose environment: `pypi` or `testpypi`
4. Click **"Run workflow"**

### Method 3: Manual Local Publishing

Build and publish with a PyPI token:
```bash
uv build
uv publish --token pypi-YOUR_TOKEN_HERE
```

---

## 🔌 MCP Registry

After each release's PyPI upload, the workflow's last job lists the new version in the [MCP Registry](https://registry.modelcontextprotocol.io), where AI apps look for servers. The entry is [`server.json`](../server.json): `io.github.alexcolls/linkedin-spider`, started with `uvx linkedin-spider-package mcp`.

There's nothing to set up:

- **Sign-in:** the job signs in with GitHub's OIDC token, which the registry trusts for `io.github.alexcolls/*`. No secret is stored.
- **Ownership:** the registry checks that the package's README on PyPI contains `<!-- mcp-name: io.github.alexcolls/linkedin-spider -->`. Keep that line in `README.md`.
- **Version:** python-semantic-release sets both versions in `server.json` in the release commit, and the job publishes the file from the release tag.
- **The publisher:** `mcp-publisher` is pinned in the workflow and its Sigstore signature is checked before it runs.

The job waits for the new version to show up on PyPI, and tries 5 times, a minute apart. If it still fails, the release and PyPI are already done: re-run the job from the Actions page. By hand, from the release tag, with [mcp-publisher](https://github.com/modelcontextprotocol/registry/releases):

```bash
mcp-publisher login github
mcp-publisher publish
```

To check what's listed: `curl "https://registry.modelcontextprotocol.io/v0/servers?search=io.github.alexcolls/linkedin-spider"`.

---

## 📋 Pre-Publishing Checklist

Before publishing, ensure:

- [ ] All tests pass: `uv run pytest`
- [ ] Code formatted: `uv run ruff format .`
- [ ] Linting clean: `uv run ruff check .`
- [ ] Type checking: `uv run mypy src/`
- [ ] `README.md` is up to date
- [ ] Author email is correct in `pyproject.toml`
- [ ] License file exists

---

## 🔄 Version Management

Versions come from the commits (see Method 1). To see what the next one would be, on `main`:

```bash
uvx --from python-semantic-release semantic-release --noop version --print
```

---

## 🧪 Testing with TestPyPI

Before publishing to PyPI, test with TestPyPI:

```bash
# Build and publish to TestPyPI
uv build
uv publish --publish-url https://test.pypi.org/legacy/ --token pypi-YOUR_TEST_TOKEN

# Test installation
pip install --index-url https://test.pypi.org/simple/ linkedin-spider-package
```

---

## 🐛 Troubleshooting

### "invalid-publisher" or "Invalid authentication"
- Check the trusted publisher's owner, repository, workflow name (`pypi.yaml`) and environment (`pypi`) on PyPI
- By hand: check the token is correct, starts with `pypi-` and hasn't expired

### "File already exists"
- Can't re-upload same version
- Bump version and try again
- PyPI doesn't allow replacing versions

### "Package name already taken"
- Choose a different name in `pyproject.toml`
- Or request name transfer from PyPI support

---

## 📚 Resources

- [uv: building and publishing a package](https://docs.astral.sh/uv/guides/package/)
- [PyPI Help](https://pypi.org/help/)
- [Packaging Python Projects](https://packaging.python.org/tutorials/packaging-projects/)
