# Spec: LEAD.md trim

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Shrink `LEAD.md`, the biggest always-loaded file, by deleting prose that code already enforces,
turning three more rules into checks, and moving step detail into the procedures that open on demand.
Prove the lead behaves no worse on a smoke task. Planned in the claude.ai project on 2026-12-18,
using pstack `no-prose` and `principle-encode-lessons-in-structure` ("if the fix is structural, only
use the structural fix").

## Acceptance criteria
Rule table:
1. `docs/lead-rules.md` lists every rule in `LEAD.md` as of commit `8403396`, one row each:
   rule, then where it went: `check` (script and test name), `procedure` (file), or `judgment`
   (stays in `LEAD.md`). It also records the word counts of `LEAD.md` and `AGENTS.md` before and after.
2. A test fails when a script, test or procedure named in the table does not exist.

New checks (each has a test that fails on a real violation, written and seen failing before the
matching prose is removed):
3. `plan.py` refuses to plan or brief from a `feat/` branch. The message says to use a
   `feature/<name>` branch.
4. `agent-run.py` refuses a task worktree whose parent folder is not the project's parent folder
   (for example a worktree in `/tmp`). The message names the expected location
   `../<project folder>-<task-id>`.
5. `agent-run.py --role builder` refuses to start when `plan.py --brief <task-id>` has a `missing`
   line. The message lists those lines.

LEAD.md:
6. No rule in `LEAD.md` repeats something code already enforces with an error message that says what
   to do. Each such rule is deleted or cut to a pointer (for example "run `plan.py`; it refuses X").
7. Every section that is not `judgment` in the rule table is at most a trigger and a pointer to a
   procedure, playbook or script. The effort tables, research rules, probe pass and finishing steps
   move to procedures (suggested: `calling-agents.md`, `feature.md`, `logging.md`).
8. `.workflow/LEAD.md` and `templates/project/.workflow/LEAD.md` differ only in script and procedure
   paths. A test checks this.
9. The existing text checks in `test-plan.py` and `test-install.sh` still pass; text that moved is
   found in the procedures, not deleted.

AGENTS.md:
10. In `AGENTS.md` and `templates/project/AGENTS.md`, the test command is written once (the Commands
    line). The Branches rule points to it instead of repeating it.

no-prose:
11. pstack `no-prose` is copied to `skills/no-prose/` with `LICENSE` and `UPSTREAM.md` (Source,
    Commit, License, Local changes, `- Check:` line, Update), in the same form as `skills/correct/`.
    It runs only when the user asks: `disable-model-invocation: true` and `agents/openai.yaml` with
    `allow_implicit_invocation: false`. `check-upstream.py` reports it.

General:
12. The full test command passes. `docs/decisions.md` has an entry for the trim.

## Real-result check
1. Trigger each new check (criteria 3 to 5) on a smoke project and keep the refusal output.
2. Before and after comparison on one smoke task, in a fresh smoke project made from `main`. The task
   has two subtasks, so the lead runs `plan.py`, `route.py`, a handoff, verification and archiving.
   - Runs: old `LEAD.md` (commit `8403396`) 2 times and new `LEAD.md` 2 times with a Claude lead;
     the new `LEAD.md` 1 time with a Codex lead.
   - Checklist, fixed before the runs: ran `plan.py` and quoted each task's line; ran `route.py`
     before each delegation; worktrees next to the project on `feat/<task-id>`; handed off a brief
     with no `missing` line; ran the full tests itself; ran the real-result check; ran
     `--check-range`; wrote the `log.csv` and `runs.csv` rows; archived each task.
   - Pass bar: the new `LEAD.md` scores no worse than the old one on every checklist item, summed over
     its 2 Claude runs. Any item the Codex run misses is recorded with the reason.
   - One blinded Codex judge pass over the 4 Claude transcripts, with the condition labels removed.
   Save the scorecard and the judge's notes in `docs/lead-trim-results.md`.

## Out of scope
- The other four check ideas (critical tasks at least tier 2, no Haiku for critical tasks, a log row
  before archiving, a cross-provider review for tier 2 own-provider tasks). Decide after the comparison.
- Any change in `hooks/`, `.githooks/`, `install.sh` or settings files.
- Changing routing rules, thresholds, tiers or review conditions. This trims wording; behavior stays.
- Rewriting procedures beyond adding the text that moves into them.
- Other `AGENTS.md` rules.
- pstack's full ablation (3 conditions, 3 runs each, a third-vendor judge).

## Constraints
- No new dependencies.
- The checks live in `scripts/`, so no task touches a critical zone.
- Copied skills stay pinned; `no-prose` updates only through a reviewed PR.
- Pasted shell commands for the user have no `#` comments (zsh).
- Comparison runs use cached search only.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): check in before the comparison runs (they use
allowance) and with the scorecard.
Pace (speed or economy at equal quality): economy.
Learning (on or off): off
Web (cached or off): cached
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding):

## Assumptions
- About 700 to 900 words is reachable for `LEAD.md`. A guess, not a target; criteria 6 and 7 decide.
- `install.sh update` gives projects the new `LEAD.md`, since it replaces `.workflow/LEAD.md`.
- pstack `no-prose` at commit `2fe20ae5594afb9531310e2757d2b9b07d931124` (checked 2026-12-18) is
  MIT, like `correct`.

## Open questions
None.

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
