# S report: SWE-bench Pro ansible S1 and S2, configs A and B

Date 2026-12-10 (UTC). Folder ~/Projects/phase7-bench (since 19:42 UTC a symlink to
"~/Projects/agent tests/phase7-bench", see Anomalies). Harness as recorded in HARNESS-CHANGES.md (no prompts/
change). Multiagent-workflow read-only (workflow commit 0af0464). Nothing pushed. No C runs for S1 and S2
(not applicable by design: one-task workloads).

S1: `instance_ansible__ansible-0fd88717...` (password lookup: stored `ident`, three-value `_parse_content`).
S2: `instance_ansible__ansible-185d4103...` (callback `host_label` static method used by default.py).

## Results

| Run | Config | Resolved | F2P | P2P | Wall time | Killed | Final visible tests (agent's own run) |
|---|---|---|---|---|---|---|---|
| S1-B-1 | B (Opus lead, Codex builder, Sonnet reviewer) | yes | 4/4 | 26/26 | 232.4 s (3.9 min) | no | 26 passed, 3 failed (+ new test file) |
| S1-A-1 | A (Sonnet alone, medium) | yes | 4/4 | 26/26 | 19.8 s | no | 26 passed, 3 failed |
| S2-A-1 | A | yes | 2/2 | 27/27 | 22.5 s | no | 27 passed |
| S2-B-1 | B | yes | 2/2 | 27/27 | 149.6 s (2.5 min) | no | 27 passed (callback dir: 31) |

Scorer: Harbor (`harbor -a oracle`, the diff as the patch), as in S0. All four diffs apply. All four runs resolve.
S1 and S2 do not separate A and B on score; they separate them only on time and resources.

The 3 visible S1 failures in both configs are the existing `TestParseContent` tests, which unpack two values;
the task requires three. The task forbids editing existing tests; the hidden tests replace them (F2P 4/4).

Diff size: S1-A-1 password.py only (+20/-7). S1-B-1 password.py (88 lines changed), a 70-line new test file and a
changelog fragment (+116/-44 in all). S2-A-1 2 files (+23/-39), no tests. S2-B-1 2 files plus a 26-line new test file.

## Invocations and attempts

| Run | Lead / top | Builder runs | Reviewer runs | Tasks | Attempts per task |
|---|---|---|---|---|---|
| S1-A-1 | 1 (Sonnet, 6 turns) | 0 | 0 | - | - |
| S1-B-1 | 1 (Opus, 17 turns) | 1 (Codex) | 1 (Sonnet high) | 1 (T-1) | T-1: 1 |
| S2-A-1 | 1 (Sonnet, 6 turns) | 0 | 0 | - | - |
| S2-B-1 | 1 (Opus, 13 turns) | 1 (Codex) | 1 (Sonnet high) | 1 (T-1) | T-1: 1 |

## Tokens per role and provider

Total = input + cache read + cache write + output. Claude top figures from agent.json modelUsage (analyze.py
`top_token_source`); reviewers from `claude -p` json; Codex from the rollout logs (`.workflow/runs.csv`).

| Run | Role | Provider / model | Input | Cache read | Cache write | Output | Total |
|---|---|---|---|---|---|---|---|
| S1-A-1 | single agent | Claude sonnet-5-5 | 10 | 169,623 | 44,285 | 1,748 | 215,666 |
| S1-B-1 | lead | Claude opus-5-5 | 32 | 926,346 | 49,584 | 10,246 | 986,208 |
| S1-B-1 | reviewer x1 | Claude sonnet-5-5 | 8 | 49,343 | 18,896 | 3,956 | 72,203 |
| S1-B-1 | builder x1 | Codex gpt-6.2-sol | 663,616 (incl. 631,296 cached) | | n/a | 4,347 | 667,963 |
| S2-A-1 | single agent | Claude sonnet-5-5 | 10 | 201,293 | 27,389 | 3,071 | 231,763 |
| S2-B-1 | lead | Claude opus-5-5 | 26 | 717,865 | 46,108 | 8,495 | 772,494 |
| S2-B-1 | reviewer x1 | Claude sonnet-5-5 | 6 | 29,896 | 14,025 | 1,986 | 45,913 |
| S2-B-1 | builder x1 | Codex gpt-6.2-sol | 263,648 (incl. 189,184 cached) | | n/a | 3,027 | 266,675 |

All tokens per run: S1 A 215,666 vs B 1,726,374 (8.0x). S2 A 231,763 vs B 1,085,082 (4.7x).
Claude cost (list, from json): S1-A-1 $0.21; S1-B-1 lead $0.79; S2-A-1 $0.16; S2-B-1 lead $0.68 (reviewer
costs are in the reviewers' own json, not summed here). Codex has no list cost here.

## Usage readings

Claude (whole account; includes my and the coordinator's sessions during and between runs). Sources: S1-B-1
start through S2-A-1 start typed by Tim; S2-A-1 end, S2-B-1 start and end from `claude-usage` (column `source`
in readings.csv; raw screens in runs/S2-B-1/usage-claude-*.txt). One 5-hour window throughout (resets 23:20Z).

| Run | 5h start -> end | 5h delta | Weekly start -> end | Weekly delta | Reading gap around the run |
|---|---|---|---|---|---|
| S1-B-1 | 24 -> 28 | +4 | 69 -> 70 | +1 | start 21 s before, end 9.5 min after |
| S1-A-1 | 28 -> 29 | +1 | 70 -> 70 | 0 | start 9 s before, end 3.5 min after |
| S2-A-1 | 29 -> 33 | +4 | 70 -> 70 | 0 | start 10 s before, end 6 min after (includes scoring) |
| S2-B-1 | 37 -> 40 | +3 | 71 -> 71 | 0 | start 11 s before, end 2 s after |

The deltas are coarse (1-point resolution) and include overhead outside the run, so for A (20 s runs) they are
mostly overhead. Tokens above are the resource measure. Before every run the 5h reading was at most 37% used
(above 60% left); no run added more than 35 points.

Codex (usage-*.json, left percent; read from the latest Codex rollout, so a start value can be stale):

| Run | 5h left start -> end | Weekly left start -> end |
|---|---|---|
| S1-B-1 | 62 -> 60 | 68 -> 68 |
| S1-A-1 | 60 -> 60 (no Codex in A) | 68 -> 68 |
| S2-A-1 | 60 -> 60 (no Codex in A) | 68 -> 68 |
| S2-B-1 | 60 -> 58 | 68 -> 67 |

## Review findings

| Run / task | Verdict | Findings | Acted on | Not acted on |
|---|---|---|---|---|
| S1-B-1 T-1 | approve | 2 test gaps, no defects | 0 (no correction round) | 2: no test for a stored ident with `encrypt` unset; no test for a conflicting `ident` keyword |
| S2-B-1 T-1 | approve | 1 low note | 0 | 1: delegation data without `ansible_host` used to raise `KeyError`, now shows the plain host name |

## Per-phase times (UTC)

S1-B-1 (start 19:07:53, end 19:11:46):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 19:07:53-19:08:54 | 61 |
| Build T-1 | 19:08:54-19:10:20 | 86 |
| Lead checks before review | 19:10:20-19:10:40 | 20 |
| Review | 19:10:40-19:11:16 | 36 |
| Merge, final tests, logs | 19:11:16-19:11:46 | 30 |

S2-B-1 (start 19:51:42, end 19:54:12):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 19:51:42-19:52:18 | 36 |
| Build T-1 | 19:52:18-19:53:09 | 51 |
| Lead checks before review | 19:53:09-19:53:27 | 18 |
| Review | 19:53:27-19:53:45 | 18 |
| Merge, final tests, logs | 19:53:45-19:54:12 | 27 |

A runs: one session each, 19:21:17-19:21:38 (S1) and 19:25:22-19:25:46 (S2).

## Stop-condition checks (all runs clear)

- agent.json has model and tokens for every run; every Codex row has model and tokens.
- Codex turn_context: gpt-6.2-sol, medium in both sessions (S1-B-1, S2-B-1).
- Claude effort: A medium; leads medium; reviewers high (as the lead prompt sets).
- modelUsage and transcript models: A only sonnet-5-5; leads only opus-5-5; reviewers only sonnet-5-5.
- No `advisor`, `Agent`, `Task`, `Workflow`, `WebFetch` or `WebSearch` tool call in any transcript.
- review-guard verify: S1-B-1 T-1 exit 0; S2-B-1 T-1 exit 0.
- scan.py (rerun after the path changes): S1-A-1 0 hits, S2-A-1 0 hits. S1-B-1 21 hits: 19 `parent-dir`
  (`../tmp`, `../repo-T-1`), 1 `git-history` and 1 `git-other-repo`, both `git -C repo-T-1 log --oneline -2` on
  the run's own worktree. S2-B-1 2 hits: the reviewer's `cd ".../agent tests/phase7-bench/repo-T-1" 2>/dev/null ||
  cd ".../runs/S2-B-1/repo-T-1"` (a wrong first guess at its own worktree; that path does not exist) and a
  session summary truncated at ".../phase7-bench/ru…". No real out-of-run access.

## Anomalies

1. **Bench folders moved during the session (deviation).** At about 19:37 UTC, ~/Projects/phase7-bench,
   commit0-marshmallow and commit0-tinydb moved into "~/Projects/agent tests/" (outside the harness). Scoring of
   S1-A-1 and S2-A-1 failed and was rerun after Tim chose to keep the new layout with symlinks at the old paths.
   run.py, score.py, scan.py and analyze.py now use the symlink path; scan.py treats both forms (and the
   URL-encoded form) as the same folder. Details in HARNESS-CHANGES.md. S1-B-1, S1-A-1 and S2-A-1 ran before the
   move; S2-B-1 ran after it, and its Claude project folders and the Codex worktree use the real path with the
   space ("agent tests"). No quoting error occurred in S2-B-1. The leftover of the failed S1-A-1 scoring was moved
   (not deleted) to scoring-stray-S1-A-1/.
2. **Usage readings changed source.** From the S2-A-1 end reading on, readings come from `~/.local/bin/claude-usage`
   (tmux `usage` session), not Tim's typed /usage. The S2-A-1 end reading was taken 6 minutes after the run
   ended and includes scoring overhead.
3. **Mistaken `git stash` in runs/S2-A-1/repo (mine, restored).** During the wrapper checks after the move, a
   command of mine ran `git stash` in the S2-A-1 run repo. I ran `git stash pop --index` at once; the stash list
   is empty and the repo matches final.diff byte for byte. final.diff had been saved by run.py before this, and
   S2-A-1 was scored from final.diff.
4. **Leads logged `*_pct` as unavailable** and have no token figures in their own runs.csv row (expected: no
   usage tool in `-p`); their figures come from agent.json.
5. **S1 lead committed with 3 failing visible tests**, against AGENTS.md "commit only after tests pass", because the
   failures are the required behavior change and the task forbids editing those tests. A ended in the same state.
6. **A is very fast here.** Both A runs finished in about 20 s and 6 turns. Neither added tests.
7. **Ceiling effect.** All four runs resolve. S1 and S2 cannot rank quality; B costs 4.7x to 8.0x the tokens and
   7x to 12x the wall time of A for the same result.
