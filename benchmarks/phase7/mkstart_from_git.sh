#!/bin/sh
# usage: mkstart_from_git.sh <src-git-dir> <commit> <dest-dir>
# Exports the tree of <commit> (tracked files only) into a fresh one-commit repo with no remote.
set -eu
src=$1; rev=$2; dest=$3
rm -rf "$dest"; mkdir -p "$dest"
git -C "$src" archive --format=tar "$rev" | tar -x -C "$dest"
cd "$dest"
git -c init.templateDir= init -q -b main
git -c core.excludesFile=/dev/null add -A -f .
GIT_AUTHOR_DATE=2026-01-01T00:00:00Z GIT_COMMITTER_DATE=2026-01-01T00:00:00Z \
  git -c user.name=bench -c user.email=bench@local commit -q -m "start state" --no-gpg-sign
git rev-parse 'HEAD^{tree}'
