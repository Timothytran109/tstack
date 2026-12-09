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
