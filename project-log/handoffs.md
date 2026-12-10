# Handoff history (append the old HANDOFF.md here before you overwrite it; newest last)

## Previous handoff: T-10

Task: T-10 check copilot-estimate.sh against Copilot CLI 1.0.123 (docs/specs/copilot-estimate-check.md)
State: done. All flags exist in CLI 1.0.123; the script now fails early on a missing spec or missing copilot. One end-to-end run: estimate returned, no files changed, 0.37 AI credits. Claude reviewer PASS-WITH-NOTES. Merged into feature/copilot-estimate-check.
Branch / last commit: feature/copilot-estimate-check (stacked on feature/dry-run-once).
Next step: user merges PRs 16 to 19 in order. Log more tasks: route.py needs 3 per tier and provider.
Gotchas: the end-to-end run covered one spec only. Claude figures from the desktop app usage tool.

## Previous handoff: T-13

Task: T-13, adopt the PR #24 workflow changes in this repository.
State: Rollout applied. The task table accepts dependency, tier, and critical-zone fields. The installed hook and spec template match their sources. The lead instructions include planning, verification, and logging. All six test suites passed, and the planner accepts the live task table.
Branch / base commit: `feature/pr-24-rollout` based on `69cec11` (PR #24).
Next step: Review the rollout pull request before merge. After adoption, collect paired Copilot estimates and task outcomes for Phase 4 calibration.
Gotchas: The installer keeps `TASKS.md` for existing projects. Update its columns by hand before running the planner. The previous handoff is in `project-log/handoffs.md`.

## Previous handoff: T-14

Task: T-14, fix the four post-merge reliability audit findings.
State: The planner schedules overlapping claims without introducing cycles and recognizes completed dependencies in `project-log/tasks.md`. Fresh installs start with an empty task table. The upgrade guide explains how to migrate a legacy table. All six test suites passed.
Branch / base commit: `feature/post-merge-reliability-fixes` based on `4d956a0` (PR #25).
Next step: Review the audit fixes before merge. After adoption, collect paired Copilot estimates and task outcomes for Phase 4 calibration.
Gotchas: Record a finished task in the archive after it merges into its feature branch. Existing project task tables still require a manual migration if they lack the planner columns.

## Previous handoff: Phase 4 start


## Current state

`main` includes [PR #26](https://github.com/Timothytran109/Multiagent-workflow/pull/26) at `b17f7cd`.
The active task table is empty. This handoff is local on `feature/phase-4-handoff`, based on that merge.

- [PR #24](https://github.com/Timothytran109/Multiagent-workflow/pull/24) added committed-claim enforcement, safe project updates, project-local routing costs, and a deterministic planner for direct, single-builder, parallel, and dependency-ordered work. It also added builder briefs, separate test and review records, and run and handoff logs.
- [PR #25](https://github.com/Timothytran109/Multiagent-workflow/pull/25) installed those changes in this repository. The post-merge audit used disposable fresh and upgrade fixtures.
- PR #26 fixed all four audit findings. The planner keeps valid dependency plans acyclic when claims overlap. Completed tasks in `project-log/tasks.md` satisfy dependencies after they leave the active table. Fresh installs start with an empty task table. The [upgrade guide](../SETUP.md#updating) explains the manual migration for older tables and a regression test verifies that existing rows are preserved.

## Verification

All 91 checks across the six suites in [AGENTS.md](../AGENTS.md) passed on `66b765b`. The merged
tree at `b17f7cd` is identical to that tested commit. A disposable fresh install produced an empty
plan without edits. `python3 scripts/plan.py --json` also returned an empty plan on the merged checkout.

## Next task

Start Phase 4 by proposing a small calibration trial for the [read-only Copilot estimator](../scripts/copilot-estimate.sh).
Pair each estimate, recorded before work starts, with the outcome for the same task. Capture the task
ID, estimated size, difficulty and relative cost, then record elapsed time, retries, test and review
results, and measured usage where available. Decide how to store and compare the pairs before changing
routing rules. The single end-to-end run in T-10 verified the wrapper. Calibration still needs paired observations.

Routing is a separate measurement. The [router](../scripts/route.py) needs three numeric cost samples in the
current project's [task log](log.csv) per provider, tier, and usage window. This repo has enough samples
for Codex tiers 1 and 2 in both windows. Claude tier 1 has enough weekly samples and needs one more
5-hour sample. Keep provider and review policy tuning deferred while collecting data.

## Context for the next lead

- Read [AGENTS.md](../AGENTS.md) and [LEAD.md](LEAD.md) before acting. New work belongs on a feature branch. Record unavailable measurements as `unavailable`, and get user approval before merging to `main`.
- Record a finished task in the [task archive](../project-log/tasks.md) after it merges into its feature branch. Existing installed projects keep their own task tables during upgrades.
- The [TinyDB](../docs/phase3-results.md) and [Marshmallow](../docs/phase3-results-marshmallow.md) benchmarks found equal scores and higher time and Claude usage for the workflow. Tier 2 review caught one substantive defect in each benchmark. Changes to both the library and the lead model prevent a clean comparison of Opus and Sonnet.
- Read [project context](../docs/project-context.md) for the earlier decisions and [handoff history](../project-log/handoffs.md) for completed milestones. Windows, desktop setup, and rescue escalation remain unverified in the project records.

## Handoff replaced on 2026-12-10 (end of Phase 4)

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
