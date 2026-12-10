# Multi-agent workflow handoff

## Current state

Phase 4 calibration trial is complete on `claude/project-thread-oxs1nr` (draft PR 27, not merged).
Results: [docs/phase4-results.md](../docs/phase4-results.md). 12 paired records in
`project-log/copilot-calibration.csv` and `project-log/copilot-calibration-outcomes.csv`.
The expansion criteria were not met: Copilot size tracked elapsed time about as well as human size
(0.67 vs 0.66) but added nothing beyond it, and builder tokens were unavailable for all tasks.

Task folders, datasets, and scripts live outside the repo in `~/Projects/phase4-bench` (see its README.md and RESUME.md).

## Next task

Tim decides whether to stop, or to fix measurement first (record builder tokens per run) and then
run real tasks from his own projects. Workflow issues found: the `codex:codex-rescue` forwarder runs
Codex from the session folder (task worktrees become read-only); `usage.py` Codex `resets_at` jitters
by 1 second; `install.sh project` copies `.DS_Store` files.

## Context for the next lead

- Read AGENTS.md and LEAD.md before acting. Get Tim's approval before merging to `main`.
- The duplicate remote branch `feature/phase-4-calibration` is still there; delete only if Tim says so.
