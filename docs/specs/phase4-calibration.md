# Spec: Phase 4 Copilot estimator calibration (T-15)

## Goal
Find out whether the Copilot estimator's pre-execution output predicts what actually happens on a
task. Collect 12 paired records (estimate before, outcome after), then analyze them. This is
evidence collection only: routing, review, model and effort rules, and the estimator stay unchanged.

## Acceptance criteria
1. `project-log/copilot-calibration.csv` and `project-log/copilot-calibration-outcomes.csv` exist with
   the headers below and parse with Python's `csv` module.
2. This spec states the per-task protocol, the evaluation, and the expansion criteria.
3. No change to `agents/`, `scripts/copilot-estimate.sh`, `.workflow/LEAD.md`, `scripts/route.py`,
   `scripts/plan.py`, `hooks/`, or `.githooks/`.
4. The full AGENTS.md test command passes.

## Relevant files
`agents/copilot/estimator.agent.md` (output format), `scripts/copilot-estimate.sh`,
`.workflow/LEAD.md` (Logging, Effort, Context window), `.workflow/log.csv`, `.workflow/runs.csv`.

## Depends on
None. Builds on the log and run columns from PR 24 (T-13).

## Tests
Existing six suites. Header check: `python3 -c "import csv,sys; [next(csv.reader(open(f))) for f in sys.argv[1:]]" project-log/copilot-calibration*.csv`.

## Interfaces and contracts

Shared rules for both files: one row per task, keyed by `project` and `task_id`. No commas inside a
field; separate list items with `;`. Write `unavailable` for any measurement that was not read. Never
write 0 for a missing number. Never derive tokens from allowance percentages. Keep provider tokens and
usage-window percents in their own columns.

### `project-log/copilot-calibration.csv` (before work starts; append-only)
Rows are never edited after commit. A wrong row gets a new row with `notes` set to `supersedes <row>`
and the reason; the original stays.

| Column | Meaning |
|---|---|
| recorded_at | ISO 8601 UTC time the row was written |
| project | stable project name, for example `commit0-tinydb` or `multiagent-workflow` |
| task_id | task ID in that project |
| spec_path | spec file the estimator was given |
| spec_commit | commit holding that spec when the estimate ran |
| category | implementation, bugfix, test, refactor, docs, or other |
| human_size | S, M, or L, the human assessment, written before the estimate is seen |
| human_tier | 0 to 3, written before the estimate is seen |
| human_basis | one line: why that size |
| lead_tier_before_estimate | tier the lead would pick without the estimate |
| est_size | estimator `Size` |
| est_tier | estimator `Tier` (stands in for difficulty) |
| est_tier_reason | estimator's one-line tier reason |
| est_context | estimator `Context` |
| est_likely_files | estimator `Likely files`, `;`-separated |
| est_raw_path | path of the verbatim output file |
| est_model | model as Copilot reports it, else `unavailable` |
| est_effort | reasoning effort as Copilot reports it, else `unavailable` |
| est_cli_version | `copilot --version` |
| est_seconds | wall time of the estimator call |
| est_copilot_usage | usage stats as Copilot prints them, else `unavailable` |
| planned_path | direct, single, parallel, or dependency (from `plan.py`) |
| planned_tier | tier used for the task |
| planned_builder | provider model effort |
| influenced | `no`, `tier_raised`, `context_split`, or `other: <why>` |
| notes | free text, no commas |

Raw output: `project-log/calibration/<project>-<task_id>.txt`, the estimator's full stdout and
stderr, unedited.

### `project-log/copilot-calibration-outcomes.csv` (after the task ends)

| Column | Meaning |
|---|---|
| completed_at | ISO 8601 UTC |
| project, task_id | same keys as the estimate row |
| status | done, partial, blocked, or abandoned |
| log_ref | path of the `log.csv` that holds the task's row (minutes, retries, tests, verdict, tokens, `*_pct`) |
| actual_path | path the task really took |
| actual_tier | tier it really ran at |
| agent_runs | count of the task's rows in `runs.csv` |
| rescue | yes or no |
| substantive_findings | review findings the lead confirmed at file and line or with a failing test |
| files_touched | count of files in the task's final diff |
| likely_files_hit | how many `est_likely_files` appear in that diff |
| scope_change | none, grew: <why>, or shrank: <why> |
| limitations | what was not measured or is distorted |
| elapsed_seconds | lead clock from builder start to the lead's test run (seconds; `log.csv` minutes are too coarse for short tasks) |
| benchmark_result | hidden benchmark check run by the lead: `resolved` or `unresolved` with FAIL_TO_PASS and PASS_TO_PASS counts, or `none` outside a benchmark |

Time, retries, tests, verdict, tokens, and window deltas are not copied here. The analysis joins
`log.csv` and `runs.csv` by project and task ID.

## Per-task protocol
1. Select the task from the agreed task set before any estimate is run. Do not invent work.
2. Write and commit the spec. Do not add the TASKS.md row yet.
3. Write the human size, tier, and basis, and the lead's own tier, in a file outside the repo, so the
   estimator cannot read them.
4. Run `scripts/copilot-estimate.sh <spec>` from the project folder, unchanged, with `time` and output
   saved to the raw file. Copilot picks its model. One run only; never rerun to replace an estimate.
5. Append the estimate row (copy in the step 3 values), then add the TASKS.md row and claim, and commit.
6. Run the task under the normal LEAD.md rules. If the estimate raised the tier or split the task,
   record it in `influenced`.
7. Log the task in `log.csv` and `runs.csv` as LEAD.md requires, then append the outcome row.

## Evaluation (after 12 complete pairs)
Descriptive statistics per field, and Spearman rank correlation (average ranks for ties):
- est_size vs minutes.
- est_tier vs retries, rescue, failure (status not done), and substantive_findings.
- est_context vs measured tokens, only where tokens are available for the same provider.
- human_size vs minutes, compared with est_size vs minutes.
- est_likely_files precision and recall against the final diff.
- Estimator overhead: est_seconds and est_copilot_usage per task.
Report rows with `influenced` other than `no` separately. Describe category, path, model, effort, and
review differences; with 12 tasks they cannot be controlled.

Expansion criteria (exploratory, not proof): 12 complete pairs; at least 9 with usable usage
measurements; est_size vs minutes Spearman at least 0.6; a meaningful relation between est_tier and
outcomes; evidence Copilot adds information beyond human_size. If they hold, propose 30 to 50 tasks.

## Out of scope
Changing routing, review, model or effort rules, the estimator prompt or wrapper, or adding agents.
Routing cost samples stay a separate measurement. The analysis script and `docs/phase4-results.md`
come later, after the data exists.

## Folders and zones
`docs/specs/`, `project-log/`, `.workflow/TASKS.md`, `.workflow/claims.md`. No critical zone.

## Done when
Both CSVs parse, the six suites pass, and the draft PR is open. Merge needs Tim's approval.
