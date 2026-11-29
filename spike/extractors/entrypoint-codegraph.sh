#!/bin/sh
# Runs inside the container: /src is the repo (read-only), /out receives results.
set -eu
mkdir -p /tmp/work && cp -a /src/. /tmp/work/
codegraph version > /out/version.txt 2>&1
codegraph init /tmp/work --yes > /out/log.txt 2>&1
codegraph status /tmp/work --json > /out/status.json 2>>/out/log.txt || true
cp /tmp/work/.codegraph/codegraph.db /out/
