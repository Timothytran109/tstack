# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
Done when: the spec criteria the task covers (`criteria 1-3, 5` or `all criteria`), then any other check.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-78 | Add `plan.py --release` and its tests (docs/specs/release-gate.md) |  | 2 | no | codex/gpt-6.2-sol/high | scripts/plan.py, scripts/agent-run.py, scripts/test-plan.py, scripts/test-agent-run.py |  | criteria 3, 12 |
| T-79 | Write the release and stage allowance rules (docs/specs/release-gate.md) |  | 1 | no | lead | procedures/, docs/, .workflow/LEAD.md, templates/ |  | criteria 1, 2, 4-11 |
| T-80 | Probe the release command (docs/specs/release-gate.md) | T-78, T-79 | 2 | no | claude/sonnet/high | scripts/test-plan.py |  | criterion 3 attacked |
