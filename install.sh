#!/usr/bin/env bash
#
# Install the `linkedin-spider` command from this checkout.
#
# It goes into its own isolated environment with uv (preferred) or pipx, so it
# runs from any folder and can be upgraded or removed cleanly.
#
# Usage: ./install.sh
#
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE="${REPO}[excel]"
LEGACY_DIR="$HOME/.linkedin-spider-installation"
LEGACY_WRAPPER="$HOME/.local/bin/linkedin-spider"

info() { printf '\033[0;36m%s\033[0m\n' "$*"; }
ok() { printf '\033[0;32m✓ %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m⚠ %s\033[0m\n' "$*"; }
fail() { printf '\033[0;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

info "Installing linkedin-spider from $REPO"

# Versions before 0.2.0 installed a wrapper script where the new command goes
if [[ -f "$LEGACY_WRAPPER" && ! -L "$LEGACY_WRAPPER" ]] \
    && grep -q "LinkedIn Spider - System wrapper script" "$LEGACY_WRAPPER"; then
    rm -f "$LEGACY_WRAPPER"
    ok "Removed the old wrapper script"
fi

if command -v uv >/dev/null 2>&1; then
    # uv fetches a suitable Python itself if the system one is too old
    uv tool install --force --python ">=3.11" "$PACKAGE"
elif command -v pipx >/dev/null 2>&1; then
    python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' \
        || fail "Python 3.11 or newer is required (found $(python3 --version 2>&1))"
    pipx install --force "$PACKAGE"
else
    fail "Install uv (https://docs.astral.sh/uv/) or pipx (https://pipx.pypa.io), then run this again."
fi
ok "Installed the linkedin-spider command"

if ! command -v linkedin-spider >/dev/null 2>&1; then
    warn "linkedin-spider isn't on your PATH yet. Run 'uv tool update-shell' or 'pipx ensurepath', then open a new terminal."
fi

if ! command -v google-chrome >/dev/null 2>&1 \
    && ! command -v chromium >/dev/null 2>&1 \
    && ! command -v chromium-browser >/dev/null 2>&1; then
    warn "Google Chrome or Chromium is needed. On Debian/Ubuntu: sudo apt install chromium"
fi

if [[ -d "$LEGACY_DIR" ]]; then
    warn "$LEGACY_DIR is from an older version and no longer used."
    warn "Copy its .env to the folder you'll work in, then remove it with ./uninstall.sh"
fi

cat <<'EOF'

Next steps:
  mkdir -p ~/job-hunt && cd ~/job-hunt
  linkedin-spider init      # writes config.yaml and your private .env here
  linkedin-spider doctor    # checks Chrome and your credentials
  linkedin-spider           # opens the menu
EOF
