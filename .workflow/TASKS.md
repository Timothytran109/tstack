# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-32 | Probe pass on roles, researcher, guards (docs/specs/roles-research-guards.md) |  | 2 | no | claude/sonnet/high | scripts | none | failing tests for real defects, or none found |
