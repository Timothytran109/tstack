# Spec: Codex lead

> Replaced by [permission-parity.md](permission-parity.md) (2026-12-20). Kept for the record.

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Let a Codex lead run the whole workflow (branches, worktrees, commits, merges, archiving) without
turning the sandbox off, so the lead can be Claude or Codex as the project requires. Today Codex's
`workspace-write` sandbox makes `.git` read-only and blocks writes outside the project folder, so a
Codex lead can make no branch, commit or worktree. Planned in the claude.ai project on 2026-12-20
(one grilling round, all recommendations accepted).

## Acceptance criteria
Spike (first task; nothing else starts until it passes):
1. On Tim's Mac, a short test shows: (a) `codex exec` with `--sandbox workspace-write` and
   `approval_policy=never` runs a command allowed by a `prefix_rule` in `~/.codex/rules/` outside the
   sandbox, and (b) git hooks run when that command commits. Results go in
   `docs/codex-lead-results.md` with the exact commands and output. If (a) fails, stop and report to
   Tim: the fallback is a Codex lead in interactive mode only, which needs a new decision.

Wrapper:
2. `scripts/lead-git.py` does only these git steps for a lead:
   - create a `feature/<name>` branch, or a `feat/<task-id>` branch from the current `feature/` branch;
   - switch between `feature/` and `feat/` branches;
   - stage named paths and commit with a message;
   - add a task worktree at `../<project folder>-<task-id>` on `feat/<task-id>`, and remove one;
   - merge `feat/<task-id>` into the current `feature/` branch;
   - push the current `feature/` branch to `origin`.
3. It refuses, with a message saying what to do instead: any step on `main` or `master`, amend,
   force, `--no-verify` or any other hook bypass, a push of anything but a `feature/` branch, a
   worktree path anywhere else, and any step not in criterion 2. Each refusal has a test that fails
   on a real violation.
4. It runs git with hooks on, so the claims hook still blocks a commit the claims do not allow.

Rules and install:
5. `install.sh global` writes `~/.codex/rules/tstack.rules` with `allow` rules for exactly two
   commands: the wrapper and `agent-run.py`, by absolute path. Nothing else. `install.sh --dry-run`
   shows the file; running it twice changes nothing the second time. Tests in `test-install.sh`.
6. A sandboxed Codex lead cannot change the code those two rules run outside the sandbox. This covers
   the scripts themselves and anything git runs from the project, above all `.githooks/` (the project
   sets `core.hooksPath` to `.githooks`, which is inside the writable project folder). The threat
   model names each path that runs outside the sandbox and the check that stops it, and each check
   has a test. One option: install the two scripts and the hooks they use to a folder outside any
   project, and point the rules and the wrapper's hooks there.

Procedures:
7. A Codex lead's steps that need git go through the wrapper. `LEAD.md` gets at most one line for
   this (a pointer); the detail goes in `procedures/calling-agents.md` or a new procedure. `LEAD.md`
   grows by no more than 20 words, and the two copies still differ only in paths.
8. A Claude lead's behavior does not change.
9. `README.md`'s sandbox note says how a Codex lead commits, and still says never to turn the sandbox
   off.

General:
10. The full test command passes. `docs/decisions.md` has an entry, with the rejected options:
    raw `git` rules (a prefix rule for `git commit` also allows `--no-verify`), approving each command
    by hand (needs Tim present), and `danger-full-access`.

## Real-result check
1. Each wrapper refusal from criterion 3, run on a smoke project. Keep the outputs.
2. Two Codex lead runs on the smoke task from the log-row check (`docs/log-row-check-results.md`),
   each in a fresh smoke project from `main`, with `codex exec`, Sol medium, `workspace-write`, the
   same prompt and a 45-minute cap. Search off.
   - Pass bar, fixed before the runs: in both runs, the lead makes its feature branch and commits,
     makes task worktrees in the right place when it delegates, runs `--check-range`, commits the
     `log.csv` and `runs.csv` rows, and archives each task.
   - Other checklist items are scored and reported, not part of the bar.
3. A test that a sandboxed Codex lead's edit to a hook, or to either allowed script, does not run
   outside the sandbox (criterion 6).
Save all outputs and the scorecard in `docs/codex-lead-results.md`.

## Out of scope
- Windows. The Codex sandbox differs there; test it on the PC later.
- Codex builders, reviewers and researchers: they keep their sandboxes and still never commit.
- Interactive-mode approvals and any change to approval policy.
- Network rules beyond what `agent-run.py` already needs.
- pstack-style comparison runs or a judge pass.

## Constraints
- Never `danger-full-access`, and never turn the sandbox off.
- No new dependencies.
- Critical zone (`install.sh`, hooks): the lead writes the threat model, Sol builds those tasks,
  Claude reviews before merge.
- Pasted shell commands for the user have no `#` comments (zsh).

## Maturity
standard, with the critical-zone review and a threat model (the wrapper runs outside the sandbox).

## Run settings
Check-in level (involvement, authority, reporting): check in after the spike, before the smoke runs,
and with the scorecard.
Pace (speed or economy at equal quality): economy.
Learning (on or off): off
Web (cached or off): cached
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding): Sol (high) builds the critical-zone tasks; Claude
reviews them.

## Assumptions
- From the Codex docs (checked 2026-12-20): `workspace-write` keeps `.git` read-only, including the
  folder a worktree's `.git` file points to; a `prefix_rule` with `decision = "allow"` runs the command
  outside the sandbox without asking; rules load from `~/.codex/rules/`. The docs do not say whether
  `codex exec` reads rules (criterion 1 checks it).
- A prefix rule matches the start of the command, so the rule for an absolute script path also allows
  any arguments. The wrapper's own refusals are the control for arguments.

## Open questions
None. The spike may reopen the approach.

## Relevant files
Files the builder should read first, beyond the claimed ones (interfaces, callers, fixtures).

## Depends on
Task IDs whose work this builds on, and what it uses from them. Mirror the Depends column in TASKS.md.

## Interfaces and contracts
API shapes, schemas, file formats that other tasks depend on. Written before building.

## Tasks and claims
Each task, the folders it claims, and which of them are critical zones.

## Tests
Test files or cases that prove the criteria, new or existing.

## Threat model (critical only)
What could go wrong, and which check catches it.
