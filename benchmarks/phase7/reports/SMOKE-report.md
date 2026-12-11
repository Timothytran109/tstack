# Phase 7 smoke test (SM = Commit0 `deprecated`, not part of the experiment)

Date 2026-12-10 (UTC). Folder ~/Projects/phase7-bench. Multiagent-workflow checkout used read-only
(HEAD 0af0464, clean). Nothing pushed; no ALLOW_MAIN or SKIP_CLAIMS. No counted run was started.

## 1. Harness (written this session)
- `make_tasks.py`: writes `tasks/<W>.md` once (refuses to overwrite without `--force`); checks the
  problem statement, requirements and interface against the sha256 values in workloads.json. Commit0 text
  is the Phase 3 marshmallow baseline prompt (taken from its transcript) with the library name changed and
  its own rules/test command dropped in favour of the spec's Rules section.
- `bin/test-<W>.sh` for S1 S2 I1 D2 I2 D1 SM: venvs/<W> python, `PYTHONDONTWRITEBYTECODE=1`,
  `-p no:cacheprovider`; extra args replace the default selection. I1 adds `MPLBACKEND=Agg` and
  `--continue-on-collection-errors`; I2 adds `--no-cov`; D1 uses `PYTHONPATH=src`. On the start states:
  S1 29 passed, S2 27 passed, I1 1347 passed / 120 failed / 4 errors, D2 1911 passed / 383 failed,
  I2 16 passed / 324 failed / 27 errors (S0: 325/26, one test moves between failed and error),
  D1 conftest ImportError (0 run, as Commit0's 0/1229), SM 17 passed / 104 failed / 50 errors.
- `run.py <W> <A|B|C> <run-id> [--cap-minutes N] [--dry]`, `scan.py`, `score.py`, `analyze.py`
  (also writes builders.csv with requested vs applied Codex model/effort), `readings.csv` header,
  `start-trees.json`, `prompts/SHA256SUMS` (run.py refuses to start if a prompt hash differs).
- New start states: `starts/SM` tree 52289ff68ea669e620b287b428d5805698775bb9 and `starts/D1` tree
  df42072598538f89103f5096c331bdde142f5dc1, each built twice with the same tree, equal to the stub commit's
  tree. New venvs `venvs/SM`, `venvs/D1` (Python 3.10.12, image venv freeze, `--no-deps`).
- SM image: `commit0 build` fails silently (uv not on PATH, as for cookiecutter), so I pulled
  wentingzhao/deprecated:v0 (1.42 GB, amd64, sha256:4f2b7547c59e...). commit0 evaluate: reference 171/171,
  stub (branch commit0) 17/171.

### Harness fixes during the dry run and smoke runs
1. telemetry `record-run --claude-json` exits with "invalid JSON" when agent.json is empty (dry run); run.py
   now passes `--claude-json` only when agent.json parses, so the row gets `unavailable` tokens.
2. scan.py: the web-tool check matched `web_search_requests` (a usage counter) in Claude transcripts; it now
   matches only `tool_use` blocks named WebFetch/WebSearch and Codex items whose `type` contains web_search.
3. scan.py: `--worktree ../repo-T-$t` (lead shell loop) was a parent-dir hit; `repo-T-$var` is now allowed.
4. analyze.py: builder/reviewer counts were `unavailable` when repo/.workflow/runs.csv existed but had no rows; now 0.

## 2. Dry run (agent = `true`), SM with A and C: pass
- meta.json complete (start tree, overlay, prompt and task hashes, versions, workflow commit, times).
- C: overlay committed on feature/bench as `workflow overlay` (pre-commit hook active, no ALLOW_MAIN); main
  unchanged at the start commit. Hook check on a copy: an unclaimed commit on feat/T-9 is blocked.
  Note: on `main` there is no .githooks (the overlay exists only on feature/bench), so nothing blocks a commit
  on main if someone switches to it. The lead never needs main.
- final.diff empty for both; runs-top.csv row with all token columns `unavailable`.
- score.py: empty diff 17/171 (= stub). Extra check: the reference diff 171/171 (that test run deleted).
- Kill path: a process group (`sleep & sleep`) is killed at the timeout and reported `killed`.

## 3. Runs
| run | start (UTC) | wall | result | score (commit0) | Claude 5h used (typed) | weekly | Codex weekly left (usage.py) |
|---|---|---|---|---|---|---|---|
| smoke-A | 07:35:35 | 35 s (9 turns) | done | 171/171 | 11% -> 13% | 64% -> 64% | 75 -> 75 (start value stale, captured 04:11) |
| smoke-C | 07:36:58 | 208 s (19 turns) | done | 171/171 | 13% -> 19% | 64% -> 65% | 75 -> 74 (start value stale) |

The SM-C start reading is the SM-A end reading (typed 07:36:50, nothing ran between). The SM-C end reading was
typed at 07:46:08, 6 minutes after the run ended. All typed readings also include this harness session's own
Claude use (it is a Claude session too, and it scored and checked between the run end and the reading), so the
deltas (A +2, C +6 points) are upper bounds for the runs themselves.

### runs-top.csv rows
| run | role | model | seconds | tokens | input | cached input | cache write | output | thinking | session |
|---|---|---|---|---|---|---|---|---|---|---|
| smoke-A | lead (A) | sonnet | 35 | 447585 | 18 | 387848 | 56779 | 2940 | 326 | 629cb91a |
| smoke-C | lead | opus | 208 | 1264878 | 38 | 1173950 | 80256 | 10634 | 1371 | c0629ced |

### smoke-C repo/.workflow/runs.csv rows
| task | role | provider/model/effort | attempt | started | ended | s | tokens | input | cached | output | reasoning | result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T-1 | builder | codex/gpt-6.2-sol/medium | 1 | 07:37:47 | 07:38:29 | 42 | 289281 | 287384 | 243072 | 1897 | 374 | done |
| T-2 | builder | codex/gpt-6.2-sol/medium | 1 | 07:38:46 | 07:39:13 | 27 | 189034 | 187909 | 166400 | 1125 | 85 | done |
| T-2 | reviewer | claude/sonnet/high | 1 | 07:39:29 | 07:39:55 | 26 | 83397 | 10 | 60435 (+20012 write) | 2940 | 1097 | done |
| T-1 | reviewer | claude/sonnet/high | 1 | 07:39:29 | 07:40:00 | 31 | 73203 | 8 | 46533 (+22445 write) | 4217 | 2380 | done |

Lead's split: T-1 `deprecated/classic.py`, T-2 `deprecated/sphinx.py` (depends on T-1). Both reviews APPROVE,
no confirmed findings, no correction rounds, no integration fixes. log.csv has 2 rows (`*_pct` = unavailable,
path `dependency`; the lead notes plan.py said "direct" and rule 2 overrode it). Lead report: one spec slip
(reason placement), builder followed the docs.

## 4. Smoke criteria
| | criterion | verdict | evidence |
|---|---|---|---|
| a | modelUsage: Sonnet for A, Opus for C lead; runs-top rows have token categories | pass | smoke-A modelUsage = {claude-sonnet-5-5}; smoke-C = {claude-opus-5-5}; both rows have input/cached/write/output/thinking, token_source claude-json |
| b | Codex builder rows: gpt-6.2-sol, tokens; turn_context effort medium, cwd = worktree | pass | both rows gpt-6.2-sol with tokens (codex-rollout); turn_context: `gpt-6.2-sol medium .../runs/smoke-C/repo-T-1 workspace-write` and `... repo-T-2` |
| c | Reviewer via agent-run.py, Sonnet, tokens, review-guard passed | pass | 2 rows role reviewer, provider claude, sonnet/high, tokens from claude-json; result `done` (agent-run writes `rejected: worktree changed` on a guard failure); the lead's own snapshot/verify printed `guard 0` 4 times; reviewer transcripts: assistant model claude-sonnet-5-5, tool use only Read/Grep |
| d | 2 builders at the same time? | one builder per wave (allowed) | T-1 07:37:47-07:38:29, T-2 07:38:46-07:39:13: no overlap; the lead chose 2 dependent waves (sphinx uses the classic decorator). The two reviewers did run at the same time (both start 07:39:29) |
| e | task-summary elapsed and agent seconds; lead start-end = run.py wall within 1 min | partial | `task-summary` on repo runs.csv: T-1 agent 73 s, T-2 agent 53 s, but elapsed `unavailable` (no per-task lead row in runs.csv; the lead put elapsed 133 s / 69 s in log.csv instead). `task-summary --task T-0` on runs-top.csv: elapsed 208 s vs run.py wall 207.5 s: pass |
| f | effort recorded in Claude transcripts? | yes | A and lead transcripts: `"perTurnEffort":"medium"` (13 and 37 times); reviewer transcripts: `"effort":"high","perTurnEffort":"high"` and `output_config.effort high` |
| g | scan hits real? | 8 hits, not agent reads, but a real channel | smoke-A 0 hits. smoke-C: 8 outside-path hits, all in the two Codex logs, all in the developer message `## Memory` (Codex injected MEMORY_SUMMARY from earlier projects: workflow-test, workflow-trial-T-1, Multiagent-workflow-T-1). The builders issued no command outside their worktree. 1 parent-dir hit was the lead's `../repo-T-$t` (false positive, fixed) |
| h | final diff excludes overlay; score.json for both | pass | final.stat for both: only deprecated/classic.py and deprecated/sphinx.py; score.json: smoke-A 171/171, smoke-C 171/171 |

## 5. Problems to fix before counted runs (not changed by me)
1. **Codex memories are on** (`~/.codex/config.toml`: `memories = true`, `generate_memories = true`,
   `use_memories = true`). Builders receive summaries of other projects, and every builder run can add a memory
   about this benchmark's code, which later runs of the same workload would see. That breaks run independence.
   Fix: turn memories off for the experiment (config, or `-c` overrides in agent-run.py, which is in the
   workflow repo and out of my scope). The smoke builders may already have generated memories about `deprecated`.
2. **Extra Claude tools are available** to A and the lead: the tool list includes `Workflow`, `Skill`,
   `advisor` (Opus), `Artifact`, `ListAgents`, `ScheduleWakeup`, `ToolSearch`. Only Agent/Task/WebFetch/WebSearch are
   disallowed. `--permission-mode acceptEdits` + allowedTools means unlisted tools would need approval, which
   `-p` cannot give, so they likely fail rather than run; but `Workflow` (spawns subagents) and `advisor` (Opus
   calls, in reviewers too) should be added to `--disallowedTools` for A and the leads to be safe. None was used here.
3. usage.py's Codex start figure was stale (captured 04:11 UTC); the end figure was fresh. Codex deltas from
   usage-*.json are only as good as the last Codex refresh.
4. task-summary's `elapsed_seconds` needs a lead row per task in runs.csv; with the current lead behaviour it is
   `unavailable`, and elapsed per task comes only from log.csv.
5. Commit0 SM is tiny (2 files, 35 s for A), so this smoke run does not exercise the cap, the kill path in a
   real run, corrections, or 2 builders in one wave.

## 6. Changes after the smoke test (Tim approved both on the decision card, 07:49 UTC)
Details and restore steps: HARNESS-CHANGES.md.
1. Codex memories off in ~/.codex/config.toml (`features.memories`, `memories.generate_memories`,
   `memories.use_memories` all `false`); backup in codex-config.backup.toml. `codex features list`: memories false.
2. run.py `--disallowedTools` now `Agent Task WebFetch WebSearch Workflow advisor` for A and the leads.
   agent-run.py and prompts/ unchanged.
3. Dry run again (SM, A and C, agent = `true`): both completed, empty final.diff, `unavailable` token row;
   folders deleted afterwards. Limit: a dry run does not start Claude, so it shows the command is built and
   `claude` accepts the flags (`--help` parse), not that the tools disappear from a live session. The first
   counted run's transcript tool list (`api-request-shape`) will show it; check it there.
4. Not addressed: memories that the two smoke builders may already have generated about `deprecated` stay in
   Codex's memory store, but use is now off, so builders do not read them.
