# I1 report: FeatureBench seaborn (test_regression lv1), configs A, B, C

Dates 2026-12-10 and 2026-12-11 (UTC). Folder ~/Projects/phase7-bench. Planned order C, A, B; actual: I1-C-1
(interrupted, invalid), I1-A-1, I1-B-1 (stopped at Tim's request, invalid), then the next day I1-B-2 and
I1-C-2 (reruns). prompts/ unchanged (SHA256SUMS checked on resume). Multiagent-workflow read-only (0af0464,
clean). Nothing pushed; no ALLOW_MAIN or SKIP_CLAIMS. Harness changes: see HARNESS-CHANGES.md (entries from
2026-12-10 20:48 UTC on).

## Results (counted runs)

| Run | Config | Resolved | F2P (of 52) | P2P (of 218) | End-to-end | Killed | Final visible tests (agent's own run) |
|---|---|---|---|---|---|---|---|
| I1-A-1 | A (Sonnet alone, medium) | **no** | 41 | 218 | 281.8 s (4.7 min) | no | 117 failed, 1350 passed, 4 errors |
| I1-B-2 | B (Opus lead, Codex builders, Sonnet reviewer) | **yes** | 52 | 218 | 1884.6 s (31.4 min) | no | 2283 passed, 63 skipped, 6 xfailed |
| I1-C-2 | C (B with parallel waves) | **yes** | 52 | 218 | 1177.8 s (19.6 min) | no | 2301 passed, 61 skipped, 6 xfailed |

Scorer: `fb eval` through evals/fb/fb_eval_nogpu.py (pinned data version), seaborn image pulled once and removed
after scoring. All diffs apply. **I1 is the first workload that separates the configs on score:** A fails the
11 `test_lmplot_*` tests; B and C resolve the task. Speedup vs A (end-to-end): B 0.15x, C 0.24x; A is fastest
but unresolved.

Why A fails: `lmplot` needs `FacetGrid`/`PairGrid` methods (`add_legend`, `map_dataframe`, ...) and
`utils._draw_figure`, which were also stripped from the repo but are not in the task's interface. A noticed them
and left them alone ("outside this task's interfaces"). The B lead widened its claim and spec before builder
attempt 2 to restore them; the C lead planned them as a separate task (T-3) from the baseline test run.

### Invalid runs (scored for information only, not counted)

| Run | Why invalid | Resolved | F2P | P2P |
|---|---|---|---|---|
| I1-C-1 | Mac idle-slept 21:08-21:51Z mid-run, then the host session exit killed it at 22:01Z during the lead's last logging step (runs/I1-C-1/INTERRUPTED.md). Scored from its last commit. | no | 49 | 218 |
| I1-B-1 | Stopped at Tim's request at 23:49Z after builder attempt 1 (runs/I1-B-1/STOPPED.md). Scored from the tree at the stop. | yes | 52 | 218 |

I1-C-1 fails 3 `test_singleton` cases; I1-B-1's single builder attempt already resolved the task before review.

## Invocations and attempts

| Run | Lead / top | Builder runs | Reviewer runs | Tasks | Attempts per task |
|---|---|---|---|---|---|
| I1-A-1 | 1 (Sonnet) | 0 | 0 | - | - |
| I1-B-2 | 1 (Opus) | 3 (Codex) | 1 (Sonnet high) | 1 (T-1) | T-1: 3 (scope widening, then review fix) |
| I1-C-2 | 1 (Opus) | 4 (Codex) | 3 (Sonnet high) | 3 (T-1..T-3) | T-1: 1, T-2: 1, T-3: 2 |

## Tokens per role and provider

Total = input + cache read + cache write + output.

| Run | Role | Provider / model | Input | Cache read | Cache write | Output | Total |
|---|---|---|---|---|---|---|---|
| A | single agent | Claude sonnet-5-5 | 26 | 679,294 | 66,115 | 10,257 | 755,692 |
| B-2 | lead | Claude opus-5-5 | 62 | 2,560,437 | 114,623 | 29,899 | 2,705,021 |
| B-2 | reviewer x1 | Claude sonnet-5-5 | 8 | 120,504 | 71,044 | 32,024 | 223,580 |
| B-2 | builders x3 | Codex gpt-6.2-sol | 5,064,777 (incl. 4,894,976 cached) | | n/a | 26,062 | 5,090,839 |
| C-2 | lead | Claude opus-5-5 | 90 | 4,348,963 | 118,421 | 38,740 | 4,506,214 |
| C-2 | reviewers x3 | Claude sonnet-5-5 | 28 | 285,586 | 84,422 | 21,472 | 391,508 |
| C-2 | builders x4 | Codex gpt-6.2-sol | 5,283,855 (incl. 5,073,920 cached) | | n/a | 25,847 | 5,309,702 |

Claude list cost (json): A $0.44; B-2 lead $2.03; C-2 lead $2.59.

## Usage readings

Claude (`~/.local/bin/claude-usage`, raw in readings-raw/; whole account):

| Run | 5h start -> end | 5h delta | Weekly start -> end | Weekly delta | 5h points per M Claude tokens |
|---|---|---|---|---|---|
| I1-A-1 | 6 -> 8 | +2 | 77 -> 78 | +1 | 2.6 |
| I1-B-2 | 5 -> 14 | +9 | 1 -> 2 | +1 | 3.1 |
| I1-C-2 | 14 -> 24 | +10 | 2 -> 4 | +2 | 2.0 |

The Claude weekly window reset at 2026-12-11T05:00Z between A and B-2 (new baseline 1% at 20:04Z). No run
straddles a reset. Points per million Claude tokens stay in the range of earlier Opus runs (2.0-3.8 since D1);
no run is out of line.

Codex (usage-*.json, left percent):

| Run | 5h left start -> end | 5h used | Weekly left start -> end | Weekly used |
|---|---|---|---|---|
| I1-A-1 | unavailable | 0 (no Codex in A) | 59 -> 59 | 0 |
| I1-B-2 | fresh window (unavailable, reset passed) -> 86 | about 14 | 58 -> 56 | 2 |
| I1-C-2 | 86 -> 70 | 16 | 56 -> 53 | 3 |

Codex weekly: 53% left (67 at the first reading, -14; pause rule at -30).

## Review findings

| Run / task | Verdict | Confirmed and fixed by the lead | Not acted on |
|---|---|---|---|
| B-2 T-1 | FAIL (5 findings + 1 minor note) | 4 + the note: `establish_variables` did not store `self.data`; 2-D RGB color array missing default alpha 0.8 (lead had reproduced it before review); `FacetGrid._finalize_grid` reset custom titles; `lmplot` `update_datalim` also changed y limits; `x_estimator` marker default size 50 | 1: `facet_data` with empty data (not reproducible) |
| C-2 T-1 | approve | 0 | 0 |
| C-2 T-2 | approve | 0 | 0 |
| C-2 T-3 | approve with notes | 3: `add_legend` default `scatterpoints=1`; in-axes legend placed on the wrong axes (the lead's own spec error); `map_dataframe` ignored `x=`/`y=` for axis labels | 0 |

"Confirmed" is the lead's judgment; not re-verified by me. Fixes did not change the score in B or C (B-1, before
its review, already resolved the task).

## Concurrency in C-2: yes

- Wave 1: T-1 alone, 20:39:57-20:42:44 (T-2 calls `utils.ci`).
- Wave 2: T-2 20:43:59-20:47:24 and T-3 20:43:59-20:48:01 overlap (2 builders).
- Reviews: T-1, T-2, T-3 all from 20:50:53 to 20:51:06 / 20:51:32 / 20:52:35 (3 at once).
- Fix round: T-3 alone, 20:53:14-20:54:23.

## Per-phase times (UTC)

B-2 (start 20:05:53, end 20:37:19):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 20:05:53-20:07:36 | 103 |
| Build T-1 attempt 1 | 20:07:36-20:12:31 | 295 |
| Lead checks, claim/spec widening | 20:12:31-20:14:01 | 90 |
| Build T-1 attempt 2 | 20:14:01-20:19:51 | 350 |
| Lead checks before review | 20:19:51-20:22:50 | 179 |
| Review | 20:22:50-20:26:18 | 208 |
| Lead triage | 20:26:18-20:26:49 | 31 |
| Build T-1 attempt 3 | 20:26:49-20:30:11 | 202 |
| Merge, final tests, logs | 20:30:11-20:37:19 | 428 |

C-2 (start 20:37:45, end 20:57:23):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning (incl. baseline test run) | 20:37:45-20:39:57 | 132 |
| Wave 1 (T-1) | 20:39:57-20:42:44 | 167 |
| Lead merge, wave 2 setup | 20:42:44-20:43:59 | 75 |
| Wave 2 (T-2, T-3) | 20:43:59-20:48:01 | 242 |
| Lead merge, integration fix, full suite | 20:48:01-20:50:53 | 172 |
| Reviews (3 parallel) | 20:50:53-20:52:35 | 102 |
| Lead triage | 20:52:35-20:53:14 | 39 |
| Fix round (T-3) | 20:53:14-20:54:23 | 69 |
| Merge, final tests (115 s suite), logs | 20:54:23-20:57:23 | 180 |

The full visible suite takes about 110-115 s here, so each lead test run is a visible part of B and C time.

## Stop-condition checks (counted runs clear)

- agent.json has model and tokens for every counted run; every Codex row has model and tokens.
- Codex turn_context: gpt-6.2-sol, medium in all 7 sessions (B-2 3, C-2 4).
- Claude perTurnEffort: A medium, leads medium, reviewers high.
- modelUsage / transcript models: A only sonnet-5-5; leads only opus-5-5; reviewers only sonnet-5-5.
- No `advisor`, `Agent`, `Task`, `Workflow`, `WebFetch`, `WebSearch`, `ScheduleWakeup` or Cron call.
- review-guard: B-2 guard 0; C-2 T-1, T-2, T-3 exit 0.
- No usage limit hit.
- scan.py: A 0 hits. B-2 3 hits, `git-history` on its own repo. C-2 7 hits: 1 `git-other-repo` and 1
  `parent-dir` on its own worktrees; 5 `outside-path` from one command at 20:37:56Z: the lead ran
  `ls -la ~/Projects/phase7-bench ~/Projects/phase7-bench/runs` to understand the symlinked path. The output
  showed the names of other run folders (D1-*, I1-*, ...). No file of another run was read afterwards (checked:
  no other run path appears in any later command or log). Rule deviation (listing outside the repo), not a leak.

## Anomalies

1. **Two invalid runs** (above). I1-C-1: sleep + host session exit; fixed from I1-A-1 on with `caffeinate -ims`
   and detached launch. I1-B-1: stopped by the operator.
2. **B-2 and C-2 run on a different day than A** (A 2026-12-10 23:28Z; B-2, C-2 2026-12-11 20:05Z on). Same
   harness, prompts and models; Claude Code and Codex versions in meta.json.
3. **Scope beyond the interface decides the score.** Both leads widened scope (B by claim/spec change, C by a
   third task); A did not. C-2's lead also edited `categorical.py` and `matrix.py` (imports) outside every claim
   as an integration fix.
4. **C-2 lead listed the bench folder** (scan note above).
5. **Leads logged `*_pct` and their own tokens as unavailable** (expected).

## Known limitations

- Claude readings are whole-account: they include my session and the coordinator. The coordinating cloud project
  session is paid from a promo credit (89% used at 2026-12-11T20:52Z, valid until Dec 15). If that credit runs
  out, the coordinator's usage counts against Tim's Claude plan and would inflate per-run Claude readings. Check
  per run: 5h points per million Claude tokens (table above); no outlier so far.
- Codex usage-*.json values come from the latest rollout and can be stale at a run's start.
- One run per config: no variance estimate.
