# Spec: visible path override

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Let the lead do a task itself when `plan.py` sends it to a builder, but only as a recorded decision.
In the log-row check smoke test, one of 2 leads built a builder-path task itself (a fair call for a
tiny task), and nothing in `log.csv` showed it. Planned in the claude.ai project on 2026-12-20, from
`docs/log-row-check-results.md`.

## Acceptance criteria
Check:
1. `plan.py --archive <task-id>` refuses, and changes nothing, when all of these hold: the path
   `plan.py` computes for the task is a builder path (single, parallel or dependency-aware),
   `.workflow/runs.csv` has no row for the task with role `builder` or `rescuer`, and the task's
   `log.csv` row has a `path_reason` that does not start with `override:`. The message says to either
   delegate the task or log `override: <reason>` in `path_reason`.
2. The path comes from the task's row and claims, the same way the plan computes it, not from the
   `path` column the lead wrote. So writing `direct` in `path` does not pass the check.
3. Tasks on the direct path, tasks with a builder or rescuer run, and already archived tasks behave
   as today.
4. Each refusal has a test that fails on a real violation, written and seen failing before the check.
   Existing `--archive` tests are given what they now need; none are deleted.

Wording:
5. `LEAD.md` step 2 of "Every task" says the lead may do a builder-path task itself only with
   `override: <reason>` in `path_reason`. `LEAD.md` grows by no more than 15 words. The two `LEAD.md`
   copies still differ only in paths. `procedures/logging.md` documents `override:`, and
   `docs/lead-rules.md` lists the rule as a `check`.
6. The finishing step in `procedures/logging.md` says `HANDOFF.md` names the PR as "open for review"
   and never states whether it is merged (the last two handoffs said "Not merged" after the merge).

General:
7. The full test command passes. `docs/decisions.md` has an entry.

## Real-result check
On a smoke project with a builder-path task merged into the feature branch, run `plan.py --archive`
three times: no builder run and no `override:` (refused), then `override: <reason>` in `path_reason`
(archived), and, on a second task, a `runs.csv` builder row and no `override:` (archived). Keep the
outputs and `git status` after each. Save them in `docs/path-override-results.md`.

## Out of scope
- Changing how `plan.py` picks paths (for example the 3-file threshold).
- Lead smoke runs: the check gives the same answer every time, so the real-result check covers it.
- Checking that the override reason is good. The user reads it in the log.
- The Codex lead work (its own spec).
- Any change in `hooks/`, `.githooks/`, `install.sh` or settings files.

## Constraints
- No new dependencies. Changes stay in `scripts/`, procedures, `LEAD.md` and docs: no critical zone.
- No flag to skip the check.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): report at the end.
Pace (speed or economy at equal quality): economy.
Learning (on or off): off
Web (cached or off): off
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding):

## Assumptions
- A probe pass task runs through `agent-run.py --role builder`, so it has a builder row.
- The task row and claims are still in `TASKS.md` and `claims.md` when `--archive` runs, so the path
  can be computed then.

## Open questions
None.

## Relevant files
See `scripts/plan.py` for parse_task, not_direct_reason and refuse_unlogged.
See `scripts/test-plan.py` for the archive CLI fixtures and `scripts/test-lead-rules.py` for rule references.

## Depends on
No prior active tasks. T-50 uses T-49's test name for the rule inventory.

## Interfaces and contracts
Use the planner's not_direct_reason on the active task and its claims. All builder paths share
this predicate. Match CSV task IDs and roles exactly. Check the literal prefix in path_reason.
Keep the existing log and lead checks and refuse before any writes.

## Tasks and claims
- T-49 covers scripts/plan.py and scripts/test-plan.py.
- T-50 covers both LEAD.md copies, procedures/logging.md, docs/lead-rules.md and docs/decisions.md.
- T-51 records the smoke check in docs/path-override-results.md.
No critical zones.

## Tests
Exercise the archive CLI with real Git fixtures. Assert exit status, guidance and unchanged bytes
on refusal, including a misleading direct log. Check overrides and builder and rescuer runs.
Run the lead rules suite, measure word growth and run the full project command.
