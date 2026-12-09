# Multi-agent workflow handoff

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
