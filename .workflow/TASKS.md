# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-63 | Rule text for the three changes (docs/specs/review-small-defects.md) |  | 1 | no | claude opus 5.6 (lead) | docs, procedures | none | criteria 3, 4, 6, 8, 10, 11, 12 |
| T-65 | Refuse a small mark on a claim with no file or a folder (docs/specs/review-small-defects.md) |  | 1 | no | claude opus 5.6 (lead) | scripts | none | criterion 7; full tests pass |
