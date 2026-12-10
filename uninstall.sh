#!/usr/bin/env bash
#
# Remove the `linkedin-spider` command, and anything older versions installed.
#
# Your work folders (.env, config.yaml, data/, logs/) are never touched.
#
# Usage: ./uninstall.sh
#
set -euo pipefail

LEGACY_DIR="$HOME/.linkedin-spider-installation"
LEGACY_WRAPPER="$HOME/.local/bin/linkedin-spider"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ok() { printf '\033[0;32m✓ %s\033[0m\n' "$*"; }
info() { printf '\033[0;36m%s\033[0m\n' "$*"; }

removed=false

# Up to 0.3.0 the package was linkedin-tarantula
for package in linkedin-spider-package linkedin-tarantula; do
    if command -v uv >/dev/null 2>&1 && uv tool list 2>/dev/null | grep -q "^$package "; then
        uv tool uninstall "$package"
        removed=true
    fi
    if command -v pipx >/dev/null 2>&1 && pipx list --short 2>/dev/null | grep -q "^$package "; then
        pipx uninstall "$package"
        removed=true
    fi
done

# Before 0.2.0: a wrapper script and a copy of the repository
if [[ -f "$LEGACY_WRAPPER" && ! -L "$LEGACY_WRAPPER" ]] \
    && grep -q "LinkedIn Spider - System wrapper script" "$LEGACY_WRAPPER"; then
    rm -f "$LEGACY_WRAPPER"
    removed=true
fi
if [[ -d "$LEGACY_DIR" ]]; then
    if [[ -f "$LEGACY_DIR/.env" ]]; then
        info "Keeping $LEGACY_DIR/.env: it holds your credentials. Move or delete it yourself."
        find "$LEGACY_DIR" -mindepth 1 -maxdepth 1 ! -name .env -exec rm -rf {} +
    else
        rm -rf "$LEGACY_DIR"
    fi
    removed=true
fi
rm -f "$REPO/.system-installed" "$REPO/.dev-installed"

if [[ "$removed" == true ]]; then
    ok "linkedin-spider is uninstalled. Your work folders were left as they are."
else
    info "No installation found."
fi
