# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-35 | plan.py refuses a feat/ branch (docs/specs/lead-trim.md) |  | 1 | no | | scripts | none | criterion 3; full tests pass |
| T-36 | agent-run.py worktree location and builder brief checks (docs/specs/lead-trim.md) |  | 2 | no | | scripts | none | criteria 4, 5; full tests pass |
| T-37 | Copy pstack no-prose skill (docs/specs/lead-trim.md) |  | 0 | no | | skills | none | criterion 11; full tests pass |
| T-38 | Trim LEAD.md and AGENTS.md with a rule table (docs/specs/lead-trim.md) | T-35, T-36 | 2 | no | | .workflow templates procedures docs scripts | none | criteria 1, 2, 6-10, 12; full tests pass |
