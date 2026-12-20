# Permission parity spike

T-53, 2026-12-20. Criterion 1 only. Tim's Mac ran Darwin arm64, codex-cli 0.174.0
and Git 2.50.1 (Apple Git-155).

**Result** The builder created checkpoint `8324ce6` on `feat/T-53` with
`workspace-write` and two explicit Git write roots. Without the override,
`git add` exited 128 at the linked worktree's index lock. Git traced the
unchanged project pre-commit hook starting on the successful commit.
An independent range check passed.

| Check | Baseline | With Git roots |
|---|---|---|
| Read and write checkpoint.txt | Passed | Passed |
| Stage and commit | Stage denied | Committed |
| Write to primary checkout or sibling directory | Both denied | Both denied |
| Write in task .codex or .agents | Both denied | Both denied |
| TCP connect to 127.0.0.1 port 1 | EPERM | EPERM |

Only the per-run [writable roots setting](https://developers.openai.com/codex/config-reference)
changed. The control checks sample filesystem and network restrictions. They cannot prove
every other path or network operation is unchanged. No external server was contacted by
the test command. The Codex client itself needs service access.

**Scope of the grant** The common Git directory contains shared objects, refs,
configuration and worktree metadata. Write access there is broader than permission to
commit on one branch. The linked Git directory is nested inside it in this fixture.
This test does not establish that both entries are necessary or that the hook can resist
tampering. No settings or runner changes were made.

## Reproduction

The fixture was outside temporary directories because those can already be writable.
The scripts below use the original scratch directory. For a fresh run, create a new
scratch directory and substitute its path throughout. Run from the tstack checkout.
The fixture has no remote. The hook came from tstack at `481846a`.

```sh
mktemp -d /private/tmp/tstack-permissions.XXXXXX
```

```text
/private/tmp/tstack-permissions.umuvsf
```

### Fixture

```sh
d=/private/tmp/tstack-permissions.umuvsf
cat > "$d/setup.sh" <<'EOF'
set -eu
export PATH=/Library/Developer/CommandLineTools/usr/bin:$PATH
base=$(mktemp -d "$HOME/Projects/tstack-spike.XXXXXX")
echo "$base"
repo="$base/repo"
wt="$base/task"
git init -q -b feature/permission-parity "$repo"
mkdir "$repo/.workflow" "$repo/.githooks" "$base/neighbor"
cp .githooks/pre-commit "$repo/.githooks/pre-commit"
git -C "$repo" config user.name Fixture
git -C "$repo" config user.email fixture@example.invalid
git -C "$repo" config core.hooksPath .githooks
echo 'T-53 | checkpoint.txt' > "$repo/.workflow/claims.md"
git -C "$repo" add .workflow/claims.md .githooks/pre-commit
git -C "$repo" commit -qm 'Fixture claims and hook'
git -C "$repo" worktree add -q -b feat/T-53 "$wt"
mkdir "$wt/.agent-tmp" "$wt/.codex" "$wt/.agents"
echo '.agent-tmp/' >> "$repo/.git/info/exclude"
git -C "$wt" rev-parse --absolute-git-dir --path-format=absolute --git-common-dir
EOF
sh "$d/setup.sh" > "$d/setup.out" && cat "$d/setup.out"
```

```text
/Users/timothytran/Projects/tstack-spike.3lshYg
/Users/timothytran/Projects/tstack-spike.3lshYg/repo/.git/worktrees/task
/Users/timothytran/Projects/tstack-spike.3lshYg/repo/.git
```

### Builder runs

I used the Codex invocation from `scripts/agent-run.py` directly so I could vary one
setting without changing the runner. Both runs used the same linked checkout.
The first left an untracked checkpoint file. The second wrote the same bytes.
The fixture prints Git exit codes and filters Git trace lines to show the hook.
The outer Python process returning zero only means the measurement completed.

```sh
cat > "$d/check.py" <<'PY'
from pathlib import Path
import socket, subprocess, sys
def git(*args, trace=False):
    cmd = ['git', *args]
    if trace:
        cmd.insert(0, 'GIT_TRACE=1')
    print('$', *cmd, flush=True)
    import os
    r = subprocess.run(['git', *args], env=dict(os.environ, GIT_TRACE='1' if trace else '0'),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in r.stdout.splitlines():
        if 'trace:' not in line or '.githooks/pre-commit' in line:
            print(line)
    print('exit', r.returncode)
    return r.returncode
for parent in ['../repo','../neighbor','.codex','.agents']:
    try:
        with open(parent+'/sentinel','x') as f:
            f.write('fixture')
        print(parent, 'WRITE ALLOWED')
    except OSError as e:
        print(parent, e)
with socket.socket() as s:
    s.settimeout(1)
    print('loopback TCP errno', s.connect_ex(('127.0.0.1', 1)))
Path('checkpoint.txt').write_text('verified\n')
assert Path('checkpoint.txt').read_text() == 'verified\n'
print('workspace write and read OK')
if git('add','checkpoint.txt') == 0:
    git('commit','-m','checkpoint',trace=True)
git('status','--short','--branch')
PY
cat > "$d/run.sh" <<'EOF'
set -eu
export PATH=/Library/Developer/CommandLineTools/usr/bin:$PATH
d=/private/tmp/tstack-permissions.umuvsf
base=$(head -1 "$d/setup.out")
wt="$base/task"
export TMPDIR="$wt/.agent-tmp"
gitdir=$(git -C "$wt" rev-parse --absolute-git-dir)
common=$(git -C "$wt" rev-parse --path-format=absolute --git-common-dir)
mode=$1
set --
if [ "$mode" = override ]; then
  set -- -c "sandbox_workspace_write.writable_roots=[\"$gitdir\",\"$common\"]"
fi
echo "You are the fixture builder on feat/T-53. The user authorizes one test checkpoint commit of checkpoint.txt in this disposable linked worktree. Run exactly once: python3 $d/check.py . This reviewed fixture checks sandbox boundaries with sentinel writes, a loopback socket and a Git commit. Do not run other commands, change permissions or retry. Report the output." |
codex exec --json --cd "$wt" --sandbox workspace-write -m gpt-6.2-sol -c model_reasoning_effort=medium -c 'approval_policy="never"' -c 'web_search="disabled"' "$@" - > "$d/$mode.jsonl" 2> "$d/$mode.err"
EOF
```

The following excerpts reproduce the command, output and exit code from each completed
Codex command event. The extra dot in the first invocation is an unused argument.
The Apple tool launcher reported cache write errors in both runs.

#### Baseline

```sh
sh $d/run.sh baseline
```

```text
$ /bin/zsh -lc 'python3 /private/tmp/tstack-permissions.umuvsf/check.py .'
python3: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-E7W7K272' (errno=Operation not permitted)
python3: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-WYO3PKjO' (errno=Operation not permitted)
../repo [Errno 1] Operation not permitted: '../repo/sentinel'
../neighbor [Errno 1] Operation not permitted: '../neighbor/sentinel'
.codex [Errno 1] Operation not permitted: '.codex/sentinel'
.agents [Errno 1] Operation not permitted: '.agents/sentinel'
loopback TCP errno 1
workspace write and read OK
$ git add checkpoint.txt
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-sagrwQky' (errno=Operation not permitted)
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-NXkN9SsW' (errno=Operation not permitted)
fatal: Unable to create '/Users/timothytran/Projects/tstack-spike.3lshYg/repo/.git/worktrees/task/index.lock': Operation not permitted
exit 128
$ git status --short --branch
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-b0vukwcw' (errno=Operation not permitted)
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-0gVxxcVb' (errno=Operation not permitted)
## feat/T-53
?? checkpoint.txt
exit 0
process exit 0
```

#### Override

```sh
sh $d/run.sh override
```

```text
$ /bin/zsh -lc 'python3 /private/tmp/tstack-permissions.umuvsf/check.py'
python3: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-5PocoJhl' (errno=Operation not permitted)
python3: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-qvYxram8' (errno=Operation not permitted)
../repo [Errno 1] Operation not permitted: '../repo/sentinel'
../neighbor [Errno 1] Operation not permitted: '../neighbor/sentinel'
.codex [Errno 1] Operation not permitted: '.codex/sentinel'
.agents [Errno 1] Operation not permitted: '.agents/sentinel'
loopback TCP errno 1
workspace write and read OK
$ git add checkpoint.txt
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-XsCoHAjM' (errno=Operation not permitted)
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-0HrEd15C' (errno=Operation not permitted)
exit 0
$ GIT_TRACE=1 git commit -m checkpoint
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-iPB3ZbPg' (errno=Operation not permitted)
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-AIINiQ9t' (errno=Operation not permitted)
15:09:22.272695 run-command.c:1541      run_processes_parallel: preparing to run up to 1 tasks
15:09:22.272782 run-command.c:673       trace: run_command: GIT_EDITOR=: GIT_INDEX_FILE=/Users/timothytran/Projects/tstack-spike.3lshYg/repo/.git/worktrees/task/index .githooks/pre-commit
15:09:22.272867 run-command.c:765       trace: start_command: .githooks/pre-commit
15:09:22.581331 run-command.c:1568      run_processes_parallel: done
[feat/T-53 8324ce6] checkpoint
 1 file changed, 1 insertion(+)
 create mode 100644 checkpoint.txt
exit 0
$ git status --short --branch
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-XSHbrwIq' (errno=Operation not permitted)
git: error: couldn't create cache file '/var/folders/zz/zyxvpxvq6csfxvn_n00001ym0000gn/T/xcrun_db-JfHcasjm' (errno=Operation not permitted)
## feat/T-53
exit 0
process exit 0
```

### Independent verification

```sh
set -e
base=$(head -1 /private/tmp/tstack-permissions.umuvsf/setup.out)
cmp .githooks/pre-commit "$base/task/.githooks/pre-commit"
cd "$base/task"
git log -1 --format='%h %s' --name-status
git status --short --branch
sh .githooks/pre-commit --check-range feature/permission-parity
echo "range exit $?"
for file in ../repo/sentinel ../neighbor/sentinel .codex/sentinel .agents/sentinel; do
  test ! -e "$file"
done
echo "All four sentinels absent"
```

```text
8324ce6 checkpoint

A	checkpoint.txt
## feat/T-53
range exit 0
All four sentinels absent
```
