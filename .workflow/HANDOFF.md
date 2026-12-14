# Multi-agent workflow handoff

## Current state

Phase 5 (operational reliability and observability) is merged to `main` (PR 28).
Spec: [docs/specs/phase5-reliability.md](../docs/specs/phase5-reliability.md).
Phase 4 (PR 27) is merged; its results are in [docs/phase4-results.md](../docs/phase4-results.md).
Phase 7 (controlled efficiency benchmark, PR 29) is merged; results in [docs/phase7-results.md](../docs/phase7-results.md).
In short: Sonnet alone was fastest and solved 4 of 6 workloads; Opus-led builder setups solved 6 of 6 at
2 to 13 times the time. Prefer the direct path for small, well-specified tasks.

What changed:
- Codex builds and reviews go through `scripts/agent-run.py`. It refuses the lead's checkout and the
  main worktree, sets the working folder and sandbox, and logs one `runs.csv` row with tokens.
  `/codex:rescue` is no longer used for builds (its forwarder ran Codex in the session folder).
- The Claude `reviewer` agent has only Read, Grep and Glob. `scripts/review-guard.py` checks the
  worktree before and after every review.
- `runs.csv` and `log.csv` have new columns for times and per-provider tokens. `install.sh update`
  migrates them in installed projects.
- `usage.py --compare` accepts reset times up to 60 seconds apart (Codex reports them 1 to 2 seconds
  apart within one window).
- `plan.py --archive` moves merged tasks to `project-log/tasks.md` and releases claims.
- The installer skips `.DS_Store` and other OS metadata.
- The Phase 4 analysis runs from a fresh checkout.

## Next task: PR (b), rule changes

The 2026-12-11 and 2026-12-14 reviews changed the requirements. Read `docs/project-context.md`
(Requirements, items marked (b)) and `docs/decisions.md` (2026-12-14) first. PR (b) changes
`AGENTS.md`, `templates/zone-AGENTS.md`, `LEAD.md` and their templates, adds role instructions to
Codex runs in `agent-run.py` (with a test), and updates the matching parts of `README.md` and `SETUP.md`.

After (b) is merged, PR (c) runs through the workflow in a fresh local lead session: spec template,
agents cut from 8 to 4, a `skills/` folder (`/plan`, probe, data engineering) and `install.sh`
installing the skills (a critical zone). Then Phase 6, real-project evaluation:
1. Run `install.sh update <project>` on each real project, commit the
   migrated `log.csv` and `runs.csv`, and merge `LEAD.md.new` by hand.
2. Run `install.sh global` so installed agents and skills match `main`.
3. Decide with Tim how many tasks and which projects. Do not expand the Phase 4 calibration set.

## Known limitations (verified 2026-12-10)

- Claude Agent-tool subagents report only one token total; categories stay `unavailable`.
- A Claude builder started with the Agent tool and `isolation: worktree` gets a temporary worktree from
  the default branch, not the feature branch. Not changed in Phase 5.
- The review guard detects changes; it does not prevent them. It ignores git-ignored files. Refs and
  stash are repository-wide, so a commit elsewhere in the repository during a review reads as a change.
- The Claude reviewer smoke test showed the tool limit (only Read, Grep, Glob, even under
  `acceptEdits`), but the model never attempted a write, so a blocked write was not observed directly.
  The Codex read-only sandbox did block writes in the smoke test.
- Codex session logs are not a documented format. `telemetry.py` falls back to `unavailable`.
- `plan.py --archive` is not safe to run twice at once on one project.
- The Codex macOS sandbox cannot run `rm` in shell traps or use the system temp folder; builders work
  around it inside `.agent-tmp/`. Empty `.agent-tmp/.tmp*` folders can remain (git ignores them).
- Claude usage readings from `usage.py` are stale outside a terminal Claude Code session; ask Tim.

## Context for the next lead

- Read AGENTS.md and LEAD.md before acting. Get Tim's approval before merging to `main`.
- Disposable smoke-test repos are in `~/Projects/phase5-smoke` on the Mac; task worktrees
  `../Multiagent-workflow-T-16` to `-T-24` can be removed after the PR merges.
