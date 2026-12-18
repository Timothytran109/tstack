# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-33 | Hook lint: skip env assignments before the tool name, probe finding (docs/specs/roles-research-guards.md) |  | 2 | yes | codex/gpt-6.2-sol/high | hooks scripts | hooks | probe test passes |
| T-34 | gen-agents: valid TOML for any role body, probe finding (docs/specs/roles-research-guards.md) |  | 1 | no | codex/gpt-6.2-sol/medium | scripts agents | none | probe test passes |
