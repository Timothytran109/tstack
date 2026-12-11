#!/bin/sh
# usage: mkstart_from_tar.sh <tarfile> <dest-dir>
# Unpacks a tar of the start tree into a fresh one-commit repo with no remote and no history.
set -eu
tarf=$1; dest=$2
rm -rf "$dest"; mkdir -p "$dest"
tar -x -f "$tarf" -C "$dest"
cd "$dest"
rm -rf .git
git -c init.templateDir= init -q -b main
git -c core.excludesFile=/dev/null add -A -f .
GIT_AUTHOR_DATE=2026-01-01T00:00:00Z GIT_COMMITTER_DATE=2026-01-01T00:00:00Z \
  git -c user.name=bench -c user.email=bench@local commit -q -m "start state" --no-gpg-sign
git rev-parse 'HEAD^{tree}'
