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
To be filled by the lead.

## Depends on
To be filled by the lead.

## Interfaces and contracts
To be filled by the lead.

## Tasks and claims
To be filled by the lead.

## Tests
To be filled by the lead.

## Threat model (critical only)
Not critical: no critical zone files, and archiving is reversible in Git.
