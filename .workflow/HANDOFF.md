# tstack handoff

## Current state

`feature/lead-trim` (draft PR 41): `LEAD.md` trimmed from 1,888 to 907 words, with a rule table in
`docs/lead-rules.md`. New refusals: `plan.py` on a `feat/` branch, `agent-run.py` for a misplaced
worktree or an incomplete builder brief (`plan.py --brief --check`). pstack `no-prose` copied. Results
with the comparison scorecards: [docs/lead-trim-results.md](../docs/lead-trim-results.md). Not merged:
Tim merges.

## Next steps
1. Repo renamed to `tstack` (2026-12-18): on each machine, follow "Moving from the old name" in
   `SETUP.md` (move the folder, remote URL, `install.sh global`, status line, `install.sh update`).
2. Run the full test command once on the Windows PC (Git Bash); not run there yet.
3. Try one Claude researcher run with `--live` (needs Tim's approval each time).
4. Merge PR 41 after Tim's review. Low follow-up: `agent-run.py` should show `plan.py`'s stderr when
   `--check` exits 1 with no output (an uncaught exception).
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
- Task worktrees `../tstack-T-36` to `-T-42` and smoke projects `~/Projects/smoke-lead-trim`,
  `~/Projects/smoke-cmp-*` are disposable after PR 41 merges.
