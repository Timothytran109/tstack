# Spec: Claude reviewer can run commands

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Let the Claude reviewer run commands in a read-only sandbox, as the Codex reviewer already can. A
reviewer that can read history, search callers and reproduce a problem gives better evidence than one
that only reads files. Planned in the claude.ai project on 2026-12-22.

Today the Claude reviewer has only Read, Grep and Glob. Commands were removed in T-18 because "never
edit" was only a prompt rule, and one reviewer ran `git checkout` in a worktree during Phase 4.

## Acceptance criteria
Spike (first task; nothing else starts until Tim sees its result):
1. On Tim's Mac, a Claude run started the way `agent-run.py` starts a reviewer, with sandbox settings
   passed for that run only, shows all of this in a disposable project's task worktree:
   - Work: `git diff`, `git log`, `git show`, `git blame`, and a short script that only reads.
   - Fail: creating, changing or deleting a file in the worktree, including an ignored file; `git add`,
     `git commit` and `git checkout`; writing to the main repository's `.git` folder; a network
     request; reading a fixture `.env` file; and asking to rerun a blocked command outside the sandbox.
   Exact settings, commands and output go in `docs/reviewer-commands-results.md`. If any item in the
   second list succeeds, stop and report. Tim then decides.

Reviewer:
2. `agent-run.py claude --role reviewer` passes the settings proven in criterion 1. No user or project
   settings file has to change.
3. If the sandbox cannot start, the reviewer never runs commands without it. On native Windows, where
   this sandbox does not exist, the reviewer keeps Read, Grep and Glob, and the runner says so in one
   line. On Mac, Linux and WSL2 the run stops with a message that names what is missing.
4. A Claude reviewer started any other way, such as with the Agent tool, still has no commands. The
   review procedure tells the lead to start Claude reviews through `agent-run.py`.
5. `review-guard.py` still checks the worktree before and after every review.
6. The reviewer's instructions say what commands are for: tracing code and history, and reproducing a
   suspected defect. They say that the lead or the verifier runs the full test suite, because tests that
   write files fail in a read-only folder.

General:
7. `docs/permissions.md`, `procedures/review.md`, `procedures/calling-agents.md` and `README.md` match
   the new behavior. `docs/decisions.md` has an entry that replaces the "only Read, Grep and Glob" one.
8. The full test command passes. A test fails if the runner starts a Claude reviewer with commands but
   without the sandbox settings.

## Real-result check
1. The spike's output (criterion 1).
2. On a smoke project with one planted defect, a Claude review through `agent-run.py` that runs at least
   one command, reports the defect, and passes the guard.
3. The same run with the sandbox made unavailable: it stops, or falls back as criterion 3 says, and runs
   no command.
Save all outputs in `docs/reviewer-commands-results.md`.

## Out of scope
- Command access for the Claude researcher.
- Sandboxing Claude builders or the Claude lead.
- Running full test suites in the reviewer.

## Constraints
- Use Claude Code's built-in sandbox. No new dependency and no list of allowed commands to maintain.
- Never turn a sandbox off to make a command work.
- Fixtures only; the `.env` file in the spike holds a fake value.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): stop after the spike; otherwise report at the end
Pace (speed or economy at equal quality): economy
Learning (on or off): off
Web (cached or off): cached
Models (optional; named models are binding):

## Assumptions
- From the Claude Code docs, read 2026-12-22, not yet run here: the sandbox works on macOS, Linux and
  WSL2; `sandbox.filesystem.denyWrite` can block the project folder, which is writable by default;
  `sandbox.allowUnsandboxedCommands: false` stops retries outside the sandbox; and
  `sandbox.failIfUnavailable: true` stops Claude Code from starting without it.
  Sources: https://code.claude.com/docs/en/sandbox-reference and
  https://code.claude.com/docs/en/settings-reference
- `claude --settings` accepts these settings for one run (`claude --help`, version 2.1.356).
- The docs say the sandbox is not a complete security boundary. It protects against mistakes, and the
  guard stays as the second check.
- A user or project settings file could loosen the sandbox, for example with `excludedCommands`. The
  spike checks whether the per-run settings win.

## Open questions
None. The spike decides whether the approach works.

## Relevant files
To be filled by the lead.

## Depends on
To be filled by the lead.

## Interfaces and contracts
To be filled by the lead.

## Tasks and claims
To be filled by the lead. Treat the runner change as critical: a mistake here is hard to notice.

## Tests
To be filled by the lead.

## Threat model (critical only)
To be filled by the lead.
