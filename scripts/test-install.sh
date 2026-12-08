#!/bin/sh
# Tests install.sh in a throwaway HOME and repo. Usage: sh scripts/test-install.sh
install=$(cd "$(dirname "$0")/.." && pwd)/install.sh || exit 1
tmp=$(mktemp -d "${TMPDIR:-/tmp}/test-install.XXXXXXXXXX") || exit 1
case $tmp in /*) ;; *) tmp=$PWD/$tmp ;; esac
trap 'cd / && rm -rf "$tmp"' 0
trap 'exit 1' HUP INT TERM
cd "$tmp" || exit 1
HOME=$PWD/home
TMPDIR=$PWD
GIT_CONFIG_NOSYSTEM=1
export HOME TMPDIR GIT_CONFIG_NOSYSTEM
unset XDG_CONFIG_HOME GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR
unset GIT_CONFIG GIT_CONFIG_GLOBAL GIT_CONFIG_COUNT GIT_CONFIG_PARAMETERS
mkdir "$HOME" && git init -q --template= repo || exit 1
fails=0

check() {
  name=$1; shift
  if "$@"; then
    echo "ok    $name"
  else
    echo "FAIL  $name"
    fails=$((fails+1))
  fi
}

dry_run() {
  "$install" "$@" --dry-run >dry.out 2>&1 &&
    grep -qxF 'Dry run: nothing was changed.' dry.out &&
    ! grep -qE '^  (installed|added|rendered|backing up) ' dry.out
}

global_dry_run() {
  dry_run global && entries=$(find "$HOME") && [ "$entries" = "$HOME" ]
}

snapshot() {
  find repo >paths && sort paths >"$1.files" &&
    git -C repo config --local --list >"$1.config" &&
    git -C repo status --porcelain >"$1.status"
}

project_dry_run() {
  snapshot before && dry_run project repo && snapshot after &&
    diff before.files after.files && diff before.config after.config &&
    diff before.status after.status
}

project_dry_run_reports_attributes_once() {
  dry_run project repo &&
    [ "$(grep -cFx "  would add '.githooks/* text eol=lf' to repo/.gitattributes" dry.out)" -eq 1 ] &&
    ! grep -qF "[dry-run] add '" dry.out
}

repeat_global() {
  "$install" global >install.out 2>&1 && dry_run global &&
    grep -q '^  up to date ' dry.out && ! grep -q '^  would ' dry.out
}

check 'global dry run leaves HOME empty' global_dry_run
check 'project dry run leaves repo unchanged' project_dry_run
check 'project dry run reports the .gitattributes addition once' project_dry_run_reports_attributes_once
check 'global dry run reports installed files up to date' repeat_global
echo "$fails failed"
[ "$fails" -eq 0 ] || exit 1
