# Spec: log-row check and delegation smoke test

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Make `plan.py --archive` refuse a task that has no log rows, because logging was the item leads
skipped most in the `LEAD.md` trim comparison (5 of 6 new runs, 1 of 2 old runs). Then test the
trimmed `LEAD.md` on the path the comparison never reached: a task that `plan.py` sends to a builder.
Planned in the claude.ai project on 2026-12-20, from `docs/lead-trim-results.md`.

## Acceptance criteria
Log-row check:
1. `plan.py --archive <task-id>` refuses, and changes nothing, when `.workflow/log.csv` has no row
   with that `task_id`. The message names the file and says to log the task first
   (`procedures/logging.md`).
2. It also refuses when `.workflow/runs.csv` has no row with that `task_id` and role `lead`. The
   message gives the `telemetry.py record-run --role lead` command form.
3. A row whose numbers are all `unavailable` counts as logged. The check tests that the rows exist,
   not what they hold.
4. A task already archived still returns "already archived; nothing changed", with or without rows.
5. Each refusal has a test that fails on a real violation, written and seen failing before the check.
   Existing `--archive` tests are given the rows they now need; none are deleted.

Wording:
6. `LEAD.md` step 4 of "Every task" and `procedures/logging.md` name the refusal. `LEAD.md` does not
   grow by more than 15 words, and the two `LEAD.md` copies still differ only in paths
   (`test-lead-rules.py`). `docs/lead-rules.md` lists the logging rule as a `check`.

Small fix (handoff follow-up from the trim):
7. When `plan.py --brief --check` exits non-zero with no `missing` lines (for example an uncaught
   exception), `agent-run.py` shows `plan.py`'s stderr, not an empty "builder brief is incomplete:".
   A test covers it.

General:
8. The full test command passes. `docs/decisions.md` has an entry for the check.

## Real-result check
1. On a smoke project, run `plan.py --archive` for a merged task with no log rows, then with only a
   `log.csv` row, then with both. Keep the three outputs.
2. Delegation smoke test: a fresh smoke project from `main`, using the trim comparison harness
   (`~/Projects/agent tests/smoke-prompt.txt` and the lead's scratch scripts, if kept; otherwise
   rebuild them from the protocol in `docs/lead-trim-results.md`).
   - The smoke task must leave the direct path: two subtasks, and at least one is tier 2 or claims
     three or more files. Confirm with `plan.py` before any lead run.
   - 2 runs with a Claude lead (Sonnet, effort medium, as in the trim comparison) and the new
     `LEAD.md`. No old `LEAD.md` runs.
   - Score the same 9-item checklist as the trim comparison. Pass bar, fixed before the runs: items
     2 to 4 (`route.py` before each delegation, worktrees next to the project on `feat/<task-id>`, a
     brief with no `missing` line) are met in both runs, and items 8 and 9 (log rows, archive) are
     met in both runs.
   - If the bar is missed, record which item and why, and stop: no `LEAD.md` rewording in this spec.
   Save the outputs and scorecard in `docs/log-row-check-results.md`.

## Out of scope
- The Codex lead problem (the `workspace-write` sandbox makes `.git` read-only). Its own spec next.
- The other three deferred check ideas (critical tasks at least tier 2, no Haiku for critical tasks,
  cross-provider review for tier 2 own-provider tasks).
- Checking the content of log rows (column values, token figures).
- A blinded judge pass and old-versus-new comparison runs.
- Any change in `hooks/`, `.githooks/`, `install.sh` or settings files.

## Constraints
- No new dependencies. Changes stay in `scripts/`, procedures, `LEAD.md` and docs: no critical zone.
- No escape flag for the check: an `unavailable` row is the way to log a task with no readings.
- Pasted shell commands for the user have no `#` comments (zsh).
- Smoke runs use cached search only.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): check in before the smoke runs (they use
allowance) and with the scorecard.
Pace (speed or economy at equal quality): economy.
Learning (on or off): off
Web (cached or off): cached
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding):

## Assumptions
- Logging comes before archiving in the current procedure, so the check fits the existing order.
- Every task has a lead row in `runs.csv`, including tasks the lead did itself (`logging.md`).
- Delegated builder runs in the smoke test go through `agent-run.py`, which writes their `runs.csv`
  rows itself.

## Open questions
None.

## Relevant files
- `scripts/telemetry.py` (`record-run` arguments, CSV headers), `.workflow/log.csv` and
  `.workflow/runs.csv` (headers), `scripts/test-lead-rules.py` (how `check` rows are verified).

## Depends on
- T-45 depends on T-43: the wording names T-43's refusal and its test names.
- T-46 depends on T-43, T-44 and T-45: it runs the merged feature.

## Interfaces and contracts
- The check reads `<root>/.workflow/log.csv` and `<root>/.workflow/runs.csv` with `csv.DictReader`.
  A row counts when its `task_id` equals the task ID (and, in `runs.csv`, its `role` is `lead`).
  A missing file or column counts as no row. Values are not checked.
- The check runs only while the task is still in `TASKS.md`, after the branch checks and before any
  write. Refusals exit 2 with `plan.py: <task-id>: ...; nothing changed` on stderr, as the other
  `--archive` refusals do.
- `agent-run.py`: exit 1 from `plan.py --brief --check` with `missing` lines on stdout stays "builder
  brief is incomplete"; any other non-zero exit, or exit 1 with empty stdout, shows `plan.py`'s stderr.

## Tasks and claims
- T-43: `scripts/plan.py`, `scripts/test-plan.py`. Criteria 1-5. No critical zone.
- T-44: `scripts/agent-run.py`, `scripts/test-agent-run.py`. Criterion 7. No critical zone.
- T-45: both `LEAD.md` copies, `procedures/logging.md`, `docs/lead-rules.md`, `docs/decisions.md`.
  Criteria 6, 8. No critical zone.
- T-46: `docs/log-row-check-results.md`. Real-result check 1 and 2. No critical zone.

## Tests
- `scripts/test-plan.py` `Archive`: refusal without a `log.csv` row, refusal without a lead
  `runs.csv` row (a builder row alone does not count), `unavailable` rows accepted, already archived
  task without rows. Existing archive tests write both rows in `setUp`.
- `scripts/test-agent-run.py`: `plan.py --brief --check` exit 1 with empty stdout shows its stderr.
- `scripts/test-lead-rules.py` checks the new `check` row and the two `LEAD.md` copies.

## Threat model (critical only)
What could go wrong, and which check catches it.
