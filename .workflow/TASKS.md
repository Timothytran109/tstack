# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-71 | Record the reading-list trial and routing results (docs/specs/full-self-coding.md) | T-68, T-70 | 1 | no | Codex lead | docs/full-self-coding-results.md | none | criteria 1-13, reading-list app, low ordinary switches to Sonnet and low critical waits |
| T-74 | Probe Full Self-Coding (docs/specs/full-self-coding.md) | T-71 | 2 | no | Claude (Sol built most of it) | scripts | none | all criteria probed that route.py and plan.py enforce |
