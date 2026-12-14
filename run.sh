#!/usr/bin/env bash
#
# Run linkedin-spider straight from this checkout, for development.
#
# Uses the uv environment, creating or syncing it as needed. Runs in your
# current folder, so .env, config.yaml and data/ are the ones there.
#
# Usage: ./run.sh [command] [options]
#
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

command -v uv >/dev/null 2>&1 || {
    echo "uv is needed for ./run.sh (https://docs.astral.sh/uv/). To just use the tool, run ./install.sh" >&2
    exit 1
}

exec uv run --project "$REPO" --extra excel linkedin-spider "$@"
