#!/bin/sh
# Tests hooks/pre-commit and hooks/pre-push in a throwaway repo. Usage: sh scripts/test-hooks.sh
unset ALLOW_MAIN SKIP_CLAIMS GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
hooks=$(cd "$(dirname "$0")/../hooks" && pwd) || exit 1
tmp=$(mktemp -d) || exit 1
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
git checkout -q feat/T-1

check "push to main"                     block push_hook refs/heads/main
check "push to master"                   block push_hook refs/heads/master
check "push to a feature branch"         pass  push_hook refs/heads/feat/T-1
check "push to a branch named maintenance" pass push_hook refs/heads/maintenance

cd / && rm -rf "$tmp"
echo "$fails failed"
[ "$fails" = "0" ]
