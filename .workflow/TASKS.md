# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-40 | Probe pass on the LEAD.md trim feature (docs/specs/lead-trim.md) |  | 1 | no | | scripts | none | criteria 3-5, 8 probed; failing tests for real defects, or none found |
| T-41 | Every-task list: logging and archive apply to direct tasks too (docs/specs/lead-trim.md) |  | 1 | no | | .workflow templates docs | none | criteria 6, 7; full tests pass; rerun of the 2 new Claude runs |
| T-42 | Brief missing check from plan.py inputs, probe finding (docs/specs/lead-trim.md) | T-40 | 2 | no | | scripts | none | criterion 5; T-40 probe tests pass; full tests pass |
