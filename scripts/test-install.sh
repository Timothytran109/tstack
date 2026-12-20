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

global_dry_run() (
  install=$global_install
  dry_run global && entries=$(find "$HOME") && [ "$entries" = "$HOME" ]
)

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

global_install=$PWD/global-source/install.sh
retired_agents='.claude/agents/software-engineer.md .claude/agents/data-engineer.md .claude/agents/rescuer.md
 .codex/agents/software-engineer.toml .codex/agents/data-engineer.toml .codex/agents/rescuer.toml
 .copilot/agents/estimator.agent.md .copilot/agents/explainer.agent.md'
current_agents='.claude/agents/builder.md .claude/agents/researcher.md .claude/agents/reviewer.md
 .codex/agents/builder.toml .codex/agents/researcher.toml .codex/agents/reviewer.toml'
skills='.claude/skills/spec .claude/skills/probe .agents/skills/spec .agents/skills/probe'

agent_fixtures() {
  mkdir -p global-source/agents/claude global-source/agents/codex global-source/agents/copilot \
    global-source/agents/retired global-source/config &&
    cp "$install" "$global_install" &&
    cp "$root/config/codex-tstack.rules" "$root/config/codex-tstack-lead.toml" global-source/config/ &&
    echo 'CODEX_MODEL=fixture-model' >global-source/config/models.env &&
    for entry in $current_agents $retired_agents; do
      provider=${entry%%/*}
      file=global-source/agents/${provider#.}/${entry##*/}
      case $file in
        *.toml) echo 'model = "@@CODEX_MODEL@@"' >"$file" || return 1 ;;
        *) echo "fixture ${entry##*/}" >"$file" || return 1 ;;
      esac
    done &&
    touch global-source/agents/claude/ignored.toml global-source/agents/codex/ignored.md \
      global-source/agents/copilot/ignored.md global-source/agents/retired/hidden.md
}

skill_fixtures() {
  mkdir -p global-source/skills/spec/references global-source/skills/probe global-source/skills/ignored &&
    echo 'fixture spec' >global-source/skills/spec/SKILL.md &&
    echo 'spec reference' >global-source/skills/spec/references/example.md &&
    echo 'fixture probe' >global-source/skills/probe/SKILL.md
}

global_without_skills() (
  export HOME=$PWD/no-skills-home
  mkdir "$HOME" && "$global_install" global >install.out 2>&1 &&
    [ -f "$HOME/.claude/agents/builder.md" ] && [ ! -e "$HOME/.copilot" ] &&
    [ ! -e "$HOME/.claude/skills" ] && [ ! -e "$HOME/.agents" ]
)

seed_global_home() {
  mkdir -p "$HOME/.claude/agents" "$HOME/.codex/agents" "$HOME/.copilot/agents" "$HOME/.claude/skills/spec" &&
    echo 'local skill' >"$HOME/.claude/skills/spec/SKILL.md" &&
    echo 'local agent' >"$HOME/.claude/agents/local.md" &&
    echo 'local Copilot agent' >"$HOME/.copilot/agents/local.agent.md" &&
    for entry in $retired_agents; do
      echo "previous $entry" >"$HOME/$entry" || return 1
    done
}

global_dry_run_existing() (
  export HOME=$PWD/dry-home
  install=$global_install
  seed_global_home && cp -R "$HOME" dry-home-before && dry_run global --copy &&
    diff -r dry-home-before "$HOME" &&
    grep -qxF "  would back up existing $HOME/.claude/skills/spec" dry.out &&
    for entry in $retired_agents; do
      grep -qxF "  would back up retired $HOME/$entry" dry.out || return 1
    done
)

global_dry_run_after_install() (
  export HOME=$PWD/$1-home
  shift
  install=$global_install
  mkdir "$HOME" && "$install" global "$@" >install.out 2>&1 &&
    dry_run global "$@" && ! grep -q '^  would ' dry.out || return 1
  for entry in $skills $current_agents; do
    grep -qxF "  up to date $HOME/$entry" dry.out || return 1
  done
)

global_installs_permissions() (
  export HOME=$PWD/permissions-home
  mkdir -p "$HOME/.codex/rules" &&
    printf 'sandbox_mode = "read-only"\n' >"$HOME/.codex/config.toml" &&
    printf '# local rules\n' >"$HOME/.codex/rules/local.rules" &&
    cp -R "$HOME" permissions-before &&
    dry_run global --copy &&
    diff -r permissions-before "$HOME" &&
    grep -qF "$HOME/.codex/rules/tstack.rules" dry.out &&
    grep -qF "$HOME/.codex/tstack-lead.config.toml" dry.out &&
    "$install" global --copy >install.out 2>&1 &&
    test -s "$HOME/.codex/rules/tstack.rules" &&
    test -s "$HOME/.codex/tstack-lead.config.toml" &&
    cmp permissions-before/.codex/config.toml "$HOME/.codex/config.toml" &&
    cmp permissions-before/.codex/rules/local.rules "$HOME/.codex/rules/local.rules" &&
    python=python3 &&
    { command -v "$python" >/dev/null || python=python; } &&
    "$python" "$root/scripts/test-permissions.py" "$HOME/.codex" &&
    cp -R "$HOME" permissions-installed &&
    "$install" global --copy >repeat.out 2>&1 &&
    diff -r permissions-installed "$HOME" &&
    printf '# locally edited profile\n' >"$HOME/.codex/tstack-lead.config.toml" &&
    cp -R "$HOME" permissions-edited &&
    ! "$install" global --copy >conflict.out 2>&1 &&
    grep -qF "Cannot install over $HOME/.codex/tstack-lead.config.toml" conflict.out &&
    diff -r permissions-edited "$HOME"
)

global_installs_and_retires() (
  export HOME=$PWD/live-home
  seed_global_home && "$global_install" global >install.out 2>&1 || return 1
  for entry in $skills; do
    src=$PWD/global-source/skills/${entry##*/}
    diff -r "$src" "$HOME/$entry" || return 1
    case $(uname -s) in
      MINGW*|MSYS*|CYGWIN*) [ ! -L "$HOME/$entry" ] || return 1 ;;
      *) [ "$(readlink "$HOME/$entry")" = "$src" ] || return 1 ;;
    esac
  done
  for entry in $current_agents; do
    case $entry in
      *.toml) grep -qxF 'model = "fixture-model"' "$HOME/$entry" || return 1 ;;
      *) grep -qxF "fixture ${entry##*/}" "$HOME/$entry" || return 1 ;;
    esac
  done
  for entry in $retired_agents; do
    [ ! -e "$HOME/$entry" ] && [ ! -L "$HOME/$entry" ] &&
      grep -qxF "  backing up retired $HOME/$entry" install.out &&
      set -- "$HOME/$entry".bak.* && [ "$#" -eq 1 ] &&
      grep -qxF "previous $entry" "$1" || return 1
  done
  set -- "$HOME/.claude/skills/spec".bak.*
  [ "$#" -eq 1 ] && grep -qxF 'local skill' "$1/SKILL.md" &&
    grep -qxF 'local agent' "$HOME/.claude/agents/local.md" &&
    grep -qxF 'local Copilot agent' "$HOME/.copilot/agents/local.agent.md" &&
    [ -z "$(find "$HOME" \( -name 'ignored*' -o -name hidden.md \))" ] &&
    "$global_install" global >repeat.out 2>&1 &&
    ! grep -qE '^  (installed|rendered|backing up) ' repeat.out || return 1
  for entry in $skills $current_agents; do
    grep -qxF "  up to date $HOME/$entry" repeat.out || return 1
  done
)

global_copies_skills() (
  export HOME=$PWD/$1-home
  shift
  mkdir "$HOME" && "$global_install" global "$@" >install.out 2>&1 || return 1
  for entry in $skills; do
    [ ! -L "$HOME/$entry" ] && diff -r "global-source/skills/${entry##*/}" "$HOME/$entry" || return 1
  done
  "$global_install" global "$@" >repeat.out 2>&1 || return 1
  for entry in $skills; do
    grep -qxF "  up to date $HOME/$entry" repeat.out || return 1
  done
  copy=$HOME/.claude/skills/spec
  echo 'local reference' >"$copy/references/example.md" &&
    "$global_install" global "$@" >install.out 2>&1 &&
    diff -r global-source/skills/spec "$copy" &&
    set -- "$copy".bak.* && [ "$#" -eq 1 ] &&
    grep -qxF 'local reference' "$1/references/example.md"
)

global_git_bash() (
  mkdir fake-bin && printf '#!/bin/sh\necho MINGW64_NT\n' >fake-bin/uname && chmod +x fake-bin/uname &&
    PATH=$PWD/fake-bin:$PATH global_copies_skills windows
)

global_preserves_older_backups() (
  export HOME=$PWD/collision-home
  mkdir -p date-bin && printf '#!/bin/sh\necho 20261214123456\n' >date-bin/date && chmod +x date-bin/date &&
    export PATH=$PWD/date-bin:$PATH && seed_global_home || return 1
  skill=$HOME/.claude/skills/spec
  retired=$HOME/.copilot/agents/estimator.agent.md
  prior=.bak.20261214123456
  mkdir "$skill$prior" &&
    echo 'older skill' >"$skill$prior/SKILL.md" && echo 'older agent' >"$retired$prior" &&
    "$global_install" global --copy >install.out 2>&1 &&
    grep -qxF 'older skill' "$skill$prior/SKILL.md" &&
    grep -qxF 'local skill' "$skill$prior.1/SKILL.md" &&
    grep -qxF 'older agent' "$retired$prior" &&
    grep -qxF 'previous .copilot/agents/estimator.agent.md' "$retired$prior.1" &&
    [ ! -e "$retired" ] && diff -r global-source/skills/spec "$skill"
)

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
  grep -oh 'tstack/scripts/[A-Za-z0-9_.-]*' "$root/templates/project/.workflow/LEAD.md" \
    "$root"/procedures/*.md "$root"/procedures/playbooks/*.md |
    sed 's|^tstack/||' | sort -u >lead.scripts && [ -s lead.scripts ] &&
    while IFS= read -r f; do [ -f "$root/$f" ] || { echo "missing $f"; return 1; }; done <lead.scripts
}

lead_procedures_exist() {
  grep -q 'tstack/procedures/' "$root/templates/project/.workflow/LEAD.md" &&
    grep -oE 'tstack/procedures/[a-z/-]+\.md|`[a-z-]*\.md`' "$root/templates/project/.workflow/LEAD.md" |
    sed -e 's|^tstack/||' -e 's/`//g' | sort -u >lead.docs &&
    while IFS= read -r f; do
      case "$f" in
        AGENTS.md|HANDOFF.md|TASKS.md|LEAD.md|decisions.md|handoffs.md|tasks.md) continue ;;
        procedures/*) [ -f "$root/$f" ] || { echo "missing $f"; return 1; }; continue ;;
      esac
      [ -f "$root/procedures/$f" ] || [ -f "$root/procedures/playbooks/$f" ] ||
        { echo "missing procedures/$f or procedures/playbooks/$f"; return 1; }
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

agent_fixtures || exit 1
check 'global install works without a skills folder and installs no Copilot agents' global_without_skills
skill_fixtures || exit 1
check 'global dry run leaves HOME empty' global_dry_run
check 'global dry run preserves existing skills and retired agents' global_dry_run_existing
check 'global dry run reports installed agents and skills up to date' global_dry_run_after_install dry-symlink
check 'global --copy dry run reports installed agents and skills up to date' global_dry_run_after_install dry-copy --copy
check 'global installs Codex permissions without changing user config or rules' global_installs_permissions
check 'global installs current agents and skills, backs up retired agents, and preserves local agents' global_installs_and_retires
check 'global --copy copies complete skills and reports up to date on rerun' global_copies_skills copy --copy
check 'global copies skills automatically on Git Bash' global_git_bash
check 'global preserves older backups with the same timestamp' global_preserves_older_backups
check 'project dry run leaves repo unchanged' project_dry_run
check 'project dry run reports the .gitattributes addition once' project_dry_run_reports_attributes_once
check 'project and update skip metadata and copy normal dotfiles' project_and_update_skip_metadata
check 'every workflow script named in template LEAD.md or a procedure exists' lead_scripts_exist
check 'every procedure and playbook named in template LEAD.md exists' lead_procedures_exist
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
