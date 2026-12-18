# tstack handoff

## Current state

`main` has the roles, researcher, guards and hooks feature (PR #37, merged 2026-12-18). Spec:
[docs/specs/roles-research-guards.md](../docs/specs/roles-research-guards.md). Results with command
output: [docs/roles-research-results.md](../docs/roles-research-results.md). Follow-up on
`feature/plan-trace-and-tweaks`: criteria coverage in `plan.py`, the optional spec `Bug` section,
researcher effort low, and `scripts/check-upstream.py`.

## Next steps
1. Repo renamed to `tstack` (2026-12-18): on each machine, follow "Moving from the old name" in
   `SETUP.md` (move the folder, remote URL, `install.sh global`, status line, `install.sh update`).
2. Run the full test command once on the Windows PC (Git Bash); not run there yet.
3. Try one Claude researcher run with `--live` (needs Tim's approval each time).
4. `LEAD.md` trim as its own spec: vendor pstack `no-prose`, move enforceable rules into checks, add a
   rule table, and compare behavior before and after on a smoke task.
5. Phase 6, real-project evaluation.
6. `check-upstream.py` reports `@playwright/cli` 0.1.27 (pinned 0.1.26): update through a PR if wanted.

## Known limitations (verified 2026-12-17 unless dated)
- `claude -p` permission rules: `Write(<path>)` rules never match; use `Edit(<path>)`, which covers
  Write. `acceptEdits` alone denies writes in print mode.
- A Codex shell resets `TMPDIR` to a folder the sandbox cannot write; tell builders to run tests with
  `TMPDIR="$PWD/.agent-tmp"`.
- The review guard also flags commits on other branches of the same repository: make no commits
  (in any worktree of that repo) while a reviewer, verifier or researcher runs.
- A forged merge commit (`git merge --no-commit` plus a staged dependency file) passes the
  dependency rule; the lead's merge review is the control.
- Ignored files are outside the guard, so a researcher could change one and pass (accepted 2026-12-18).
- Earlier limitations: see `project-log/handoffs.md`.

## Context for the next lead
- Smoke project: `~/Projects/smoke-roles` (branch `feature/smoke`, worktrees `../smoke-roles-T-1` to
  `-T-4`); disposable.
- Task worktrees `../Multiagent-workflow-T-28` to `-T-31` can be removed after the PR merges.
