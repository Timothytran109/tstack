# Handoff (overwrite after each task, do not append)

Task: T-13, adopt the PR #24 workflow changes in this repository.
State: Rollout applied. The task table accepts dependency, tier, and critical-zone fields. The installed hook and spec template match their sources. The lead instructions include planning, verification, and logging. All six test suites passed, and the planner accepts the live task table.
Branch / base commit: `feature/pr-24-rollout` based on `69cec11` (PR #24).
Next step: Review the rollout pull request before merge. After adoption, collect paired Copilot estimates and task outcomes for Phase 4 calibration.
Gotchas: The installer keeps `TASKS.md` for existing projects. Update its columns by hand before running the planner. The previous handoff is in `project-log/handoffs.md`.
