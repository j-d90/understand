#!/usr/bin/env bash
# Build the repo model for one evaluation repo: ./scripts/build.sh earth-kg [--force]
set -euo pipefail
cd "$(dirname "$0")/.."
name="${1:?usage: build.sh <repo> [--force]}"; shift
line=$(grep -P "^${name}\t" pipeline/repos.tsv) || { echo "unknown repo: $name (see pipeline/repos.tsv)" >&2; exit 1; }
IFS=$'\t' read -r _ url sha <<<"$line"
export UID GID="$(id -g)"
mkdir -p data
timeout 20 docker info >/dev/null 2>&1 || { echo "Docker daemon not responding" >&2; exit 1; }
REPO="$name" URL="$url" SHA="$sha" timeout 1800 docker compose run --rm -T fetch
timeout 3600 docker compose run --rm -T pipeline "$name" "$url" "$sha" "$@"
