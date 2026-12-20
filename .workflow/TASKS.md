# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-43 | Archive refuses a task with no log rows (docs/specs/log-row-check.md) |  | 1 | no | claude opus (lead) | scripts | none | criteria 1-5; full tests pass |
| T-44 | agent-run.py shows plan.py stderr on a crash (docs/specs/log-row-check.md) |  | 0 | no | claude opus (lead) | scripts | none | criterion 7; full tests pass |
| T-45 | Name the archive refusal in LEAD.md, logging.md, lead-rules.md; decision entry (docs/specs/log-row-check.md) | T-43 | 1 | no | per plan.py | .workflow templates procedures docs | none | criteria 6, 8; full tests pass |
| T-46 | Real-result check and delegation smoke test results (docs/specs/log-row-check.md) | T-43, T-44, T-45 | 1 | no | claude opus (lead) | docs | none | criterion 8; real-result checks 1 and 2 |
