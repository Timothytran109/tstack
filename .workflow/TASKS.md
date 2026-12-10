# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-25 | agent-run.py must not write scripts/__pycache__ in the workflow checkout (found in final test run) |  | 1 | no | claude opus 5.5 (lead; own task) | scripts/ | none | test-agent-run.py checks no bytecode is written |
