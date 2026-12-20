# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-47 | Probe pass on the log-row check feature (docs/specs/log-row-check.md) |  | 1 | no | codex sol medium | scripts | none | criteria 1-5, 7 probed; failing tests for real defects, or none found |
| T-48 | agent-run.py: probe finding, planner crash after stdout text (docs/specs/log-row-check.md) |  | 0 | no | claude opus (lead) | scripts | none | criterion 7; T-47 probe test passes; full tests pass |
