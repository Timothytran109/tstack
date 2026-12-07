# Project rules (all agents)

Commands: test `<TEST_CMD>` · lint `<LINT_CMD>` · build `<BUILD_CMD>`

## Multi-agent rules
- Lead: if the user is talking to you directly (you were not delegated a task), read `.workflow/LEAD.md`
  before planning or delegating. Delegated agents skip it.
- Claims: before editing, read `.workflow/claims.md`. Edit only files listed for your task ID.
  Need another file? Stop and report it as a blocker.
- Branches: work on `feat/<task-id>`. Never commit or push to `main`. Commit only after `<TEST_CMD>` passes.
- Critical zones (lead writes the spec, Sol builds, Claude reviews before merge): `<src/payments/**>`, `<src/auth/**>`
- Escalation: same failure twice, or about 2x the estimate: stop and report. The lead calls the rescuer.
- Never touch real data or credentials. Fixtures and sample data only.
- Specs live in `docs/specs/`. Read the spec path you are given, not the whole repo.

## Task Report (end every task with exactly this)
Status: done | partial | blocked
Branch / commit:
Files touched:
Tests: command + last ~20 lines of output
Blockers / skipped steps:
