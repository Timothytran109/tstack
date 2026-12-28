# Project rules (all agents)

Commands: test `<TEST_CMD>` · lint `<LINT_CMD>` · build `<BUILD_CMD>`
Set `lint` to a command in backticks or to `none`. The pre-commit hook blocks if lint fails or its tool is missing.
Optional `deps:` line: comma-separated names or globs for extra dependency files. Entries with `/` match the full path.

Full Self-Coding: off
Set this to on to let the lead make technical choices and delegate the build.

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
- Roles are builder, researcher and reviewer. `scripts/gen-agents.py` generates their agent files
  from `roles/` in the workflow repo.
- Lead: only the lead reads `.workflow/LEAD.md`. You are the lead if the user asks you to lead, or opens a
  Claude Code or Codex session to plan and hand out work. Helpers (builder, researcher, reviewer,
  rescuer, verifier), including
  any helper the user runs directly, never read it. Helpers start from the files they are given.
- Claims: before editing, read `.workflow/claims.md`; your task's files are listed under its ID. Need
  another file? If no other task claims it and it is outside the critical zones, edit it when
  correctness needs it and list it under "Outside claim" with why. Leave it unstaged until the lead
  extends the claim. Otherwise stop and report it as a blocker.
- Branches: never commit or push to `main`. Builders and rescuers commit each verified checkpoint on
  `feat/<task-id>` after the task's tests pass (use the Commands line when the task gives no focused
  tests). Keep the hook enabled. Never amend, force a Git operation, push, or commit on another branch.
- Critical zones (lead writes the spec, Sol builds, Claude reviews before merge; if either is
  unavailable, the user chooses the other provider or waiting):
  `<src/payments/**>`, `<src/auth/**>`
- Escalation: same failure twice, or about 2x the estimate: stop and report. The lead calls the rescuer.
- Never touch real data or credentials. Fixtures and sample data only.
- Folder rules: before you read or edit files in a folder, read that folder's own AGENTS.md if it or a folder above it has one.
- Specs live in `docs/specs/`. Read the spec path you are given, not the whole repo.

## Task Report (builders and rescuer: end every task with exactly this)
Status: done | partial | blocked
Branch / commit:
Files touched:
Outside claim: files and why, or none
Tests: command + last ~20 lines of output
Blockers / skipped steps:
