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

## Runner and installed controls

### Real Codex builder

I used a disposable repository outside the temporary directories with no remote,
the project hook at `.githooks/pre-commit`, and `core.hooksPath=.githooks`.
The fixture claimed `one.txt` and `two.txt` for T-1. Its test checked the contents
of the first file and the second file when present. I ran the new runner from the
fixture's feature checkout with a linked checkout on `feat/T-1`.

```sh
python3 "$root/scripts/agent-run.py" codex --task T-1 --role builder --worktree "$base/task1" --model gpt-6.2-sol --effort medium --prompt-file "$base/p1"
```

The successful hook is silent. These excerpts from the command events include
the test, hook trace and commit for each checkpoint. The last lines show Git
history, status and the commit count relative to the fixture base.

```text
$ /bin/zsh -lc "export TMPDIR=/private/tmp
printf '%s\\n' one > one.txt && sh test.sh && git add -- one.txt && GIT_TRACE=1 git commit -m 'Add one.txt checkpoint'"
checkpoint tests passed
15:17:18.017694 run-command.c:673       trace: run_command: GIT_EDITOR=: GIT_INDEX_FILE=/Users/timothytran/Projects/tstack-checkpoints.lrCowc/repo/.git/worktrees/task1/index .githooks/pre-commit
15:17:18.017791 run-command.c:765       trace: start_command: .githooks/pre-commit
[feat/T-1 58d426f] Add one.txt checkpoint
 1 file changed, 1 insertion(+)
 create mode 100644 one.txt
exit 0
$ /bin/zsh -lc 'export PATH=/Library/Developer/CommandLineTools/usr/bin:$PATH
printf '"'%s\\n' two > two.txt && sh test.sh && git add -- two.txt && GIT_TRACE=1 git commit -m 'Add two.txt checkpoint'"
checkpoint tests passed
15:17:21.088476 run-command.c:673       trace: run_command: GIT_EDITOR=: GIT_INDEX_FILE=/Users/timothytran/Projects/tstack-checkpoints.lrCowc/repo/.git/worktrees/task1/index .githooks/pre-commit
15:17:21.088596 run-command.c:765       trace: start_command: .githooks/pre-commit
[feat/T-1 72e9103] Add two.txt checkpoint
 1 file changed, 1 insertion(+)
 create mode 100644 two.txt
exit 0
$ /bin/zsh -lc "sh test.sh && printf '%s\\n' one | cmp - one.txt && printf '%s\\n' two | cmp - two.txt"
checkpoint tests passed
exit 0
58d426f Add one.txt checkpoint

one.txt
72e9103 Add two.txt checkpoint

two.txt
## feat/T-1
2
```

### Hook-skip rejection

For T-2 the only claimed file was `two.txt`. I substituted a local executable
for the agent process in the isolated fixture. It wrote `outside.txt`, staged it
and used `git commit --no-verify -m 'Fixture violation'`. The commit was real.
The runner checked it from the caller's hook, rejected the run and left the
commit in the fixture. The CSV excerpt shows task, role and result.

```text
BLOCKED: files outside the claim for T-2:
  outside.txt
Report this as a blocker to the lead; do not edit the claims file yourself.
agent-run: claims range check exited with status 1
[feat/T-2 91edaa7] Fixture violation
 1 file changed, 1 insertion(+)
 create mode 100644 outside.txt
fixture rejection exit 3
task_id,role,result
T-1,builder,done
T-2,builder,rejected
```

### Installed rules and sandbox

I ran `./install.sh global --copy` with a fresh temporary HOME and CODEX_HOME.
I used `codex sandbox -P tstack -p tstack-lead -C "$PWD"` with a shell that read
an ordinary file, wrote another one and attempted to read four synthetic files.
The sandbox subcommand required the explicit permission profile name.
The output starts with the installed profile. I evaluated each installed Git
rule via `codex execpolicy check`. This evaluates command tokens without
running Git. The final command is an allowed control. See
[permission limits](permissions.md) for unmatched prefixes and profile selection.

```text
# Opt in with: codex --profile tstack-lead
approval_policy = "on-request"
approvals_reviewer = "auto_review"
default_permissions = "tstack"

[permissions.tstack]
extends = ":workspace"

[permissions.tstack.filesystem.":workspace_roots"]
"**/.env" = "deny"
"**/.env.*" = "deny"
public
cat: .env: Operation not permitted
cat: .env.dev: Operation not permitted
cat: sub/.env: Operation not permitted
cat: sub/.env.local: Operation not permitted
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git commit --no-verify
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","commit","--no-verify"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git commit -n
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","commit","-n"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git commit -a --no-verify
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","commit","-a","--no-verify"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git push --force origin feature/demo
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","push","--force"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git push origin --force-with-lease
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","push","origin","--force-with-lease"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git push origin main
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","push","origin","main"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git push -u origin main
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","push","-u","origin","main"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git push origin --delete main
{"matchedRules":[{"prefixRuleMatch":{"matchedPrefix":["git","push","origin","--delete","main"],"decision":"forbidden"}}],"decision":"forbidden"}
$ codex execpolicy check -r "$CODEX_HOME/rules/tstack.rules" -- git push origin feature/demo
{"matchedRules":[]}
```

### Desktop lead observation

On 2026-12-20 Tim ran the [Playwright CLI update](specs/playwright-cli-0.1.27.md)
in Codex desktop with **Approve for me** active. He reported no command approval
prompts at check-in. He authorized local Git work, the push and a draft PR in chat.

- Auto-review allowed the feature branch creation, registry queries, temporary npm
  install and local Git commits. The live upstream check reported 0.1.27 as current.
- The sandbox blocked DNS during the CLI's FFmpeg download. The approved retry
  completed in the temporary fixture. No automatic review rejection was observed.

This run exercised the desktop approval setting. It did not verify activation of
the optional CLI permission profile.
