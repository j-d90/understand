#!/usr/bin/env bash
# Extractor spike: index each evaluation repo with each extractor, in Docker.
# Usage: [REPOS="earth-kg relate"] ./run.sh [tool ...]   (tools: codegraph graphify; default both)
# Repos are cloned on the host (no repo code runs). Extraction runs in a
# container with no network, the repo mounted read-only, and resource limits.
set -euo pipefail
cd "$(dirname "$0")"
TOOLS=("${@:-codegraph graphify}"); TOOLS=(${TOOLS[*]})
WORK=work
mkdir -p "$WORK/repos" "$WORK/out"

for tool in "${TOOLS[@]}"; do
  docker build -q -t "understand-spike-$tool" -f "$tool.Dockerfile" . >/dev/null
done

grep -v '^#' repos.tsv | while IFS=$'\t' read -r name url sha; do
  if [ -n "${REPOS:-}" ] && [[ " $REPOS " != *" $name "* ]]; then continue; fi
  dir="$WORK/repos/$name"
  if [ ! -d "$dir/.git" ]; then
    git init -q "$dir"
    git -C "$dir" fetch -q --depth 1 "$url" "$sha"
    git -C "$dir" -c advice.detachedHead=false checkout -q FETCH_HEAD
  fi
  for tool in "${TOOLS[@]}"; do
    out="$WORK/out/$tool/$name"; rm -rf "$out"; mkdir -p "$out"
    start=$(date +%s)
    set +e
    timeout 3600 docker run --rm --network none \
      --memory 3g --memory-swap 3g --cpus 4 --pids-limit 512 \
      --cap-drop ALL --security-opt no-new-privileges \
      --user "$(id -u):$(id -g)" -e HOME=/tmp \
      -v "$PWD/$dir:/src:ro" -v "$PWD/$out:/out" \
      "understand-spike-$tool"
    code=$?
    set -e
    echo "{\"tool\":\"$tool\",\"repo\":\"$name\",\"commit\":\"$sha\",\"exit\":$code,\"seconds\":$(( $(date +%s) - start ))}" > "$out/run.json"
    echo "$tool $name exit=$code $(( $(date +%s) - start ))s"
  done
done
