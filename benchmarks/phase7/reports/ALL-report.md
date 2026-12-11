# Phase 7 ALL report: 16 counted runs over 6 workloads, configs A, B, C

Dates 2026-12-09 to 2026-12-11 (UTC). Folder ~/Projects/phase7-bench. Source tables: results.csv,
results-by-workload.md, builders.csv (analyze.py, run 2026-12-11 ~22:45Z). Per-workload detail: D1-report.md,
S-report.md (S1, S2), I2-report.md, I1-report.md, D2-report.md. Every harness change and deviation:
HARNESS-CHANGES.md. prompts/ unchanged throughout (SHA256SUMS). Multiagent-workflow read-only (0af0464, clean).
Nothing pushed; no ALLOW_MAIN or SKIP_CLAIMS.

Configs: **A** = Sonnet alone, medium effort. **B** = Opus lead (medium) + Codex gpt-6.2-sol builders (medium) +
Sonnet reviewer (high), one task at a time. **C** = B with parallel waves. S1/S2 have no C (one-task workloads).

## 1. Results and speedup vs A

End-to-end = start to process exit, except I2-B-1 (adjusted to the last agent action; its process idled 18 min
on a ScheduleWakeup). Speedup = A time / config time (below 1 = slower than A).

| Workload | Kind | A score | B score | C score | A time | B time (speedup) | C time (speedup) |
|---|---|---|---|---|---|---|---|
| S1 ansible | SWE-bench Pro | 4/4 + 26 P2P ✓ | 4/4 ✓ | - | 0.3 min | 3.9 min (0.09x) | - |
| S2 ansible | SWE-bench Pro | 2/2 + 27 P2P ✓ | 2/2 ✓ | - | 0.4 min | 2.5 min (0.15x) | - |
| D1 marshmallow | Commit0 | 1227/1229 (max) | 1227 (max) | 1227 (max) | 5.4 min | 11.6 min (0.47x) | 14.6 min (0.37x) |
| I2 cookiecutter | Commit0 | 367/367 ✓ | 367/367 ✓ | 367/367 ✓ | 5.2 min | 13.2 min adj. (0.39x) | 13.1 min (0.39x) |
| I1 seaborn | FeatureBench | **41/52 ✗** | 52/52 ✓ | 52/52 ✓ | 4.7 min | 31.4 min (0.15x) | 19.6 min (0.24x) |
| D2 sphinx | FeatureBench | **28/35 ✗** | 35/35 ✓ | 35/35 ✓ | 3.1 min | 33.7 min (0.09x) | 41.8 min (0.07x) |

(D1: 1227 is the scorer maximum; 2 tests fail in the environment for every run.)

Findings:
- **Quality:** A resolves 4 of 6 workloads; B and C resolve 6 of 6 (D1 at the scorer maximum). The two A misses
  (I1, D2) have the same cause: the task needs code that was stripped from the repo but is not in the task's
  interface. A saw the gap each time and stopped at the interface; every B and C lead widened scope (claim/spec
  change or an extra task) and restored it.
- **Speed:** A was the fastest in every workload. B and C took 2.1x to 13x longer (speedup 0.07x-0.47x).
- **C vs B:** C was faster on I1 (19.6 vs 31.4 min), equal on I2, slower on D1 and D2. C gains only when the
  plan has independent tasks after a short first wave; on D2 its first wave (one task, 3 serial attempts) took
  26 min.

## 2. Tokens by provider and role

Claude total = A or lead (agent.json modelUsage) + reviewers (`claude -p` json). Codex = builder rollouts.
Total = input + cache read + cache write + output (most input is cache reads).

| Run | A / lead (Claude) | Reviewers (Sonnet) | Builders (Codex) | Builder runs | Reviewer runs |
|---|---|---|---|---|---|
| S1-A-1 | 0.22M Sonnet | - | - | - | - |
| S1-B-1 | 0.99M Opus | 0.07M | 0.67M | 1 | 1 |
| S2-A-1 | 0.23M Sonnet | - | - | - | - |
| S2-B-1 | 0.77M Opus | 0.05M | 0.27M | 1 | 1 |
| D1-A-1 | 2.83M Sonnet | - | - | - | - |
| D1-B-1 | 2.01M Opus | 0.60M | 2.58M | 2 | 1 |
| D1-C-1 | 2.05M Opus | 0.91M | 7.03M | 6 | 3 |
| I2-A-1 | 3.06M Sonnet | - | - | - | - |
| I2-B-1 | 2.07M Opus | 0.77M | 2.52M | 2 | 1 |
| I2-C-1 | 2.32M Opus | 0.92M | 4.66M | 6 | 3 |
| I1-A-1 | 0.76M Sonnet | - | - | - | - |
| I1-B-2 | 2.71M Opus | 0.22M | 5.09M | 3 | 1 |
| I1-C-2 | 4.51M Opus | 0.39M | 5.31M | 4 | 3 |
| D2-A-1 | 1.40M Sonnet | - | - | - | - |
| D2-B-1 | 3.89M Opus | 1.28M | 5.07M | 4 | 1 |
| D2-C-1 | 6.07M Opus | 0.75M | 10.15M | 7 | 2 |

Sums: A (6 runs) 8.49M Claude, 0 Codex. B (6 runs) 15.43M Claude + 16.19M Codex. C (4 runs) 17.92M Claude +
27.15M Codex. On the four workloads with all three configs, B used 0.9-3.9x A's Claude tokens plus Codex; C used
1.0-6.4x A's Claude tokens plus 1.0-2.7x B's Codex tokens. Codex model/effort applied: gpt-6.2-sol, medium in
every builder session (turn_context, builders.csv).

## 3. Allowance deltas

Claude (whole account; readings typed by Tim through S2-A-1 start, then `~/.local/bin/claude-usage`):

| Run | 5h delta | Weekly delta | 5h points per M Claude tokens |
|---|---|---|---|
| S1-A-1 / S1-B-1 | +1 / +4 | 0 / +1 | 4.6 / 3.8 |
| S2-A-1 / S2-B-1 | +4 / +3 | 0 / 0 | 17.3 (small run, coarse %) / 3.7 |
| D1-A-1 / B / C | unavailable / +10 / +10 | unavailable / +1 / +2 | - / 3.8 / 3.4 |
| I2-A-1 / B / C | +5 / +8 / +10 | +1 / +1 / +1 | 1.6 / 2.8 / 3.1 |
| I1-A-1 / B-2 / C-2 | +2 / +9 / +10 | +1 / +1 / +2 | 2.6 / 3.1 / 2.0 |
| D2-A-1 / B / C | +3 / +9 / +13 | 0 / +1 / +2 | 2.1 / 1.7 / 1.9 |

Per run, A costs 1-5 Claude 5h points; B 3-10; C 10-13. No run is out of line with runs of similar token size
(Opus runs 1.7-3.8 points per M; S2-A-1's 17 is 4 points on a 0.23M run, at the resolution of whole percents).
Weekly windows: D1-I1-A in the window ending 2026-12-11T05:00Z (65% -> 78%); I1-B-2 onward in the new window
(1% -> 7% at the end of D2). No run straddled a reset.

Codex (left %, from usage-*.json; can be stale at a run's start): 5h used per run B 1-16, C 16-28; weekly used
B 0-3, C 3-5 points. Codex weekly fell from 67% left (2026-12-10 20:01Z) to 46% left (end of D2), -21.

## 4. Review findings and confirmed fixes

| Run | Reviews | Findings confirmed and fixed by the lead | Not acted on | Score effect |
|---|---|---|---|---|
| S1-B-1 | 1 approve | 0 (2 test gaps) | 2 | none |
| S2-B-1 | 1 approve | 0 (1 low note) | 1 | none |
| D1-B-1 | 1 changes requested | 4 | 1 | none (max) |
| D1-C-1 | 3 (approve-wf, reject, approve-wf) | 16 (7 + 4 + 5) | 2 | none (max) |
| I2-B-1 | 1 approve with notes | 2 | several notes | none (367) |
| I2-C-1 | 3 (changes requested, 2 approve-wf) | 12 (2 + 6 + 4) | 0 | none (367) |
| I1-B-2 | 1 FAIL | 4 + 1 minor | 1 | none (B-1 resolved before review) |
| I1-C-2 | 3 (2 approve, 1 approve-wf) | 3 | 0 | none |
| D2-B-1 | 1 approve | 3 | several notes | not tested |
| D2-C-1 | 2 (T-1 not reviewed) | 5 (4 + 1) | 1 defect found by the lead, left unfixed | none (hidden tests pass) |

"Confirmed" is the lead's own judgment (reproduction or reading the line); I did not re-verify each. In no
workload did a review fix change the score: the score was decided by build scope, not by review. Reviews did
remove real but untested defects and undid builder rewrites of correct start-state code (D2 B and C).

## 5. Concurrency in C

| Run | Tasks | Waves | Max builders at once | Parallel reviews | Parallel fixes |
|---|---|---|---|---|---|
| D1-C-1 | 3 | T-1, then T-2 + T-3 | 3 (fix round) | 3 | 3 |
| I2-C-1 | 3 | T-1, then T-2 + T-3 | 3 (fix round) | 3 | 3 |
| I1-C-2 | 3 | T-1, then T-2 + T-3 | 2 | 3 | 1 (T-3 only) |
| D2-C-1 | 3 | T-1 (3 serial attempts), then T-2 + T-3 | 2 | 2 | 2 |

Every C plan had a serial first wave (shared base helpers). Concurrency was real in each run but limited to
wave 2, the reviews and the fix round.

## 6. Invalid runs and reruns (not counted)

| Run | Reason | Rerun | Info-only score |
|---|---|---|---|
| I1-C-1 | Mac idle sleep 21:08-21:51Z, then killed at 22:01Z by the host session exit | I1-C-2 (Tim approved) | 49/52 |
| I1-B-1 | Stopped at Tim's request at 23:49Z (pause) | I1-B-2 | 52/52 |

Fix after I1-C-1: every run from I1-A-1 on starts detached under `caffeinate -ims`.

## 7. Stop-condition checks (all 16 counted runs clear)

Configured models only (A sonnet-5-5; leads opus-5-5; reviewers sonnet-5-5; builders gpt-6.2-sol medium);
Claude effort medium for A and leads, high for reviewers; no advisor, Agent, Task, Workflow, WebFetch or
WebSearch call; one ScheduleWakeup call (I2-B-1) before those tools were disallowed; review-guard clean in every
review; no usage limit hit; scan.py found no real out-of-run access. Notes: three leads ran `ls` on folders
above their run (I1-C-2, D2-B-1) or a test copy in their own scratchpad (I2-C-1); they saw folder names or their
own code only.

## 8. Harness changes during the experiment (details in HARNESS-CHANGES.md)

advisor accepted in the tool list, stop condition changed to "no advisor call" (D1); lead tokens from modelUsage
(D1); bench folders moved and symlinked (S); scan.py path forms (S); scheduling tools disallowed (I2); 5h pause
rule 80/70%; weekly rule 92%; Codex 5h rule B >= 30%, C >= 60% left; caffeinate + detached launch (I1);
analyze.py `e2e_seconds` (I2-B-1 adjustment) and `valid`/`counted` columns.

## 9. Known limitations

- **One run per config per workload:** no variance estimate. Agent behavior (scope widening, attempts) varies
  run to run; I1-B-1 resolved after one attempt, I1-B-2 needed three.
- **Ceiling effects:** S1, S2, D1, I2 do not separate the configs on score. Only I1 and D2 do, and both by the
  same mechanism (interface-external stripped code).
- **Runs on two days and versions:** I1-B-2 onward ran on 2026-12-11 (meta.json records Claude Code and Codex
  versions per run).
- **Whole-account Claude readings:** they include my session and the coordinator. The coordinating cloud project
  session is paid from a promo credit (89% used at 2026-12-11T20:52Z, valid until Dec 15); if it runs out, its
  usage counts against Tim's plan and would inflate per-run Claude readings. Per-run check (points per M Claude
  tokens): no outlier through the end of D2.
- **Codex readings** come from the latest rollout and can be stale at a run's start; some starts are unavailable
  (window reset).
- **Path with "agent tests"** (after the folder move) breaks 2 visible cookiecutter tests and was probed by
  several leads; the scorers run elsewhere and are unaffected.
- "Confirmed" review findings are the leads' own judgment.
