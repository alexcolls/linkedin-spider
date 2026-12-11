#!/usr/bin/env bash
#
# Install the `linkedin-spider` command on macOS or Linux. Windows: install.ps1.
#
#   curl -fsSL https://raw.githubusercontent.com/alexcolls/linkedin-spider/main/install.sh | bash
#
# Piped like that, it installs the latest GitHub release. Run as
# ./install.sh from a checkout, it installs that checkout.
#
# The command goes into its own isolated environment with uv (installed first
# if neither uv nor pipx is there), so it runs from any folder and can be
# upgraded or removed cleanly.
#
set -euo pipefail

GITHUB="https://github.com/alexcolls/linkedin-spider"
LEGACY_DIR="$HOME/.linkedin-spider-installation"
LEGACY_WRAPPER="$HOME/.local/bin/linkedin-spider"

info() { printf '\033[0;36m%s\033[0m\n' "$*"; }
ok() { printf '\033[0;32m✓ %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m⚠ %s\033[0m\n' "$*"; }
fail() { printf '\033[0;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

# Piped into bash there's no script file, and no checkout to install from
SCRIPT_DIR="$(dirname "${BASH_SOURCE[0]:-}")"
if [[ -n "${BASH_SOURCE[0]:-}" && -f "$SCRIPT_DIR/pyproject.toml" ]]; then
    REPO="$(cd "$SCRIPT_DIR" && pwd)"
    PACKAGE="${REPO}[excel]"
    info "Installing linkedin-spider from $REPO"
else
    command -v curl >/dev/null 2>&1 || fail "curl is needed to find the latest release."
    # GitHub redirects releases/latest to releases/tag/<tag>
    LATEST="$(curl -fsSLI -o /dev/null -w '%{url_effective}' "$GITHUB/releases/latest")" \
        || fail "Couldn't reach $GITHUB"
    [[ "$LATEST" == */releases/tag/* ]] || fail "No release found at $GITHUB/releases"
    TAG="${LATEST##*/}"
    PACKAGE="linkedin-spider-package[excel] @ $GITHUB/archive/refs/tags/$TAG.zip"
    info "Installing linkedin-spider $TAG from GitHub"
fi

# Versions before 0.2.0 installed a wrapper script where the new command goes
if [[ -f "$LEGACY_WRAPPER" && ! -L "$LEGACY_WRAPPER" ]] \
    && grep -q "LinkedIn Spider - System wrapper script" "$LEGACY_WRAPPER"; then
    rm -f "$LEGACY_WRAPPER"
    ok "Removed the old wrapper script"
fi

# Up to 0.3.0 the package was linkedin-tarantula, with the same command: remove it
if command -v uv >/dev/null 2>&1 && uv tool list 2>/dev/null | grep -q '^linkedin-tarantula '; then
    uv tool uninstall linkedin-tarantula
    ok "Removed the old linkedin-tarantula package"
fi
if command -v pipx >/dev/null 2>&1 && pipx list --short 2>/dev/null | grep -q '^linkedin-tarantula '; then
    pipx uninstall linkedin-tarantula
    ok "Removed the old linkedin-tarantula package"
fi

new_path=false
if ! command -v uv >/dev/null 2>&1 && ! command -v pipx >/dev/null 2>&1; then
    command -v curl >/dev/null 2>&1 || fail "curl is needed to install uv (https://docs.astral.sh/uv/)."
    info "Installing uv, which installs and isolates Python tools (https://docs.astral.sh/uv/)"
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
    new_path=true
fi

if command -v uv >/dev/null 2>&1; then
    # uv fetches a suitable Python itself if the system one is too old
    uv tool install --force --python ">=3.11.5" "$PACKAGE"
else
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 11, 5))' \
        || fail "Python 3.11.5 or newer is required (found $(python3 --version 2>&1))"
    pipx install --force "$PACKAGE"
fi
ok "Installed the linkedin-spider command"

if [[ "$new_path" == true ]]; then
    warn "uv added ~/.local/bin to your PATH: open a new terminal before running linkedin-spider."
elif ! command -v linkedin-spider >/dev/null 2>&1; then
    warn "linkedin-spider isn't on your PATH yet. Run 'uv tool update-shell' or 'pipx ensurepath', then open a new terminal."
fi

if ! command -v google-chrome >/dev/null 2>&1 \
    && ! command -v google-chrome-stable >/dev/null 2>&1 \
    && ! command -v chromium >/dev/null 2>&1 \
    && ! command -v chromium-browser >/dev/null 2>&1 \
    && [[ ! -d "/Applications/Google Chrome.app" && ! -d "$HOME/Applications/Google Chrome.app" ]] \
    && [[ ! -d "/Applications/Chromium.app" ]]; then
    if [[ "$(uname -s)" == Darwin ]]; then
        warn "Google Chrome is needed: https://www.google.com/chrome (or: brew install --cask google-chrome)"
    else
        warn "Google Chrome or Chromium is needed. On Debian/Ubuntu: sudo apt install chromium"
    fi
fi

if [[ -d "$LEGACY_DIR" ]]; then
    warn "$LEGACY_DIR is from an older version and no longer used."
    # Not with its uninstall.sh: that deletes ~/.local/bin/linkedin-spider, now the new command
    if [[ -f "$LEGACY_DIR/.env" ]]; then
        warn "Copy its .env to the folder you'll work in, then delete it: rm -rf $LEGACY_DIR"
    else
        warn "Delete it: rm -rf $LEGACY_DIR"
    fi
fi

cat <<'EOF'

Next steps:
  mkdir -p ~/job-hunt && cd ~/job-hunt
  linkedin-spider init      # writes config.yaml and your private .env here
  linkedin-spider doctor    # checks Chrome and your credentials
  linkedin-spider           # opens the chat
EOF
