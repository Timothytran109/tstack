# Project rules (all agents)

Commands: test `sh scripts/test-hooks.sh && python3 scripts/test-statusline.py && python3 scripts/test-usage.py && python3 scripts/test-route.py && sh scripts/test-install.sh && python3 scripts/test-plan.py && python3 scripts/test-telemetry.py && python3 scripts/test-review-guard.py && python3 scripts/test-calibration.py && python3 scripts/test-agent-run.py && python3 scripts/test-gen-agents.py && python3 scripts/test-check-upstream.py` · lint none · build none

## How to work
- Think before coding: state your assumptions. If something is unclear, ask instead of guessing.
- Keep it simple: the least code that meets the spec. No speculative features, options or abstractions.
- Make the smallest complete change: everything the task needs, including other files when correctness
  needs them (say why), and nothing else. Report unrelated problems instead of fixing them.
- Verify the real result, not a proxy: for a bug, reproduce it first and show the same check passing
  after the fix. "Inconclusive" is not a pass. Write down any step you skipped and why.
- Reuse before building: look for an existing function in this repo or a library the project already
  uses. If you are unsure how an API behaves, check its installed source or docs; if you cannot check
  it, write the assumption in your report instead of guessing.

## Multi-agent rules
- Lead: only the lead reads `.workflow/LEAD.md`. You are the lead if the user asks you to lead, or opens a
  Claude Code or Codex session to plan and hand out work. Helpers (builder, reviewer, rescuer), including
  any helper the user runs directly, never read it. Helpers start from the files they are given.
- Claims: before editing, read `.workflow/claims.md`; your task's files are listed under its ID. Need
  another file? If no other task claims it and it is outside the critical zones, edit it when
  correctness needs it and list it under "Outside claim" with why; the lead extends the claim before
  committing. Otherwise stop and report it as a blocker.
- Branches: work on `feat/<task-id>`. Never commit or push to `main`. Commit only after `sh scripts/test-hooks.sh && python3 scripts/test-statusline.py && python3 scripts/test-usage.py && python3 scripts/test-route.py && sh scripts/test-install.sh && python3 scripts/test-plan.py && python3 scripts/test-telemetry.py && python3 scripts/test-review-guard.py && python3 scripts/test-calibration.py && python3 scripts/test-agent-run.py && python3 scripts/test-gen-agents.py && python3 scripts/test-check-upstream.py` passes.
  Codex helpers never stage or commit (the sandbox blocks writes to `.git`); the lead does it.
- Critical zones (lead writes the spec, Sol builds, Claude reviews before merge; if Claude is
  unavailable, the user chooses a Codex review or waiting):
  `hooks/**`, `.githooks/**`, `install.sh`, `scripts/setup-claude-settings.py`,
  `config/claude-settings-snippet.json`
- Escalation: same failure twice, or about 2x the estimate: stop and report. The lead calls the rescuer.
- Never touch real data or credentials. Fixtures and sample data only.
- Specs live in `docs/specs/`. Read the spec path you are given, not the whole repo.

## Task Report (builders and rescuer: end every task with exactly this)
Status: done | partial | blocked
Branch / commit:
Files touched:
Outside claim: files and why, or none
Tests: command + last ~20 lines of output
Blockers / skipped steps:
