#!/usr/bin/env bash
#
# Run linkedin-spider straight from this checkout, for development.
#
# Uses the Poetry environment, creating it the first time. Runs in your current
# folder, so .env, config.yaml and data/ are the ones there.
#
# Usage: ./run.sh [command] [options]
#
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

command -v poetry >/dev/null 2>&1 || {
    echo "Poetry is needed for ./run.sh (https://python-poetry.org). To just use the tool, run ./install.sh" >&2
    exit 1
}

if ! poetry --project "$REPO" env info --path >/dev/null 2>&1; then
    poetry --project "$REPO" install --extras excel
fi

exec poetry --project "$REPO" run linkedin-spider "$@"
