Configuration C (multiple builders):
- Split the implementation into 2 or 3 tasks with disjoint file claims, one builder and one worktree each.
  Fill `Depends` in TASKS.md and use `plan.py` waves.
- Tasks in the same wave run at the same time: start their `agent-run.py` commands in the background
  in one shell command and `wait` for all of them. Each writes its own `runs.csv` row.
- Dependent tasks run in dependency order: merge every task of a wave into `feature/bench` and run the
  tests before you create the next wave's worktrees from it.
- Use at most 3 builders at once. A small shared base task in its own first wave is allowed.
- If the work cannot be split safely into at least two tasks, say why in the report and run it as
  one task. Do not force a split.
