#!/bin/sh
# Runs inside the container: /repos/$REPO is the repo (read-only), /out/$REPO receives results.
set -eu
OUT="/out/$REPO"; rm -rf "$OUT"; mkdir -p "$OUT"
trap 'cat /sys/fs/cgroup/memory.peak > "$OUT/memory-peak.txt" 2>/dev/null || true' EXIT
mkdir -p /tmp/work && cp -a "/repos/$REPO/." /tmp/work/
codegraph version > "$OUT/version.txt" 2>&1
codegraph init /tmp/work --yes > "$OUT/log.txt" 2>&1
codegraph status /tmp/work --json > "$OUT/status.json" 2>>"$OUT/log.txt" || true
cp /tmp/work/.codegraph/codegraph.db "$OUT/"
