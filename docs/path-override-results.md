# Path override smoke check

On 2026-12-20 I created a disposable Git project on `feature/smoke` and merged
`feat/T-1` and `feat/T-2` into it. Each task had tier 2, one named file, no
dependencies and a lead run. T-1 had no builder or rescuer run. Its log said
`direct` with reason `tiny task`. T-2 had a builder run and reason `tier 2`.

The first archive refused T-1 and left the checkout clean. I changed only
T-1's reason to `override: tiny task` and retried. I committed that archive
before checking T-2 so the last status shows only T-2's changes.
The commands below use the repository script with the fixture as the working directory.

```text
$ python3 scripts/plan.py
T-1: Parallel builders. tier 2; no dependencies or shared files: own worktree, runs with the others
  verify: tests: lead runs the full test command; review: required (tier 2 or 3)
T-2: Parallel builders. tier 2; no dependencies or shared files: own worktree, runs with the others
  verify: tests: lead runs the full test command; review: required (tier 2 or 3)
Waves:
  1: T-1, T-2
$ python3 scripts/plan.py --archive T-1
plan.py: T-1: delegate the task or log 'override: <reason>' in path_reason in .workflow/log.csv; nothing changed
exit 2
$ git status --short --branch
## feature/smoke
$ python3 scripts/plan.py --archive T-1
T-1: row added to project-log/tasks.md
T-1: row removed from TASKS.md
T-1: claim released in claims.md
exit 0
$ git status --short --branch
## feature/smoke
 M .workflow/TASKS.md
 M .workflow/claims.md
 M .workflow/log.csv
?? project-log/
$ python3 scripts/plan.py --archive T-2
T-2: row added to project-log/tasks.md
T-2: row removed from TASKS.md
T-2: claim released in claims.md
exit 0
$ git status --short --branch
## feature/smoke
 M .workflow/TASKS.md
 M .workflow/claims.md
 M project-log/tasks.md
```
