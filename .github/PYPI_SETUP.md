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

### Method 1: Automatic (via GitHub Release) ⭐ Recommended

1. Update the version in `pyproject.toml` and add its section to `CHANGELOG.md`:
   ```bash
   poetry version minor  # or patch, major
   ```

2. Commit, and merge to `main`:
   ```bash
   git commit -am "chore(release): $(poetry version -s)"
   ```

3. Publish a GitHub release, from the web or with the GitHub CLI:
   ```bash
   gh release create "v$(poetry version -s)" --title "v$(poetry version -s)" --notes-file <(sed -n "/^## \[$(poetry version -s)\]/,/^## \[/p" CHANGELOG.md | sed '1d;$d')
   ```
   The tag must match the version in `pyproject.toml`.

4. The workflow will automatically:
   - Build the package
   - Publish to PyPI
   - Make it available via `pip install linkedin-spider-package`

### Method 2: Manual Workflow Trigger

1. Go to **Actions** → **📦 Publish to PyPI**
2. Click **"Run workflow"**
3. Choose environment: `pypi` or `testpypi`
4. Click **"Run workflow"**

### Method 3: Manual Local Publishing

1. Configure PyPI token locally:
   ```bash
   poetry config pypi-token.pypi pypi-YOUR_TOKEN_HERE
   ```

2. Build and publish:
   ```bash
   poetry build
   poetry publish
   ```

---

## 📋 Pre-Publishing Checklist

Before publishing, ensure:

- [ ] Version bumped in `pyproject.toml`
- [ ] `CHANGELOG.md` updated
- [ ] All tests pass: `poetry run pytest`
- [ ] Code formatted: `poetry run ruff format .`
- [ ] Linting clean: `poetry run ruff check .`
- [ ] Type checking: `poetry run mypy src/`
- [ ] `README.md` is up to date
- [ ] Author email is correct in `pyproject.toml`
- [ ] License file exists

---

## 🔄 Version Management

Use Poetry's version command:

```bash
# Patch release (0.1.0 → 0.1.1)
poetry version patch

# Minor release (0.1.0 → 0.2.0)
poetry version minor

# Major release (0.1.0 → 1.0.0)
poetry version major

# Specific version
poetry version 1.2.3
```

---

## 🧪 Testing with TestPyPI

Before publishing to PyPI, test with TestPyPI:

```bash
# Configure TestPyPI
poetry config repositories.testpypi https://test.pypi.org/legacy/
poetry config pypi-token.testpypi pypi-YOUR_TEST_TOKEN

# Build and publish to TestPyPI
poetry build
poetry publish -r testpypi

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

- [Poetry Publishing Docs](https://python-poetry.org/docs/libraries/#publishing-to-pypi)
- [PyPI Help](https://pypi.org/help/)
- [Packaging Python Projects](https://packaging.python.org/tutorials/packaging-projects/)
