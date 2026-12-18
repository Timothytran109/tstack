#!/bin/sh
# Tests hooks/pre-commit and hooks/pre-push in a throwaway repo. Usage: sh scripts/test-hooks.sh
unset ALLOW_MAIN SKIP_CLAIMS GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
hooks=$(cd "$(dirname "$0")/../hooks" && pwd) || exit 1
tmp=$(mktemp -d "${TMPDIR:-/tmp}/test-hooks.XXXXXXXXXX") || exit 1
cd "$tmp" || exit 1
fails=0

check() { # name, expected (pass|block), command...
  name=$1 want=$2; shift 2
  if "$@" >/dev/null 2>&1; then got=pass; else got=block; fi
  if [ "$got" = "$want" ]; then echo "ok    $name"; else echo "FAIL  $name (want $want, got $got)"; fails=$((fails+1)); fi
}
commit_hook() { sh "$hooks/pre-commit"; }
push_hook() { echo "refs/heads/x 1111 $1 2222" | sh "$hooks/pre-push"; }
staged() { # name, expected, file
  mkdir -p "$(dirname "$3")"; echo x > "$3"; git add -- "$3"
  check "$1" "$2" commit_hook
  git reset -q; rm -f -- "$3"
}

git init -q . && git symbolic-ref HEAD refs/heads/main
git config user.email test@example.com && git config user.name test
git config core.hooksPath /dev/null
mkdir -p .workflow other
echo 'T-1 | src/**' > .workflow/claims.md
echo data > other/keep.txt
git add -A && git commit -qm init

check "commit on main" block commit_hook
git checkout -qb feat/T-1
staged "file in claim"                   pass  src/a.txt
staged "nested file in claim"            pass  src/a/b/c.txt
staged "name with a space, in claim"     pass  "src/my file.txt"
staged "non-ASCII name, in claim"        pass  "src/café.txt"
staged "file outside claim"              block out.txt
staged "name with a space, outside"      block "other/my file.txt"
mkdir -p src && git mv other/keep.txt src/keep.txt
check "rename from outside into claim"   block commit_hook
git reset -q --hard
git checkout -qb feat/T-2
staged "task with no claim"              block src/a.txt

# Claims come from the committed file, never the working tree.
git checkout -q feat/T-1
echo 'T-1 | src/**, out.txt' > .workflow/claims.md
staged "unstaged claims edit grants nothing" block out.txt
git checkout -q -- .workflow/claims.md
echo 'T-1 | src/**, .workflow/claims.md' > .workflow/claims.md
git add .workflow/claims.md
check "staged claims edit on a task branch" block commit_hook
git reset -q --hard
rm .workflow/claims.md
staged "claims deleted from working tree, outside" block out.txt
staged "claims deleted from working tree, inside"  pass  src/a.txt
git checkout -q -- .workflow/claims.md
git rm -q .workflow/claims.md && git commit -qm "drop claims"
staged "no claims file in HEAD"          block src/a.txt
git reset -q --hard HEAD~1

# --check-range checks every commit on the branch, e.g. one made with --no-verify.
range_hook() { sh "$hooks/pre-commit" --check-range main; }
range_names() { sh "$hooks/pre-commit" --check-range main 2>&1 | grep -qF "$1"; }
mkdir -p src && echo x > src/ok.txt && git add src/ok.txt && git commit -qm ok
check "range check, clean branch"        pass  range_hook
echo x > out.txt && git add out.txt && git commit -qm "outside claim"
check "range check, commit outside claim" block range_hook
check "range check names the file"       pass  range_names out.txt
git reset -q --hard HEAD~1
echo 'T-1 | src/**, out.txt' > .workflow/claims.md && git add .workflow/claims.md && git commit -qm "edit claims"
check "range check, claims edited on branch" block range_hook
git reset -q --hard HEAD~1
git checkout -q main
check "range check off a task branch"    block range_hook

# Lint uses the staged command, even outside task branches.
git checkout -qb development feat/T-1
lint_config() {
  printf 'Commands: test `printf " · lint ignored "` · lint %s · build none\r\n' "$1" > AGENTS.md
  git -c core.autocrlf=false add AGENTS.md
}
hook_blocked_with() {
  if hook_output=$(commit_hook 2>&1); then return 1; fi
  for message do
    printf '%s\n' "$hook_output" | grep -qF -- "$message" || return 1
  done
}
skip_claims() ( export SKIP_CLAIMS=1; "$@"; )
lint_from_subdir() (
  cd .workflow && hook_output=$(commit_hook) && [ "$hook_output" = 'lint ran' ]
)
lint_config '`test -f .workflow/claims.md && echo lint ran`'
check "lint passes from repo root"       pass  lint_from_subdir
lint_config '`printf "lint found an error\n"; exit 1`'
printf 'Commands: lint none\n' > AGENTS.md
check "lint failure shows output and blocks" pass hook_blocked_with 'lint found an error' 'BLOCKED:'
check "claims override still runs lint"  pass skip_claims hook_blocked_with 'lint found an error'
lint_config '`workflow-test-missing-linter --check`'
check "missing lint tool is named"       pass hook_blocked_with "BLOCKED: lint tool 'workflow-test-missing-linter' is not installed."
lint_config none
printf 'Commands: lint `false`\n' > AGENTS.md
check "lint none skips unstaged command" pass commit_hook
git add AGENTS.md
check "lint as the first command blocks" pass hook_blocked_with 'BLOCKED: lint failed.'
lint_config '`<LINT_CMD>`'
lint_placeholder() {
  hook_output=$(commit_hook 2>&1) &&
    [ "$(printf '%s\n' "$hook_output" | grep -ci 'warning.*<LINT_CMD>')" = 1 ]
}
check "lint placeholder warns and skips" pass lint_placeholder

printf 'Commands: lint none\r\ndeps: custom.lock, config/*/deps list\r\n' > AGENTS.md
printf '%s\r\n' '| What | ID | Depends | Tier | Critical |' '|------|----|---------|------|----------|' \
  '| Parse A \| B | T-1 | | 2 | no |' > .workflow/TASKS.md
git -c core.autocrlf=false add AGENTS.md .workflow/TASKS.md
git commit -qm "add lint and task settings"
staged "dependency on a non-task branch" block "src/nested dir/requirements-dev.txt"
staged "root dependency on a non-task branch" block package.json
staged "custom dependency basename"      block src/custom.lock
staged "custom dependency at repo root"  block custom.lock
staged "custom dependency path glob"     block "config/test/deps list"
staged "custom path glob outside config" pass "src/test/deps list"
printf 'Commands: lint none\ndeps: \n' > AGENTS.md
staged "unstaged deps edit grants nothing" block src/custom.lock
git checkout -q -- AGENTS.md

git checkout -q feat/T-1
git merge -q --ff-only development
mkdir -p src && echo x > src/package.json && git add src/package.json
check "dependency on non-critical task" pass hook_blocked_with src/package.json 'Make T-1 a critical task'
sed 's/| no |/| yes |/' .workflow/TASKS.md > tasks.tmp && mv tasks.tmp .workflow/TASKS.md
git -c core.autocrlf=false add .workflow/TASKS.md
check "staged critical flag and claims override cannot grant permission" pass \
  skip_claims hook_blocked_with src/package.json 'Make T-1 a critical task'
git reset -q -- src/package.json && rm -f src/package.json
git commit -qm "mark T-1 critical"
staged "dependency on critical task"    pass src/package.json
sed 's/| yes |/| Yes |/' .workflow/TASKS.md > tasks.tmp && mv tasks.tmp .workflow/TASKS.md
git -c core.autocrlf=false add .workflow/TASKS.md && git commit -qm "capitalize T-1 critical flag"
staged "dependency on critical task with Yes" pass src/package.json
lint_config '`false`'
check "range check skips lint"          pass sh "$hooks/pre-commit" --check-range HEAD
git reset -q --hard

git checkout -qb merge-source development
mkdir -p src && echo x > src/go.mod && git add src/go.mod && git commit -qm "add dependency"
git checkout -q development
git merge -q --no-commit --no-ff merge-source
lint_config '`false`'
check "merge still runs lint"            block git -c core.hooksPath="$hooks" commit -qm "merge dependency"
git reset -q -- AGENTS.md && git checkout -q -- AGENTS.md
check "merge with dependency"           pass git -c core.hooksPath="$hooks" commit -qm "merge dependency"
git mv src/go.mod src/ordinary.txt
check "rename away from dependency"      block commit_hook
git reset -q --hard
git rm -q src/go.mod
check "delete dependency"                block commit_hook
git reset -q --hard

# Probe: a lint command may start with environment assignments.
lint_config '`CI=1 true`'
check "lint with an environment prefix runs" pass commit_hook
lint_config '`CI=1 _LINT_FLAGS="one two" workflow-test-missing-linter --check`'
check "missing lint tool after environment prefixes is named" pass \
  hook_blocked_with "BLOCKED: lint tool 'workflow-test-missing-linter' is not installed."
git reset -q --hard

check "pre-commit copies match"          pass cmp "$hooks/pre-commit" "$hooks/../.githooks/pre-commit"

check "push to main"                     block push_hook refs/heads/main
check "push to master"                   block push_hook refs/heads/master
check "push to a feature branch"         pass  push_hook refs/heads/feat/T-1
check "push to a branch named maintenance" pass push_hook refs/heads/maintenance

cd / && rm -rf "$tmp"
echo "$fails failed"
[ "$fails" = "0" ]
