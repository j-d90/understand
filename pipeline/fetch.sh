#!/bin/sh
# Shallow-clone $URL at $SHA into /repos/$REPO. Cloning runs no repo code.
set -eu
dir="/repos/$REPO"
if [ -d "$dir/.git" ] && [ "$(git -C "$dir" rev-parse HEAD)" = "$SHA" ]; then exit 0; fi
rm -rf "$dir"
git init -q "$dir"
git -C "$dir" fetch -q --depth 1 "$URL" "$SHA"
git -C "$dir" -c advice.detachedHead=false checkout -q FETCH_HEAD
chmod -R a+rX "$dir"
