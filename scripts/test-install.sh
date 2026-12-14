#!/bin/sh
# Tests install.sh in a throwaway HOME and repo. Usage: sh scripts/test-install.sh
root=$(cd "$(dirname "$0")/.." && pwd) || exit 1
install=$root/install.sh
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
  find "${2:-repo}" >paths && sort paths >"$1.files" &&
    git -C "${2:-repo}" config --local --list >"$1.config" &&
    git --no-optional-locks -C "${2:-repo}" status --porcelain >"$1.status"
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

# Safe update. A fixture project gets the current install, then the oldest committed version of
# each workflow-owned file, as if it had been installed long ago.
oldest() { git -C "$root" show "$(git -C "$root" log --format=%H -- "$1" | tail -n 1):$1"; }
quiet_commit() { git -C old add -A && git -C old -c core.hooksPath=/dev/null commit -qm "$1"; }
owned='AGENTS.md CLAUDE.md .workflow/claims.md .workflow/TASKS.md .workflow/HANDOFF.md docs/decisions.md'
old_project() {
  rm -rf old && git init -q --template= old &&
    git -C old config user.email test@example.com && git -C old config user.name test &&
    "$install" project old >/dev/null 2>&1 &&
    oldest templates/project/.workflow/LEAD.md >old/.workflow/LEAD.md &&
    oldest hooks/pre-commit >old/.githooks/pre-commit &&
    oldest hooks/pre-push >old/.githooks/pre-push &&
    echo 'T-7 | src/**' >>old/.workflow/claims.md && echo 'project note' >>old/AGENTS.md &&
    quiet_commit init &&
    (cd old && cksum $owned) >owned.before
}
owned_unchanged() { (cd old && cksum $owned) >owned.after && diff owned.before owned.after; }
same() { cmp -s "$1" "$2"; }

no_template_metadata() {
  metadata=$(find old -name .DS_Store -o -name '._*' -o -name Thumbs.db -o -name desktop.ini) &&
    [ -z "$metadata" ] && same old/.workflow/.example metadata-source/templates/project/.workflow/.example &&
    [ -f old/.githooks/pre-commit ]
}

project_and_update_skip_metadata() {
  mkdir -p metadata-source/templates && cp "$install" metadata-source/install.sh &&
    cp -R "$root/templates/project" metadata-source/templates/ &&
    ln -s "$root/hooks" metadata-source/hooks &&
    for dir in metadata-source/templates/project metadata-source/templates/project/.workflow; do
      touch "$dir/.DS_Store" "$dir/._x" "$dir/Thumbs.db" "$dir/desktop.ini" || return 1
    done &&
    printf 'normal dotfile\n' >metadata-source/templates/project/.workflow/.example &&
    git init -q --template= old && git -C old config user.email test@example.com &&
    git -C old config user.name test && metadata-source/install.sh project old >install.out 2>&1 &&
    no_template_metadata && rm old/.workflow/.example && quiet_commit installed &&
    metadata-source/install.sh update old >update.out 2>&1 && no_template_metadata
}

update_replaces_old_files() {
  old_project && ! same old/.workflow/LEAD.md "$root/templates/project/.workflow/LEAD.md" &&
    "$install" update old >update.out 2>&1 &&
    same old/.workflow/LEAD.md "$root/templates/project/.workflow/LEAD.md" &&
    same old/.githooks/pre-commit "$root/hooks/pre-commit" &&
    same old/.githooks/pre-push "$root/hooks/pre-push" && owned_unchanged
}

update_keeps_edited() { # file in the project, template it comes from
  old_project && echo '# my local rule' >>"old/$1" && quiet_commit edit && cp "old/$1" edited &&
    { "$install" update old >update.out 2>&1; [ $? -eq 3 ]; } &&
    same "old/$1" edited && same "old/$1.new" "$root/$2" && grep -qF "$1" update.out
}

update_dry_run() {
  old_project && snapshot before old && "$install" update old --dry-run >dry.out 2>&1 &&
    grep -qxF 'Dry run: nothing was changed.' dry.out && snapshot after old &&
    diff before.files after.files && diff before.config after.config && diff before.status after.status
}

update_twice() {
  old_project && "$install" update old >/dev/null 2>&1 && quiet_commit update &&
    "$install" update old >update.out 2>&1 && grep -q 'up to date' update.out &&
    ! grep -qE '^  (replaced|added|would|backing up)' update.out && [ -z "$(git -C old status --porcelain)" ]
}

update_refuses_uncommitted() {
  old_project && echo '# draft' >>"old/$1" && cp "old/$1" draft &&
    { "$install" update old >update.out 2>&1; [ $? -eq 2 ]; } &&
    same "old/$1" draft && ! same old/.githooks/pre-commit "$root/hooks/pre-commit"
}

update_migrates_log() {
  header=$(head -n 1 "$root/templates/project/.workflow/log.csv") && short=${header%,*} &&
    n=$(echo "$short" | awk -F, '{print NF}') &&
    old_project && { echo "$short"; for v in a b c; do
      awk -v n="$n" -v v="$v" 'BEGIN { for (i = 1; i <= n; i++) printf "%s%s%d", (i > 1 ? "," : ""), v, i; print "" }'
    done; } >old/.workflow/log.csv &&
    cp old/.workflow/log.csv log.before && quiet_commit log &&
    "$install" update old >update.out 2>&1 &&
    [ "$(head -n 1 old/.workflow/log.csv)" = "$header" ] &&
    tail -n +2 log.before | sed 's/$/,/' >rows.expected && tail -n +2 old/.workflow/log.csv >rows.after &&
    diff rows.expected rows.after && ls old/.workflow/log.csv.bak.* >/dev/null 2>&1
}

update_migrates_runs() {
  runs=old/.workflow/runs.csv
  short=date,task_id,role,agent,attempt,minutes,tokens,result
  header=$(head -n 1 "$root/templates/project/.workflow/runs.csv") &&
    first='2026-12-01,T-1,builder,codex,1,2,300,"done, reviewed"' &&
    second=2026-12-02,T-2,reviewer,claude,1,1,200,done &&
    third=2026-12-03,T-3,lead,codex,1,3,400,done &&
    commas=,,,,,,,,,,,,, && old_project &&
    printf '%s\r%s\r\n%s\n%s' "$short" "$first" "$second" "$third" >"$runs" &&
    printf '%s\r%s\r\n%s\n%s' "$header" "$first$commas" "$second$commas" "$third$commas" >runs.expected &&
    cp "$runs" runs.before && quiet_commit runs &&
    dry_run update old && grep -q '^  would add columns .* to \.workflow/runs\.csv$' dry.out &&
    same "$runs" runs.before && ! ls "$runs".bak.* >/dev/null 2>&1 &&
    "$install" update old >update.out 2>&1 && same "$runs" runs.expected &&
    set -- "$runs".bak.* && [ "$#" -eq 1 ] && same "$1" runs.before
}

update_migrates_unterminated_runs_header() {
  runs=old/.workflow/runs.csv
  old_project && printf '%s' 'date,task_id,role,agent,attempt,minutes,tokens,result' >"$runs" &&
    quiet_commit runs && "$install" update old >update.out 2>&1 &&
    same "$runs" "$root/templates/project/.workflow/runs.csv"
}

update_keeps_incompatible_runs() {
  old_project && printf 'task_id,date\nT-1,2026-12-01\n' >old/.workflow/runs.csv &&
    cp old/.workflow/runs.csv runs.before && quiet_commit runs &&
    { "$install" update old >update.out 2>&1; [ $? -eq 3 ]; } &&
    grep -qxF 'Merge by hand:' update.out && grep -qxF '  .workflow/runs.csv' update.out &&
    same old/.workflow/runs.csv runs.before
}

# Templates stay in step with the workflow.
lead_scripts_exist() {
  grep -oh 'Multiagent-workflow/scripts/[A-Za-z0-9_.-]*' "$root/templates/project/.workflow/LEAD.md" \
    "$root"/procedures/*.md | sed 's|^Multiagent-workflow/||' | sort -u >lead.scripts && [ -s lead.scripts ] &&
    while IFS= read -r f; do [ -f "$root/$f" ] || { echo "missing $f"; return 1; }; done <lead.scripts
}

lead_procedures_exist() {
  grep -q 'Multiagent-workflow/procedures/' "$root/templates/project/.workflow/LEAD.md" &&
    grep -o '`[a-z-]*\.md`' "$root/templates/project/.workflow/LEAD.md" | tr -d '`' | sort -u >lead.docs &&
    while IFS= read -r f; do
      case "$f" in AGENTS.md|HANDOFF.md|TASKS.md|LEAD.md|decisions.md|handoffs.md|tasks.md) continue ;; esac
      [ -f "$root/procedures/$f" ] || { echo "missing procedures/$f"; return 1; }
    done <lead.docs
}

update_adds_new_template_files() {
  old_project && rm old/.workflow/runs.csv old/project-log/handoffs.md old/project-log/tasks.md &&
    quiet_commit "older install" &&
    echo 'kept,row' >>old/.workflow/TASKS.md && quiet_commit tasks && cp old/.workflow/TASKS.md tasks.before &&
    "$install" update old >update.out 2>&1 &&
    same old/.workflow/runs.csv "$root/templates/project/.workflow/runs.csv" &&
    same old/project-log/handoffs.md "$root/templates/project/project-log/handoffs.md" &&
    same old/project-log/tasks.md "$root/templates/project/project-log/tasks.md" &&
    same old/.workflow/TASKS.md tasks.before
}

update_keeps_legacy_tasks_for_manual_migration() {
  old_project && cat >old/.workflow/TASKS.md <<'EOF' &&
| ID | What | Owner | Folders | Zone | Done when |
|----|------|-------|---------|------|-----------|
| T-7 | Add a source file | lead | src/ | none | Tests pass |
EOF
    quiet_commit 'legacy task table' && cp old/.workflow/TASKS.md legacy.tasks &&
    "$install" update old >update.out 2>&1 && same old/.workflow/TASKS.md legacy.tasks &&
    { (cd old && python3 "$root/scripts/plan.py" --json) >plan.out 2>plan.err; [ $? -eq 2 ]; } &&
    grep -qF 'TASKS.md has no Depends column' plan.err &&
    sed -e 's/| What |/| What | Depends | Tier | Critical |/' \
        -e 's/|------|-------|/|------|---------|------|----------|-------|/' \
        -e 's/| Add a source file |/| Add a source file | | 2 | no |/' \
        legacy.tasks >old/.workflow/TASKS.md &&
    (cd old && python3 "$root/scripts/plan.py" --json) >plan.out &&
    grep -qF '"waves": [["T-7"]]' plan.out
}

check 'global dry run leaves HOME empty' global_dry_run
check 'project dry run leaves repo unchanged' project_dry_run
check 'project dry run reports the .gitattributes addition once' project_dry_run_reports_attributes_once
check 'project and update skip metadata and copy normal dotfiles' project_and_update_skip_metadata
check 'global dry run reports installed files up to date' repeat_global
check 'every workflow script named in template LEAD.md or a procedure exists' lead_scripts_exist
check 'every procedure named in template LEAD.md exists' lead_procedures_exist
check 'update replaces unedited old files and keeps project files' update_replaces_old_files
check 'update keeps an edited LEAD.md and writes LEAD.md.new' update_keeps_edited .workflow/LEAD.md templates/project/.workflow/LEAD.md
check 'update keeps an edited hook and writes .new' update_keeps_edited .githooks/pre-commit hooks/pre-commit
check 'update dry run leaves the project unchanged' update_dry_run
check 'second update reports everything up to date' update_twice
check 'update refuses uncommitted changes to managed files' update_refuses_uncommitted .workflow/LEAD.md
check 'update refuses uncommitted changes to runs.csv' update_refuses_uncommitted .workflow/runs.csv
check 'update adds new log columns and keeps rows' update_migrates_log
check 'update migrates runs with quoting, line endings, and backup intact after a dry run' update_migrates_runs
check 'update terminates a header-only runs.csv with a newline' update_migrates_unterminated_runs_header
check 'update keeps incompatible runs for manual migration' update_keeps_incompatible_runs
check 'update adds new template files and keeps existing ones' update_adds_new_template_files
check 'update keeps legacy task rows for manual planner migration' update_keeps_legacy_tasks_for_manual_migration
echo "$fails failed"
[ "$fails" -eq 0 ] || exit 1
