# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-28 | Roles, generator, researcher agent, retire Copilot (docs/specs/roles-research-guards.md) |  | 2 | yes | codex/gpt-6.2-sol/high | roles agents scripts install.sh | install.sh | test-gen-agents and test-install pass |
| T-29 | Pre-commit lint and dependency rules (docs/specs/roles-research-guards.md) |  | 2 | yes | codex/gpt-6.2-sol/high | hooks .githooks scripts | hooks | test-hooks pass |
| T-30 | agent-run researcher, verifier, web_search (docs/specs/roles-research-guards.md) | T-28 | 2 | no | codex/gpt-6.2-sol/high | scripts | none | test-agent-run and test-review-guard pass |
| T-31 | Docs for roles and rules (docs/specs/roles-research-guards.md) |  | 1 | no | codex/gpt-6.2-sol/medium | docs procedures templates | none | test-plan pass |
