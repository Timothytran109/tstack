# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-76 | Add a ready-to-run team test on khal, with its pinned test packages (`benchmarks/khal-trash/`) |  | 1 | yes | claude/opus/medium (cloud chat) | benchmarks/khal-trash/, README.md, docs/project-context.md |  | setup.sh makes a project whose own tests pass; check.py scores 0 of 18 before and 18 of 18 on a finished build; full test command passes |
