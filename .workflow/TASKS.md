# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-59 | Refresh Playwright CLI pin (docs/specs/playwright-cli-0.1.27.md) | | 1 | no | Codex lead | skills, SETUP.md | none | criteria 1-2 |
| T-60 | Record desktop approval observation (docs/specs/playwright-cli-0.1.27.md) | T-59 | 1 | no | Codex lead | docs | none | criterion 2 and observed permission results |
