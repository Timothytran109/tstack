# Handoff (overwrite after each task, do not append)

Task: T-14, fix the four post-merge reliability audit findings.
State: The planner schedules overlapping claims without introducing cycles and recognizes completed dependencies in `project-log/tasks.md`. Fresh installs start with an empty task table. The upgrade guide explains how to migrate a legacy table. All six test suites passed.
Branch / base commit: `feature/post-merge-reliability-fixes` based on `4d956a0` (PR #25).
Next step: Review the audit fixes before merge. After adoption, collect paired Copilot estimates and task outcomes for Phase 4 calibration.
Gotchas: Record a finished task in the archive after it merges into its feature branch. Existing project task tables still require a manual migration if they lack the planner columns.
