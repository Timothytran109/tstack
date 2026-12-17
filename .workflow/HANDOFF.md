# Multi-agent workflow handoff

## Current state

The roles, researcher, guards and hooks feature is built on `feature/roles-research-guards` and open
as a PR to `main` (not merged; Tim approves the merge). Spec:
[docs/specs/roles-research-guards.md](../docs/specs/roles-research-guards.md). Results with command
output: [docs/roles-research-results.md](../docs/roles-research-results.md).

What it changes:
- `roles/` is the one source of builder, researcher and reviewer; `scripts/gen-agents.py` writes
  `agents/claude/*.md` and `agents/codex/*.toml` (`--check` for drift, tested). Copilot explainer retired.
- `agent-run.py`: `--role researcher` (Codex cached search, `--live` only after the user approves;
  Claude needs `--live`), `--role verifier`, `web_search="disabled"` for every other Codex role, a
  guard that rejects researcher changes outside `docs/research/`. Claude builders get `Edit(./**)`.
- Pre-commit hook: runs the `AGENTS.md` lint command; blocks dependency file changes unless the
  `feat/<task-id>` task is critical in `TASKS.md` at `HEAD`.
- `LEAD.md`: researcher calls, live-search approval, same-provider review plus verifier at tier 2+.

## Next steps
1. Run the probe pass on this feature with Claude after the 5-hour reset (skipped: Claude allowance
   was at 8% left), then Tim reviews and merges the PR.
2. Run `install.sh global` from `main` after the merge (installs the researcher agent) and
   `install.sh update <project>` on real projects (new hook, AGENTS.md lint and `deps:` lines).
3. Phase 6, real-project evaluation (unchanged from the previous handoff).

## Known limitations (verified 2026-12-17 unless dated)
- `claude -p` permission rules: `Write(<path>)` rules never match; use `Edit(<path>)`, which covers
  Write. `acceptEdits` alone denies writes in print mode.
- A Codex shell resets `TMPDIR` to a folder the sandbox cannot write; tell builders to run tests with
  `TMPDIR="$PWD/.agent-tmp"`.
- The review guard also flags commits on other branches of the same repository: make no commits
  (in any worktree of that repo) while a reviewer, verifier or researcher runs.
- A forged merge commit (`git merge --no-commit` plus a staged dependency file) passes the
  dependency rule; the lead's merge review is the control.
- Ignored files are outside the guard, so a researcher could change one and pass.
- Earlier limitations: see `project-log/handoffs.md`.

## Context for the next lead
- Smoke project: `~/Projects/smoke-roles` (branch `feature/smoke`, worktrees `../smoke-roles-T-1` to
  `-T-4`); disposable.
- Task worktrees `../Multiagent-workflow-T-28` to `-T-31` can be removed after the PR merges.
