#!/usr/bin/env bash
# Run the pipeline test suite in its container: ./scripts/test.sh [pytest args]
set -euo pipefail
cd "$(dirname "$0")/.."
export UID GID="$(id -g)"
timeout 20 docker info >/dev/null 2>&1 || { echo "Docker daemon not responding" >&2; exit 1; }
timeout 900 docker compose run --rm -T test "$@"
