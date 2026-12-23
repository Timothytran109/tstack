# Spec: review lead code, small-change path, defect counts

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Three rule changes from the 2026-12-22 workflow analysis in the claude.ai project:
- Code the lead writes itself gets an independent review.
- Small changes skip steps that cost more than the change.
- `defects_later` gets filled in, so the log can show whether the workflow improves quality.

Evidence, from `.workflow/log.csv`, `.workflow/runs.csv` and PR #49:
- Reviews covered 7 of the lead's own tasks, and 3 got a FAIL. None of the 22 reviewed Codex builds did.
  The 12 tasks the lead did itself since 2026-12-14 had no review. Small sample.
- The Playwright CLI version update took 3 tasks, a spec, a probe and 147 changed lines.
- `defects_later` is empty in all 60 rows, although 3 of 6 probes found defects.

## Acceptance criteria
Review of the lead's own code:
1. A task the lead does itself needs an independent review when its claim has any file that is not
   Markdown. This covers direct tasks and builder-path tasks with a logged `override:`. Documentation-only
   tasks need none. `plan.py` prints this in the task's review line.
2. `plan.py --archive` refuses such a task while its `verdict` in `log.csv` is empty or `none`, and says
   what to do. One review may cover several of the lead's tasks in a feature; each row gets the verdict.
3. The reviewer comes from the other provider. If that provider is unavailable (out of allowance or not
   reachable), a non-critical task gets a reviewer from the same provider in a fresh session instead.
   The verdict names it: `PASS (same provider: sonnet)`. This also applies to probes and to the tier 2
   same-provider rule.
4. For a critical task, the user chooses when either provider is unavailable: the other provider does the
   job, or the work waits. Today this rule covers only a missing Claude reviewer; it now also covers a
   missing Sol builder.

Small-change path:
5. A change is small when all of these hold: tier 0, not critical, one or two named files, and it only
   changes text or a version number, not logic. A dependency file is never small, because the hook makes
   it critical.
6. A small change needs one task and no spec, review or probe. It keeps the feature branch, the full test
   command, one check of the real result, the log rows and archiving.
7. The lead marks it with `small: <reason>` in `path_reason`. `plan.py --archive` accepts the mark only for
   a non-critical tier 0 task with one or two named files. If the change grows, the lead stops and uses the
   normal path.

Defect counts:
8. `defects_later` counts defects found in a task after it was archived. Blank means nobody has checked.
   `0` means a probe or later work checked it and found none.
9. After a probe, the lead confirms the findings, then sets `defects_later` for every task the probe
   covered. Each defect counts for the task that caused it. `plan.py --archive` refuses the probe task
   while a task of the same spec still has a blank value.
10. The bug-fix playbook adds one to `defects_later` for the task that caused the bug, when it is known.
11. Old rows stay blank. Nobody guesses past values.

General:
12. The procedures, the lead rule map and `docs/decisions.md` match these rules. Both `LEAD.md` copies grow
    by at most 40 words; detail goes in procedures or a `small-change.md` playbook.
13. The full test command passes. Each new refusal has a test that failed before the change.

## Real-result check
On a smoke project, with the output saved in `docs/review-small-defects-results.md`:
1. A lead code task with verdict `none`: archive refuses. With a verdict: it archives.
2. A lead documentation task with verdict `none`: archives.
3. A `small:` version change from start to finish, with the number of tasks and changed lines. A `small:`
   mark on a tier 1 task: archive refuses.
4. A probe task while a covered task has a blank `defects_later`: archive refuses. After filling it in: it
   archives.

## Out of scope
- Recording the lead's own tokens.
- Running tests automatically on GitHub.
- Changing when delegated tasks need a review.

## Constraints
- Checks live in `plan.py`, not in new always-loaded instructions. Leads skipped logging steps that were
  only written down (`docs/lead-trim-results.md`).
- No new log columns, scripts or dependencies.
- `plan.py` keeps working for projects with older log rows.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): report at the end
Pace (speed or economy at equal quality): economy
Learning (on or off): off
Web (cached or off): off
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding): Sonnet for every helper (builder, reviewer, probe), because
Codex allowance has run out (2026-12-22). Criterion 3 applies to this feature's own reviews.

## Assumptions
- A claim's file names are enough to tell documentation from code. A Markdown file that agents follow as
  instructions counts as documentation here.
- A probe task can be recognized from its task row. The lead chooses how.

## Open questions
None.

## Relevant files
`scripts/plan.py` (`refuse_unlogged`, `not_direct_reason`, the `review` line in `plan`),
`scripts/test-plan.py` (class `Archive`, its `setUp`), `procedures/review.md`, `procedures/logging.md`.

## Depends on
None.

## Interfaces and contracts
Used by both tasks. All checks run in `plan.py --archive`, before any file is written, and exit 2.
- The lead did a task itself when `runs.csv` has no `builder` or `rescuer` row for it, or when any of its
  `log.csv` rows has a `path_reason` starting with `override:` (a builder failed and the lead finished it).
- Documentation only: the claim has at least one glob and every glob ends in `.md`, ignoring case. A folder
  or `docs/**` is not.
- Reviewed: the task's last `log.csv` row has a `verdict` that starts with `PASS` or `FAIL`. So `none`,
  empty, `unavailable` and `rejected: ...` are not reviews.
- Small: the last row's `path_reason` starts with `small:`. Allowed only when the task is tier 0,
  `not_direct_reason` returns nothing, and the claim lists at least one file and no folder. An invalid mark is refused whoever did the task. A valid mark
  removes the review need.
- Probe task: its `What` cell starts with the word `Probe`, in any case, as all earlier ones do. It covers the finished
  or open tasks with the same spec path, a lower task number and a `log.csv` row, except other probes. The
  last row of each needs a whole number in `defects_later`. Later task numbers are fixes for the probe's
  own findings, which the probe did not check.
- `review` line in the plan:
  - critical and tier 2 or 3: unchanged.
  - direct, not documentation only: `required (the lead's own code), unless logged as small: <reason>`
    with the part after the comma only at tier 0.
  - direct, documentation only: `not required (documentation only)`.
  - other tier 0 and 1 tasks: `as LEAD.md says for tier 0 and 1`, plus `; required if you do it yourself`
    when the claim is not documentation only.

## Tasks and claims
- T-62: checks and tests in `scripts/plan.py`, `scripts/test-plan.py`. Criteria 1, 2, 5, 7, 9, 13.
- T-63: rule text. Criteria 3, 4, 6, 8, 10, 11, 12. The lead writes it, with a logged override.
- T-64: probe, tests only in `scripts/test-plan.py`.
- T-65: refuse a `small:` mark on a claim with no file or with a folder. Criterion 7. Found by the second review.
No critical zones.

## Tests
In `scripts/test-plan.py`: `test_lead_code_without_a_review_is_refused`,
`test_lead_documentation_needs_no_review`, `test_small_change_needs_no_review`,
`test_small_mark_outside_its_limits_is_refused`, `test_probe_waits_for_defect_counts`, and
`test_review_line_names_the_leads_own_code`.

## Threat model (critical only)
Not critical: no critical zone files, and archiving is reversible in Git.
