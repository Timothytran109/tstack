# Phase 4 results: Copilot estimator calibration (12-task trial)

Date: 2026-12-10. Protocol: [docs/specs/phase4-calibration.md](specs/phase4-calibration.md).
Records: [estimates](../project-log/copilot-calibration.csv), [outcomes](../project-log/copilot-calibration-outcomes.csv),
raw estimator output in [project-log/calibration/](../project-log/calibration/). Numbers below come from
`python3 project-log/calibration/analyze.py`, which runs from a fresh checkout ([inputs](../project-log/calibration/README.md)). This is exploratory evidence, not proof.

## Verdict

The trial does not meet the expansion criteria. Copilot's size estimate tracked elapsed time about as
well as the human sizes did (Spearman 0.67 vs 0.66), but it added no information beyond them. Its tier
barely varied, and builder token usage could not be measured. I recommend not expanding to 30 to 50
tasks until builder tokens can be recorded (see "Before any expansion").

| Criterion (from the Phase 4 brief) | Result | Met? |
|---|---|---|
| 12 complete paired records | 12 of 12 | yes |
| At least 9 tasks with usable usage measurements | Builder tokens: 0 of 12. Codex 5-hour percent deltas: 7 of 12 (whole percents, 1 to 5). Copilot estimator usage: 12 of 12 | no |
| Size vs elapsed time Spearman at least 0.6 | 0.67 (n = 12) | nominally; see confounds |
| Meaningful relation between estimated difficulty and outcomes | Tier was 1 for 10 tasks and 2 for 2. Tier vs retries 0.40 (2 retries, 1 environmental); tier vs hidden-test success 0.12 (n = 9) | no |
| Copilot adds information beyond the human assessment | Copilot agreed with the human size on 4 of 12 and estimated smaller on 7. In the six tasks with independent annotator sizes, human size vs time was 0.48 and Copilot size vs time 0.39 | no |

## Trial setup

- Tasks, picked with seed 20261209 before any estimate ran:
  - 6 SWE-bench Verified pytest bug fixes, 2 per annotator label (S, M, L).
  - 2 SWT-bench Lite pytest test-writing tasks.
  - 4 Commit0 voluptuous module tasks, run in dependency order.
- Human sizes: the 6 SWE-bench sizes are the dataset's annotator labels. The other 6 were set by the lead (Claude) at Tim's request and are marked as such in `human_basis`. They were sealed at 23:15 UTC on 2026-12-09, before any estimate.
- Estimator: `scripts/copilot-estimate.sh`, unchanged, one run per task. Copilot chose `mai-code-2-flash` at medium effort for all 12 runs, read from its session log. The model was not pinned, as Tim asked.
- Builder: Codex Sol for every task, as Tim chose: medium effort for tier 1, high for tier 2. Claude Sonnet high reviewed tier-2 tasks.
- Scoring:
  - Bug fixes: hidden SWE-bench tests in the official images (x86, emulated).
  - SWT tasks: the builder's test fails on the base code and passes with the upstream fix.
  - voluptuous: the full suite of 149 tests.
- No estimate changed a plan (`influenced` = no for all 12). The lead's tier was never below Copilot's.

## Results

| Task | Category | Human | Copilot size / tier / context | Seconds | Retries | Outcome |
|---|---|---|---|---|---|---|
| pytest-7205 | bug fix | S | S / 1 / small | 86 | 0 | unresolved (F2P 1 of 10) |
| pytest-7521 | bug fix | S | S / 1 / small | 100 | 1 (sandbox) | resolved |
| pytest-7490 | bug fix | M | S / 1 / medium | 59 | 0 | resolved |
| pytest-7236 | bug fix | M | S / 1 / small | 57 | 0 | resolved |
| pytest-6197 | bug fix | L | S / 1 / small | 153 | 0 | resolved |
| pytest-5787 | bug fix | L | M / 1 / medium | 111 | 0 | resolved |
| SWT pytest-9359 | test | S (lead) | S / 1 / small | 32 | 0 | reproduces issue |
| SWT pytest-8906 | test | M (lead) | S / 1 / small | 36 | 0 | reproduces issue |
| voluptuous T-1 | implementation | S (lead) | M / 1 / small | 110 | 0 | partial (spec defect, see limits) |
| voluptuous T-2 | implementation | L (lead) | M / 2 / medium | 209 | 0 | 98 of 149 after T-2 |
| voluptuous T-3 | implementation | S (lead) | S / 1 / small | 36 | 0 | 103 of 149 after T-3 |
| voluptuous T-4 | implementation | L (lead) | M / 2 / medium | 140 | 1 (review fix) | 149 of 149 |

Seconds run from builder start to the lead's test run. They exclude AI review and the T-4 fix round, which took 42 seconds.

Spearman rank correlations (average ranks for ties):

| Pair | rho | n |
|---|---|---|
| Copilot size vs seconds | 0.67 | 12 |
| Human size vs seconds | 0.66 | 12 |
| Copilot tier vs seconds | 0.58 | 12 |
| Human size vs Copilot size | 0.46 | 12 |
| Copilot size vs seconds, pytest tasks only | 0.41 | 8 |
| Copilot size vs seconds, voluptuous only | 0.77 | 4 |
| Copilot size vs Codex 5-hour percent | 0.91 | 7 |
| Copilot context vs Codex 5-hour percent | 0.75 | 7 |

Other outputs:
- Likely files: 83% of the files Copilot named were touched (precision). Copilot named 96% of the files the builders touched (recall). This was the most accurate field.
- Overhead per estimate: median 20 seconds and 0.285 AI credits, 3.88 credits in total. Median builder time was 93 seconds, so the estimate added about a fifth of the build time.
- Reviews: five tier-2 tasks were reviewed. Three substantive findings were confirmed: two in voluptuous T-4, which were fixed in a second builder run, and one in SWT 8906, a narrow assertion that was left as is because the upstream fix passes it. Tier-1 tasks had no review under LEAD.md, so findings cannot be compared across tiers.

## Confounds and limits

- **Category drives the size correlation.** The voluptuous tasks were longer and were the only ones Copilot sized M. Within the pytest tasks, size vs time falls to 0.41.
- **Little variation.** Copilot never said L and never said tier 0 or 3. Both tasks the annotators rated 1 to 4 hours took under three minutes for the builder, and Copilot called one S and one M.
- **Review follows the lead's tier.** Findings exist only where the lead ran a review, so estimated difficulty vs findings is confounded with review policy.
- **Usage measurement.**
  - Builder tokens were not recorded: `unavailable` everywhere.
  - Codex window deltas are whole percents. Five are `unavailable`. In three (7521, 7490, 6197) Codex reported reset times 1 second apart within the same window. In one (7205) the start reading was 95 minutes old. In one (5787) the 5-hour window had no current reading at the start.
  - The Claude window deltas include the lead's own work.
- **Small n.** With 12 tasks and ties on 3-level scales, none of these correlations is statistically reliable.
- **Lead sizes are not human sizes.** Six of the 12 "human" sizes came from the lead.
- **Contamination.** SWE-bench and Commit0 are public, so the builder models may remember fixes. That would shorten build times.
- **Process issues.** These are recorded in each outcome's `limitations` field:
  - The first pytest-7521 attempt failed because the `codex:codex-rescue` forwarder runs Codex from the wrong folder. Its session log shows Codex running in the lead's checkout of this repository, with write access there, so the task worktree was read-only. Later builds called the companion with `--cwd`.
  - The voluptuous T-1 spec asked for an import check that cannot pass before T-2. That was a lead error.
  - One reviewer ran `git checkout` in a worktree. Nothing changed.
  - The trial paused for about 2.5 hours, so the 6197 review happened after the pause.

## Before any expansion

1. Record builder tokens per run, for example from Codex session `token_count` events, which `usage.py` already reads. Without them the usage gate cannot pass.
2. Use real tasks from Tim's own projects, with sizes from Tim, so the human-vs-Copilot comparison is meaningful.
3. Consider whether "Likely files" alone is worth keeping. It was accurate and cheap, and it is the field a lead can act on.

## Workflow issues found (not fixed here)

- The `codex:codex-rescue` forwarder runs Codex from the session folder, so a task worktree outside it is read-only and the lead's checkout is writable.
- Codex itself reports `resets_at` 1 to 2 seconds apart within one window, which makes the strict same-reset rule return `unavailable`.
- `install.sh project` and `install.sh update` copy `.DS_Store` files from `templates/project/`.

Phase 5 fixed all three: builds go through `scripts/agent-run.py`, `usage.py --compare` allows 60
seconds, and the installer skips OS metadata. See [the Phase 5 spec](specs/phase5-reliability.md).

## Corrections (Phase 5, 2026-12-10)

These corrections change wording only. No recorded observation or computed figure changed.
- The reasons for the five unavailable Codex deltas are now given per task. The earlier text grouped
  5787 with stale readings; its 5-hour window had no current reading.
- The forwarder problem also left the lead's checkout writable, shown by the Codex session log of the
  failed 7521 attempt.
- The `.DS_Store` problem also affects `install.sh update`.
- The analysis now runs from the repository alone.
- Re-running the 60-second rule on the saved readings would give deltas for 7521, 7490 and 6197. The
  outcome records were not changed, so the figures above still count 7 usable deltas.
