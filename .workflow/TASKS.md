# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-49 | Check builder paths at archive (docs/specs/path-override.md) | | 1 | no | Codex lead | scripts | none | criteria 1-4, 7 |
| T-50 | Document path overrides and handoff wording (docs/specs/path-override.md) | T-49 | 1 | no | codex sol medium | docs, procedures, .workflow, templates | none | criteria 5-7 |
| T-51 | Record archive smoke results (docs/specs/path-override.md) | T-49 | 1 | no | Codex lead | docs | none | criteria 1-3, 7 and real-result check |
