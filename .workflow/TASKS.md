# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-67 | Read the root AGENTS.md switch and route roles and limits (docs/specs/full-self-coding.md) |  | 2 | no | codex sol high | scripts/full_self_coding.py | none | criteria 1, 4-9, 13 and fresh-clone regression |
| T-68 | Apply code review and delegation rules (docs/specs/full-self-coding.md) | T-67 | 2 | no | codex sol high | scripts/plan.py | none | criteria 1, 5-8, 13 |
| T-69 | Document the switch, website choice and mode procedure (docs/specs/full-self-coding.md) |  | 1 | no | codex sol medium | procedures/full-self-coding.md | none | criteria 1-12 |
| T-70 | Connect the lead startup instructions (docs/specs/full-self-coding.md) | T-67, T-69 | 1 | no | Codex lead | .workflow/LEAD.md | none | criteria 1, 12, 13 |
| T-71 | Record the reading-list trial and routing results (docs/specs/full-self-coding.md) | T-68, T-70 | 1 | no | Codex lead | docs/full-self-coding-results.md | none | criteria 1-13, reading-list app, low ordinary switches to Sonnet and low critical waits |
| T-73 | Say that a response returns only named public fields in the security skill, and list the local change |  | 0 | no | lead | skills/security-and-hardening/ | none | old wording gone, UPSTREAM.md lists four local changes, check-upstream.py still compares the untouched original |
