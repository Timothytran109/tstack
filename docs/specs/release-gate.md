# Spec: release gate and stage allowance check

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Two checks from the Phase 6 analysis of the usage tracker (2026-12-30, claude.ai project):
- **Release gate:** a second provider reviews the whole app, and passes it, before real data goes online.
- **Stage allowance check:** the user learns what a low allowance will cost before a stage starts, not in the middle of it.

Evidence, from the usage tracker's `log.csv`, `runs.csv` and `docs/decisions.md`:
- Real usage went online on 2026-12-28. The first Codex review of six merged tasks came the next day: FAIL, with 1 high,
  5 medium and 4 low findings.
- Codex ran out during stage 3. The user had already chosen to keep building below 30%, so the 30% rule alone would not
  have prevented it. After that, Claude built and reviewed critical tasks.
- One project is a small sample. Astra also saw the finished app, while the earlier reviews saw one task each.

## Acceptance criteria
Release gate:
1. The gate applies before an app first goes online with real data, and before each later release of it, when the app has a
   public address, a sign-in or private data. It does not apply to prototypes, local-only tools or sample data.
2. The reviewer sees the whole app, not one task: the spec, all code, and the test and real-result output. If one
   provider built every task, the other one reviews. If both built, the lead picks the provider that built less of the
   critical code, and gives its reason in one line.
3. `plan.py --release <spec path>` prints `READY` and exits 0 only when the last release review of that spec passed, is
   independent (criterion 2), and no code changed after the reviewed commit. Otherwise it prints `NOT READY`, every reason
   and the next step, and exits 2.
4. After a FAIL, the confirmed findings are fixed and a new release review runs. A review after a fix, or for a later
   release, may cover only the changes since the last reviewed commit, plus the open findings.
5. The lead shows the user the command's output when it asks for approval to go online. `READY` never replaces that approval.
6. The user can go online without `READY`. The lead first says in plain words what was not checked, then records the
   choice in the project's `docs/decisions.md`. The command still prints `NOT READY`.
7. If the reviewing provider is out of allowance, the release waits, or the app runs with sample data. A review by the
   provider that built every task does not count.

Stage allowance check:
8. Before each stage of a spec, or before the first wave if the spec has no stages, the lead reads both allowance windows of
   both providers. It lists the builds and reviews the stage needs from each provider.
9. If a needed provider has 30% or less left in either window, or its reading is unavailable, the lead stops before the
   stage. It names what could go wrong, for example "Codex may run out, and then nobody independent reviews sign-in". The
   user chooses: wait for the reset, change who builds, or go on. An unavailable reading is never guessed.
10. The lead records the readings and the choice in `HANDOFF.md`. "Go on" covers building only. It does not switch off
    the release gate.

General:
11. The rules are in `procedures/release.md`, which the lead opens only at these two moments. Each `LEAD.md` copy grows by at
    most 40 words. The Full Self-Coding procedure, `docs/lead-rules.md` and `docs/decisions.md` match.
12. The full test command passes. Each refusal in criterion 3 has a test that failed before the change.

## Real-result check
Save the output in `docs/release-gate-results.md`:
1. In a smoke project, run `plan.py --release` with no review, a FAIL, a PASS from the provider that built every task, a PASS followed by a
   code change, and a valid PASS. Only the last one prints `READY`.
2. Run the gate once on the usage tracker, on the branch that will move to the mini PC, with a real release review.

## Out of scope
- Estimating what a stage will cost. The log has too few usage percentages for that. Fixing the log is the next spec.
- Blocking a deployment technically. The command reports; the lead and the user decide.
- New log columns, scripts, dependencies or agent roles.
- Changing when single tasks need a review.

## Constraints
- The release result is checked by a command, because leads skipped steps that were only written down
  (`docs/lead-trim-results.md`).
- Projects without a release review keep working as they do today.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): report at the end
Pace (speed or economy at equal quality): economy
Learning (on or off): off
Team (lead decides; lead; lead + builder; lead + builder + reviewer; lead + builders + reviewers): lead + builder + reviewer
Web (cached or off): off
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding): Sol builds and Sonnet reviews. If Claude builds, Sol or Astra reviews.

## Assumptions
- The lead can tell when an app goes online with real data. No script can detect that.
- The builder rows in `runs.csv` show who built each task.

## Open questions
None.

## Relevant files
`scripts/plan.py` (`task_rows`, `is_probe`, `read_completed_rows`, `git_ok`, `main`), `scripts/test-plan.py` (class
`Archive`), `scripts/agent-run.py` (the `--task` check), `procedures/review.md`, `procedures/full-self-coding.md`, `procedures/playbooks/feature.md`.

## Depends on
None.

## Interfaces and contracts
**Records.** A release review has no task row and no claim. Its ID is `release-<spec file name without .md>`, for example
`release-usage-tracker`. Each review adds:
- a `runs.csv` row with that ID and role `reviewer`, which `agent-run.py --role reviewer` writes. Today the runner accepts only
  `T-<number>` IDs. It must also accept `release-<name>`, for the reviewer role only. The worktree is a detached
  checkout of the reviewed commit, next to the project: `../<project folder>-release-<name>`;
- a `log.csv` row with that ID, no builder, and the verdict `PASS (commit <hash>)` or `FAIL (commit <hash>)`.
  `PASS-WITH-NOTES (commit <hash>)` also passes. The hash has at least 7 characters.

**`plan.py --release <spec path>`** changes no file. It reads the last `log.csv` row and the last reviewer run with the ID.
Print every reason that applies, one on each line:
| Reason | Condition |
|---|---|
| no release review | no `log.csv` row, or no reviewer run with result `done` |
| last review did not pass | the verdict does not start with `PASS` |
| not independent | the reviewer's provider built every one of the spec's tasks |
| reviewed commit unknown | no hash in the verdict, or the commit is not an ancestor of `HEAD` |
| code changed since the review | `git diff --name-only <hash>`, against the working tree, lists a file other than `*.md`, `.workflow/` or `project-log/`. Name the files |

- Who built: tasks in `TASKS.md` and `project-log/tasks.md` whose `What` cell has the spec path, without probes. Each
  counts for the provider of its last `builder` or `rescuer` run with result `done`. A task with only a lead run
  counts for the lead's provider. With no such task, skip this reason and print a warning.
  The command does not check which provider built less of the critical code. That choice is the lead's.
- Exit 2 with a clear message for a missing spec file or outside a Git project. `--release` cannot be combined with
  `--brief` or `--archive`.

## Tasks and claims
- T-78: `--release` in `scripts/plan.py`, the release ID in `scripts/agent-run.py`, and tests for both. Criteria 3 and 12. Tier 2.
- T-79: the rules, in Markdown files only, written by the lead. Criteria 1, 2 and 4 to 11. Tier 1.
- T-80: probe of `--release`, tests only, after T-78 and T-79.
No critical zones.

## Tests
In `scripts/test-plan.py`: one test for each reason in the table, plus a valid PASS, a review of a fix after a FAIL, tasks
built by both providers, a Markdown-only change after the review, an uncommitted code change, and that the default plan and `--archive` ignore release rows.
In `scripts/test-agent-run.py`: a reviewer run accepts a release ID, and a builder run refuses it.

## Threat model (critical only)
Not critical: the command only reads files, and going online still needs the user's approval.
