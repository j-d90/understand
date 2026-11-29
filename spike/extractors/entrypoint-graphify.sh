#!/bin/sh
# Runs inside the container: /src is the repo (read-only), /out receives results.
set -eu
mkdir -p /tmp/work && cp -a /src/. /tmp/work/
graphify --version > /out/version.txt 2>&1 || true
cd /tmp/work
graphify extract . --code-only > /out/log.txt 2>&1
cp -r /tmp/work/graphify-out/. /out/
