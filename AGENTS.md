# Project rules (all agents)

Commands: test `sh scripts/test-hooks.sh && python3 scripts/test-statusline.py && python3 scripts/test-usage.py && python3 scripts/test-route.py && sh scripts/test-install.sh && python3 scripts/test-plan.py && python3 scripts/test-telemetry.py && python3 scripts/test-review-guard.py && python3 scripts/test-calibration.py && python3 scripts/test-agent-run.py` · lint none · build none

## Multi-agent rules
- Lead: only the lead reads `.workflow/LEAD.md`. You are the lead if the user asks you to lead, or opens a
  Claude Code or Codex session to plan and hand out work. Helpers (builder, reviewer, rescuer, explainer,
  estimator), including any helper the user runs directly, never read it. Helpers start from the files
  they are given.
- Claims: before editing, read `.workflow/claims.md`. Edit only files listed for your task ID.
  Need another file? Stop and report it as a blocker.
- Branches: work on `feat/<task-id>`. Never commit or push to `main`. Commit only after `sh scripts/test-hooks.sh && python3 scripts/test-statusline.py && python3 scripts/test-usage.py && python3 scripts/test-route.py && sh scripts/test-install.sh && python3 scripts/test-plan.py && python3 scripts/test-telemetry.py && python3 scripts/test-review-guard.py && python3 scripts/test-calibration.py && python3 scripts/test-agent-run.py` passes.
  Codex helpers never stage or commit (the sandbox blocks writes to `.git`); the lead does it.
- Critical zones (lead writes the spec, Sol builds, Claude reviews before merge): `hooks/**`, `.githooks/**`, `install.sh`, `scripts/setup-claude-settings.py`,
  `config/claude-settings-snippet.json`
- Escalation: same failure twice, or about 2x the estimate: stop and report. The lead calls the rescuer.
- Never touch real data or credentials. Fixtures and sample data only.
- Specs live in `docs/specs/`. Read the spec path you are given, not the whole repo.

## Task Report (builders and rescuer: end every task with exactly this)
Status: done | partial | blocked
Branch / commit:
Files touched:
Tests: command + last ~20 lines of output
Blockers / skipped steps:
