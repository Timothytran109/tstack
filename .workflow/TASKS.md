# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-25 | install.sh installs skills, backs up retired agents (docs/specs/planning-agents-skills.md) |  | 2 | yes | codex/gpt-6.2-sol/high | install.sh, scripts/ | install.sh | criteria 1-5, real-result check |
| T-26 | agents cut to builder + reviewer, rescuer instructions in rescue.md (docs/specs/planning-agents-skills.md) |  | 2 | no | tbd | agents/, scripts/, procedures/ | none | criteria 6-10 |
| T-27 | spec, probe, data-engineering skills and new spec template (docs/specs/planning-agents-skills.md) |  | 1 | no | tbd | skills/, docs/specs/, templates/ | none | criteria 11-15 |
