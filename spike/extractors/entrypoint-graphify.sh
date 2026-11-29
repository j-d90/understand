#!/bin/sh
# Runs inside the container: /repos/$REPO is the repo (read-only), /out/$REPO receives results.
set -eu
OUT="/out/$REPO"; rm -rf "$OUT"; mkdir -p "$OUT"
trap 'cat /sys/fs/cgroup/memory.peak > "$OUT/memory-peak.txt" 2>/dev/null || true' EXIT
mkdir -p /tmp/work && cp -a "/repos/$REPO/." /tmp/work/
graphify --version > "$OUT/version.txt" 2>&1 || true
cd /tmp/work
graphify extract . --code-only > "$OUT/log.txt" 2>&1
cp -r /tmp/work/graphify-out/. "$OUT/"
