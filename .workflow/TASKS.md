# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-74 | Probe Full Self-Coding (docs/specs/full-self-coding.md) | T-71 | 2 | no | Claude (Sol built most of it) | scripts | none | all criteria probed that route.py and plan.py enforce |
| T-75 | Read the mode line only as active Markdown text (docs/specs/full-self-coding.md) | T-74 | 1 | no | Claude lead | scripts/full_self_coding.py | none | criterion 1; the T-74 probe tests pass |
