# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-56 | Record integration evidence and decisions (docs/specs/permission-parity.md) | T-54, T-55 | 1 | no | Codex lead | docs/permission-parity-results.md | none | criteria 1-10 and smoke results |
| T-57 | Clarify review findings and checkpoint scope (docs/specs/permission-parity.md) | T-54, T-55 | 1 | no | Codex lead | docs | none | criteria 3, 6, 8 |
