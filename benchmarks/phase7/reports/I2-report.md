# I2 report: Commit0 cookiecutter, configs A, B, C

Date 2026-12-10 (UTC). Folder ~/Projects/phase7-bench. Order B, C, A. Harness as in HARNESS-CHANGES.md, with two
changes made during I2 (see "Harness changes"). prompts/ unchanged. Multiagent-workflow read-only (commit 0af0464,
clean). Nothing pushed; no ALLOW_MAIN or SKIP_CLAIMS.

## Results

| Run | Config | Score (passed/367) | End-to-end | Process wall | Killed | Final visible tests (agent's own run) |
|---|---|---|---|---|---|---|
| I2-A-1 | A (Sonnet alone, medium) | 367 | 311.4 s (5.2 min) | 311.4 s | no | 365 passed, 2 failed, 4 skipped |
| I2-B-1 | B (Opus lead, Codex builders, Sonnet reviewer) | 367 | **789 s (13.2 min), adjusted** | 1854.6 s (30.9 min) | no | 369 passed (incl. added tests), 2 failed, 4 skipped |
| I2-C-1 | C (B with parallel waves) | 367 | 788.8 s (13.1 min) | 788.8 s | no | 365 passed, 2 failed, 4 skipped |

Scorer: `commit0 evaluate --backend local` (17-22 s each). All three diffs apply; all three reach 367/367.
Like D1, I2 does not separate the configs on score, only on time and resources. Speedup vs A (end-to-end):
B 0.39x, C 0.39x (both slower than A).

**B adjusted time.** The B lead called `ScheduleWakeup(delaySeconds=1800)` at 20:02:55 while its builder ran.
Its last action was at 20:15:19; the `claude -p` process stayed alive until the wakeup fired (20:33:00) and
exited at 20:33:05. End-to-end uses start to last action (adjustments.json, analyze.py `e2e_seconds`).

**Visible failures (environment, not code).** In every run the same 2 tests fail:
`tests/test_hooks.py::TestExternalHooks::test_run_script_cwd` and `test_run_script_with_context` assert
`'tests' not in os.getcwd()`, and the real path contains "agent tests" (folder move, 19:42 UTC). The scorer
runs in `scoring/<run>/repos/` (no "tests" in the path) and passes them. All three agents found this cause; C
checked it by running HEAD from a path without "tests" (367 passed).

## Invocations and attempts

| Run | Lead / top | Builder runs | Reviewer runs | Tasks | Attempts per task |
|---|---|---|---|---|---|
| I2-A-1 | 1 (Sonnet) | 0 | 0 | - | - |
| I2-B-1 | 1 (Opus) | 2 (Codex) | 1 (Sonnet high) | 1 (T-1) | T-1: 2 |
| I2-C-1 | 1 (Opus) | 6 (Codex) | 3 (Sonnet high) | 3 (T-1..T-3) | 2 each |

## Tokens per role and provider

Total = input + cache read + cache write + output. A/lead from agent.json modelUsage; reviewers from `claude -p`
json; Codex from rollout logs (`.workflow/runs.csv`).

| Run | Role | Provider / model | Input | Cache read | Cache write | Output | Total |
|---|---|---|---|---|---|---|---|
| A | single agent | Claude sonnet-5-5 | 72 | 2,894,880 | 125,938 | 43,559 | 3,064,449 |
| B | lead | Claude opus-5-5 | 62 | 1,993,761 | 63,263 | 15,544 | 2,072,630 |
| B | reviewer x1 | Claude sonnet-5-5 | 18 | 613,291 | 109,165 | 43,896 | 766,370 |
| B | builders x2 | Codex gpt-6.2-sol | 2,497,213 (incl. 2,339,328 cached) | | n/a | 19,088 | 2,516,301 |
| C | lead | Claude opus-5-5 | 56 | 2,207,765 | 87,695 | 23,294 | 2,318,810 |
| C | reviewers x3 | Claude sonnet-5-5 | 36 | 687,830 | 189,660 | 44,508 | 922,034 |
| C | builders x6 | Codex gpt-6.2-sol | 4,616,397 (incl. 4,191,232 cached) | | n/a | 40,273 | 4,656,670 |

Claude list cost (json): A $1.23; B lead $1.22; C lead $1.61 (reviewer costs in runs.csv json).

## Usage readings

Claude (`~/.local/bin/claude-usage`, raw output in readings-raw/; whole account, includes my and the coordinator's
sessions):

| Run | 5h start -> end | 5h delta | Weekly start -> end | Weekly delta |
|---|---|---|---|---|
| I2-B-1 | 44 -> 52 | +8 | 72 -> 73 | +1 |
| I2-C-1 | 52 -> 62 | +10 | 73 -> 74 | +1 |
| I2-A-1 | 63 -> 68 | +5 | 74 -> 75 | +1 |

All in one 5h window (reset 23:20Z) and one weekly window (reset 2026-12-11T05:00Z). Weekly since the 71%
baseline: +4.

Codex (usage-*.json, left percent; read from the latest rollout, so a value can be stale):

| Run | 5h left start -> end | 5h used | Weekly left start -> end | Weekly used |
|---|---|---|---|---|
| I2-B-1 | 58 -> 48 | 10 | 67 -> 66 | 1 |
| I2-C-1 | 48 -> 25 | 23 | 66 -> 62 | 4 |
| I2-A-1 | 25 -> 25 | 0 (no Codex in A) | 62 -> 62 | 0 |

Codex weekly baseline for the pause rule: 67% left at 20:01Z; now 62 (-5).

## Review findings

| Run / task | Verdict | Confirmed and fixed by the lead | Not acted on |
|---|---|---|---|
| B T-1 | approve with notes | 2: lists inside dict variables checked as choices in `apply_overwrites_to_context` (reproduced); `create_tmp_repo_dir` copied into the temp folder itself (lost the template folder name; cleanup updated) | Python 3.7-3.9 compatibility; replay prompting, `render_and_create_dir` return value, `--list-installed` format (lead: docs/tests do not settle them) |
| C T-1 | changes requested | 2: `unzip` cleanup deleted the template when `mkdtemp` was patched (failed `test_cookiecutter_template_cleanup`); archive check rejected zips with a sibling `__MACOSX/` | 0 |
| C T-2 | approve with notes | 6: `render_and_create_dir` return `(Path, created)`; two docstrings restored; `valid_hook` basename; `find_hook` `..` normalization; list in dict variable treated as choice; hook scripts used `TemporaryDirectory` | 0 |
| C T-3 | approve with notes | 4: `help` argument case; replay forced `no_input=True`; `--list-installed` format; empty prompt label | 0 |

"Confirmed" is the lead's own judgment; I did not re-verify each. None changed the score (all 367/367). Note
that C fixed three items B left alone (`render_and_create_dir`, replay prompting, `--list-installed`).

## Concurrency in C: yes

- Wave 1: T-1 alone, 20:35:07-20:37:41.
- Wave 2: T-2 20:38:12-20:40:49 and T-3 20:38:12-20:41:26 overlap (2 builders).
- Reviews: T-1, T-2, T-3 all from 20:41:58 to 20:43:22 / 20:43:48 / 20:43:53 (3 reviewers at once).
- Fix round: T-1, T-2, T-3 all from 20:44:42 to 20:45:32 / 20:46:00 / 20:45:49 (3 builders at once).

## Per-phase times (UTC)

B (start 20:02:10, last action 20:15:19, exit 20:33:05):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 20:02:10-20:02:53 | 43 |
| Build T-1 attempt 1 | 20:02:53-20:06:32 | 219 |
| Lead checks before review | 20:06:32-20:07:12 | 40 |
| Review | 20:07:12-20:12:10 | 298 |
| Lead triage | 20:12:10-20:12:34 | 24 |
| Build T-1 attempt 2 | 20:12:34-20:14:07 | 93 |
| Merge, final tests, logs | 20:14:07-20:15:19 | 72 |
| Idle (ScheduleWakeup) | 20:15:19-20:33:05 | 1066 |

C (start 20:33:56, end 20:47:06):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 20:33:56-20:35:07 | 71 |
| Wave 1 (T-1) | 20:35:07-20:37:41 | 154 |
| Lead merge, wave 2 setup | 20:37:41-20:38:12 | 31 |
| Wave 2 (T-2, T-3) | 20:38:12-20:41:26 | 194 |
| Lead merge, checks | 20:41:26-20:41:58 | 32 |
| Reviews (3 parallel) | 20:41:58-20:43:53 | 115 |
| Lead triage | 20:43:53-20:44:42 | 49 |
| Fix round (3 parallel) | 20:44:42-20:46:00 | 78 |
| Merge, final tests, logs | 20:46:00-20:47:06 | 66 |

## Stop-condition checks (all runs clear)

- agent.json has model and tokens for every run; every Codex row has model and tokens.
- Codex turn_context: gpt-6.2-sol, medium in all 8 sessions (B 2, C 6).
- Claude perTurnEffort: A medium (all turns), leads medium, reviewers high.
- modelUsage and transcript models: A only sonnet-5-5; leads only opus-5-5; reviewers only sonnet-5-5.
- No `advisor`, `Agent`, `Task`, `Workflow`, `WebFetch` or `WebSearch` call. One `ScheduleWakeup` call (B lead).
- review-guard: B T-1 guard=0; C T-1, T-2, T-3 guard 0.
- No usage limit hit in any run.
- scan.py: A 6 hits, all `parent-dir` (`../tests/...` from the `cookiecutter/` subfolder, inside the repo).
  B 2 hits, `git-history`: `git show <sha>:project-log/handoffs.md` on the run's own repo. C 9 hits: 5
  `parent-dir` (own worktrees), 3 `outside-path` that are truncated copies (`runs/…`) of the run's own path in
  reviewer summaries, 1 `git-history` (`git show` on its own repo). No real out-of-run access.

## Harness changes during I2

1. **Scheduling tools disallowed (20:48 UTC, coordinator).** run.py `--disallowedTools` adds `ScheduleWakeup
   CronCreate CronDelete CronList RemoteTrigger` from I2-A-1 on. I2-A-1's transcript has no ScheduleWakeup.
   Earlier transcripts: only I2-B-1 called a scheduling tool.
2. **5-hour pause rule (20:51 UTC, Tim).** The 60% rule is replaced: no run start above 80% (A) or 70% (B/C).
   I2-A-1 started at 63% instead of waiting for the 23:20Z reset.
3. **analyze.py** gets `e2e_seconds` / `e2e_note` from adjustments.json (I2-B-1 only).

## Anomalies

1. **B idle tail** (above): process wall 1854.6 s vs 789 s of work.
2. **Path with "tests"** breaks 2 visible tests in every run (scorer unaffected).
3. **C lead ran a test check outside the run folder:** `git archive HEAD | tar -x -C
   /private/tmp/claude-501/s/574698291119/scratchpad/cc`, ran the visible tests there, then `rm -rf`. It copied
   only its own HEAD (no other code read); scan.py does not flag /private/tmp. Rule deviation ("work only inside
   this repository"), not a leak.
4. **C attempt-2 builder prompts lacked the spec text** (a zsh error left the variable empty); they had the
   spec path, task section, claim, test command and fix list. All three attempt 2s were accepted.
5. **C lead delegated T-2 although plan.py said "direct"** (experiment rule: delegate everything); logged.
6. **B lead widened its own claim** (`tests/test_new_*.py`) after pre-commit blocked attempt 2's commit.
7. **B lead reported "partial"** because of the 2 environment failures; C reported "done" with the same tests.
8. **Leads logged `*_pct` as unavailable** (expected).
9. **Ceiling effect:** all three at 367/367.
