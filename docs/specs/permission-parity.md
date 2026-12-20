# Spec: permission parity

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Give each role the same permissions on Claude and Codex: lead, builder, reviewer. Builders on both
providers commit their own checkpoints, because tasks will get bigger. Replaces the earlier
`codex-lead.md` approach (a git wrapper for the lead). Planned in the claude.ai project on 2026-12-20.

Today the leads and builders differ. A Claude lead runs in auto mode with a deny list; a Codex lead
runs in the sandbox and asks for each git step (11 to 12 approvals for the path override feature). A
Claude builder commits; a Codex builder cannot, because the `workspace-write` sandbox keeps `.git`
read-only.

## Acceptance criteria
Spike (first task; nothing else starts until Tim sees its result):
1. On Tim's Mac, a short test shows whether a Codex builder run (`codex exec --sandbox
   workspace-write`, as `agent-run.py` starts it, in a task worktree) can commit when given a Codex
   config override that makes only the repository's git data writable (the worktree's git folder and
   the main repository's `.git` it shares). It also shows whether the claims hook runs on that commit,
   and that nothing else in the sandbox changed (network still off, other folders still read-only).
   Exact commands and output go in `docs/permission-parity-results.md`. If Codex refuses the override,
   stop and report: the fallback is that the lead commits for both providers, which Tim decides.

Builders:
2. Codex builders commit on `feat/<task-id>` like Claude builders. `roles/builder.md` gives both
   providers the same commit rules, and `agent-run.py` passes the override from criterion 1.
3. Both builders commit after each verified step, with the task's tests passing at that commit, and
   never amend, force, push, or commit on another branch.
4. After every builder or rescuer run, `agent-run.py` runs `.githooks/pre-commit --check-range` on the
   worktree and rejects the run (non-zero exit, `rejected` in `runs.csv`) on a failure. This catches a
   commit that skipped the hook. A test shows it rejecting such a commit.

Leads:
5. Codex lead sessions use Codex's "Approve for me" (Auto-review), the counterpart of Claude's auto
   mode. `SETUP.md` says how to turn it on.
6. Codex gets the same deny list as `config/claude-settings-snippet.json`: no hook bypass
   (`--no-verify`), no force-push, no push to `main`, and no reading `.env` files. `install.sh global`
   installs it (Codex rules in `~/.codex/rules/`, plus a permission setting for `.env` if Codex
   supports one). Where Codex cannot express a rule exactly (for example a prefix rule that cannot
   match `--no-verify` at any position), `docs/permissions.md` says so and names the check that
   covers the gap (criterion 4 for builders; the lead's `--check-range` before each merge).
7. A test fails when the Claude deny list and the Codex one stop covering the same commands.

Documentation:
8. `docs/permissions.md` has one table: each role (lead, builder, reviewer, researcher) on each
   provider, with these columns: edit files, run commands, network, web search, commit, push. It lists
   the differences that stay, with the reason:
   - A Claude researcher has no cached web search, so each run needs Tim's live-search approval.
   - A Claude reviewer cannot run commands; a Codex reviewer runs read-only commands in a read-only
     sandbox.
   - Any difference the spike forces.
9. `README.md`'s sandbox note matches the new rules and still says never to turn the sandbox off.
   `codex-lead.md` gets one line at the top saying it is replaced by this spec.

General:
10. The full test command passes. `docs/decisions.md` has an entry, with the options not taken: only
    the lead commits (no checkpoints), and the lead's git wrapper from `codex-lead.md`.

## Real-result check
1. The spike's output (criterion 1).
2. On a smoke project, a Codex builder run through `agent-run.py` that makes at least 2 checkpoint
   commits on `feat/<task-id>`, with the hook's output on each.
3. On a smoke project, a builder commit made with `--no-verify` that touches a file outside the claim:
   `agent-run.py` rejects the run. Keep the output.
4. Each Codex deny rule refusing its command once. Keep the outputs.
5. One Codex lead session with "Approve for me" on a real small feature (Tim's choice), run by Tim.
   Record what it approved, blocked, or still asked Tim about.
Save everything in `docs/permission-parity-results.md`.

## Out of scope
- Windows. Test it on the PC later.
- Unattended Codex lead runs (`codex exec` as lead).
- Builders pushing, or any network for Codex builders.
- Making the researchers' web search the same (the providers differ).
- Changing reviewer permissions.

## Constraints
- Never `danger-full-access`, never turn the sandbox off, and loosen the Codex builder sandbox only
  for the repository's git data.
- No new dependencies.
- Critical zone (`install.sh`, settings files): the lead writes the threat model, Sol (high) builds
  those tasks, Claude reviews before merge.
- Pasted shell commands for Tim have no `#` comments (zsh).

## Maturity
standard, with the critical-zone review and a threat model (builders gain write access to git data).

## Run settings
Check-in level (involvement, authority, reporting): check in after the spike, and with the results.
Pace (speed or economy at equal quality): economy.
Learning (on or off): off
Web (cached or off): cached
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding): Sol (high) builds the critical-zone tasks; Claude
reviews them.

## Assumptions
- From the Codex docs (checked 2026-12-20): `workspace-write` keeps `.git` read-only unless a
  permission rule overrides it, and Codex may reject a write rule the platform cannot enforce; rules
  in `~/.codex/rules/` can mark a command `forbidden`; a prefix rule matches the start of a command.
- Claude's deny list in `~/.claude/settings.json` applies to Claude builders, reviewers and
  `claude -p` runs as well as the lead.
- A task worktree's commits write to the main repository's `.git` folder (shared objects), which is
  outside the worktree. The spike checks what the override must cover.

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
