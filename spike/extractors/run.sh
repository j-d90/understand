#!/usr/bin/env bash
# Extractor spike: index each evaluation repo with each extractor, via Docker Compose.
# Usage: [REPOS="earth-kg relate"] ./run.sh [tool ...]   (tools: codegraph graphify; default both)
# Repos are cloned by the `fetch` service into a Docker volume (never onto the host).
# Extractors run with no network, the repo read-only, and resource limits (compose.yaml).
set -euo pipefail
cd "$(dirname "$0")"
TOOLS=("${@:-codegraph graphify}"); TOOLS=(${TOOLS[*]})
export UID GID="$(id -g)"
mkdir -p work/out/codegraph work/out/graphify

timeout 20 docker info >/dev/null 2>&1 || { echo "Docker daemon not responding" >&2; exit 1; }
timeout 900 docker compose build -q fetch "${TOOLS[@]}"

grep -v '^#' repos.tsv | while IFS=$'\t' read -r name url sha; do
  if [ -n "${REPOS:-}" ] && [[ " $REPOS " != *" $name "* ]]; then continue; fi
  start=$(date +%s)
  REPO="$name" URL="$url" SHA="$sha" timeout 1800 docker compose run --rm -T fetch
  echo "fetch $name $(( $(date +%s) - start ))s"
  for tool in "${TOOLS[@]}"; do
    start=$(date +%s)
    set +e
    REPO="$name" timeout 3600 docker compose run --rm -T "$tool"
    code=$?
    set -e
    secs=$(( $(date +%s) - start ))
    echo "{\"tool\":\"$tool\",\"repo\":\"$name\",\"commit\":\"$sha\",\"exit\":$code,\"seconds\":$secs}" > "work/out/$tool/$name/run.json"
    echo "$tool $name exit=$code ${secs}s"
  done
done
