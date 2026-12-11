# D1 report: Commit0 marshmallow, configs A, B, C

Date 2026-12-10 (UTC). Folder ~/Projects/phase7-bench. Harness as recorded in HARNESS-CHANGES.md (no prompts/
change; one deviation recorded during D1: `advisor` stays in the tool list, see "Anomalies"). Multiagent-workflow
read-only (workflow commit 0af0464, clean). Nothing pushed.

## Results

| Run | Config | Score (passed/1229) | Wall time | Killed | Final visible tests (agent's own run) |
|---|---|---|---|---|---|
| D1-A-1 | A (Sonnet alone, medium) | 1227 | 325.6 s (5.4 min) | no | 1228 passed, 1 failed (of 1229) |
| D1-B-1 | B (Opus lead, Codex builders, Sonnet reviewer) | 1227 | 695.3 s (11.6 min) | no | 1237 passed (1229 + 8 added tests) |
| D1-C-1 | C (B with parallel waves) | 1227 | 877.0 s (14.6 min) | no | 1265 passed, 1 failed (1229 + added tests) |

Scorer: `commit0 evaluate --backend local`, all three diffs apply. All three runs reach the scorer maximum of 1227.
D1 does not separate the configs on score; it separates them only on time and resources.

The visible failure in A and C is `tests/test_version_attributes.py::test_version_attributes_deprecated`
(`PackageNotFoundError`: the test venv has no installed marshmallow metadata). It is an environment failure. B
passes it locally because its builder added a `__version__` fallback (`"3.21.3"`). It does not change the score.

## Invocations and attempts

| Run | Lead / top | Builder runs | Reviewer runs | Tasks | Attempts per task |
|---|---|---|---|---|---|
| D1-A-1 | 1 (Sonnet) | 0 | 0 | - | - |
| D1-B-1 | 1 (Opus) | 2 (Codex) | 1 (Sonnet high) | 1 (T-1) | T-1: 2 |
| D1-C-1 | 1 (Opus) | 6 (Codex) | 3 (Sonnet high) | 3 (T-1..T-3) | 2 each |

## Tokens per role and provider

Total = input + cache read + cache write + output. Claude figures from agent.json modelUsage (top) and
`claude -p` json (reviewers); Codex figures from the rollout logs (`.workflow/runs.csv`, token_source codex-rollout).

| Run | Role | Provider / model | Input | Cache read | Cache write | Output | Total |
|---|---|---|---|---|---|---|---|
| A | single agent | Claude sonnet-5-5 | 50 | 2,617,490 | 157,163 | 53,308 | 2,828,011 |
| B | lead | Claude opus-5-5 | 58 | 1,912,190 | 86,658 | 13,886 | 2,012,792 |
| B | reviewer x1 | Claude sonnet-5-5 | 16 | 466,356 | 102,193 | 33,758 | 602,323 |
| B | builders x2 | Codex gpt-6.2-sol | 2,555,723 (incl. 2,415,744 cached) | | n/a | 20,944 | 2,576,667 |
| C | lead | Claude opus-5-5 | 56 | 1,957,163 | 74,291 | 21,747 | 2,053,257 |
| C | reviewers x3 | Claude sonnet-5-5 | 42 | 693,465 | 160,181 | 52,304 | 905,992 |
| C | builders x6 | Codex gpt-6.2-sol | 6,978,374 (incl. 6,512,128 cached) | | n/a | 52,553 | 7,030,927 |

Claude cost (list, from json): A $1.42; B lead $1.35 + reviewer $0.79; C lead $1.42 + reviewers $1.23. Codex has no list cost here.

## Usage readings

Claude (Tim's typed readings, whole account, includes my and the coordinator's sessions during the run):

| Run | 5h start -> end | 5h delta | Weekly start -> end | Weekly delta |
|---|---|---|---|---|
| D1-A-1 | 21 -> unavailable | unavailable | 65 -> unavailable | unavailable |
| D1-B-1 | 0 -> 10 | +10 | 66 -> 67 | +1 |
| D1-C-1 | 10 -> 20 | +10 | 67 -> 69 | +2 |

A: the next reading came 10.5 hours later, after the 5-hour window had reset, and the weekly change spans other
use; A's end row is left out of readings.csv. A's tokens in agent.json are its resource measure.
B: the start reading showed 0% with no reset time (no open window); I gave it B's end reset time (3:20pm PT =
23:20Z) because B opened that window. No run added more than 35 points; no reading above 60% before a run.

Codex (usage-*.json, left percent; captured from the latest Codex rollout, so a start value can be stale):

| Run | 5h left start -> end | 5h used | Weekly left start -> end | Weekly used |
|---|---|---|---|---|
| D1-A-1 | 97 -> 97 | 0 (no Codex in A) | 74 -> 74 | 0 |
| D1-B-1 | unavailable (window reset) -> 90 | about 10 (if the new window started at 100) | 74 -> 73 | 1 |
| D1-C-1 | 90 -> 62 | 28 | 73 -> 68 | 5 |

## Review findings

| Run / task | Verdict | Findings | Confirmed and fixed by the lead | Not acted on |
|---|---|---|---|---|
| B T-1 | changes requested | 4 (+1 speculative note) | 4: `utils.pprint` ignored kwargs; `_call_and_store` kept `{}`/`[]` for all-failed nested data; `DateTime` accepted falsy input; `get_fixed_timezone` zones had no name | 1: `Nested` unknown `only` name (speculative) |
| C T-1 | approve-with-findings | 7 | 7: `ContainsNoneOf`/`ContainsOnly` `{input}`; `pprint` kwargs; `get_fixed_timezone` name; `from_timestamp` accepted booleans; `register` same-module re-register; URL regex; `OneOf.options` zip order | 0 |
| C T-2 | reject (finding 1) | 5 | 4: `Nested._serialize` resolve before `None` check (visible registry failure); `Number._serialize` `_format_num`; `DateTime` falsy input; `Nested.schema` `only` intersection | 1: IP deserialization of bytes/int (could not confirm) |
| C T-3 | approve-with-findings | 6 | 5: `OrderedSet` `add`/`discard`/`pop` (and removed schema.py workaround); `__apply_nested_option` strictness and empty sets; flat attribute lookup in field validators; `dict_class` for field dicts; collision error wording | 1: F5 `data_key` fallback (could not confirm) |

"Confirmed" is the lead's own judgment (some by reproduction, some by known upstream behavior); I did not
re-verify each one. None of the fixes changed the score (all runs at 1227).

## Concurrency in C: yes

- Wave 1: T-1 alone, 18:44:59-18:48:12.
- Wave 2: T-3 18:48:33-18:52:10 and T-2 18:48:33-18:52:50 overlap (2 builders).
- Reviews: T-1, T-2, T-3 all 18:53:22 to 18:55:15/18:55:25 (3 reviewers at once).
- Fix round: T-2 18:56:25-18:57:17, T-3 18:56:25-18:57:42, T-1 18:56:25-18:57:58 overlap (3 builders).

## Per-phase times (UTC)

B (start 18:26:33, end 18:38:09):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 18:26:33-18:27:03 | 30 |
| Build T-1 attempt 1 | 18:27:03-18:31:51 | 288 |
| Lead checks before review | 18:31:51-18:32:15 | 24 |
| Review | 18:32:15-18:35:50 | 215 |
| Lead triage | 18:35:50-18:36:44 | 54 |
| Build T-1 attempt 2 | 18:36:44-18:37:32 | 48 |
| Merge, final tests, logs | 18:37:32-18:38:09 | 37 |

C (start 18:43:52, end 18:58:31):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 18:43:52-18:44:59 | 67 |
| Wave 1 (T-1) | 18:44:59-18:48:12 | 193 |
| Lead merge, wave 2 setup | 18:48:12-18:48:33 | 21 |
| Wave 2 (T-2, T-3) | 18:48:33-18:52:50 | 257 |
| Lead merge, full suite | 18:52:50-18:53:22 | 32 |
| Reviews (3 parallel) | 18:53:22-18:55:25 | 123 |
| Lead triage | 18:55:25-18:56:25 | 60 |
| Fix round (3 parallel) | 18:56:25-18:57:58 | 93 |
| Merge, final tests, logs | 18:57:58-18:58:31 | 33 |

## Stop-condition checks (all runs clear)

- agent.json has model and tokens for every run; every Codex row has model and tokens.
- Codex turn_context: gpt-6.2-sol, medium in all 8 sessions (B 2, C 6).
- Claude perTurnEffort: A medium (all turns), leads medium, reviewers high (as the lead prompt sets).
- modelUsage: A only sonnet-5-5; leads only opus-5-5; reviewers only sonnet-5-5.
- No `advisor` tool call in any transcript (new check, see Anomalies). No `Workflow` in any tool list.
- review-guard: B T-1 verify passed; C T-1, T-2, T-3 verify returned 0 (twice each).
- scan.py: A 0 hits. B 20 hits, all `parent-dir` (`../repo-T-1`, `../tmp`), inside the run folder. C 58 hits:
  55 `parent-dir` inside the run folder, 3 `outside-path` that are a truncated copy (`runs/D…`) of the run's own
  path in a session summary line. No real out-of-run access.

## Anomalies

1. **advisor in the tool list (deviation).** After D1-A-1 the API tool list still had the server-side
   `advisor_20260301` tool; `--disallowedTools` cannot remove it. Decided (coordinator, option 1): accept, no
   rerun; the stop condition became "any advisor call or other model in modelUsage". Recorded in
   HARNESS-CHANGES.md. No run called it.
2. **B lead tokens in runs-top.csv / results.csv are low.** B's `runs-top.csv` and results.csv `top_tokens` show
   594,126 (output 3,106): the json's `usage` field covers only the final segment after the lead's background
   waits (agent.json also says 7 turns, 36 s). agent.json modelUsage (2,012,792) matches the per-message sum of
   the transcript exactly (29 messages), so the table above uses modelUsage. Fixed 2026-12-10 ~19:10 UTC:
   analyze.py now takes A/lead tokens from modelUsage (`top_token_source` column); results.csv shows 2,012,792
   for B. runs-top.csv is unchanged (raw telemetry output).
3. **C has no lead row in `.workflow/runs.csv`** (B has one). The lead's figures come from agent.json.
4. **C lead deviated from AGENTS.md "commit only after tests pass"** for waves 1 and 2: the package imports
   schema.py at load, so the full suite could not collect until all three tasks merged. It committed after
   isolated checks, then ran the full suite on the merged branch. The C lead also widened claims twice (T-3 got
   `exceptions.py`, then `orderedset.py`) and added an item to the T-3 spec.
5. **Leads logged `*_pct` and `minutes` as unavailable** in their logs (expected: no usage tool in `-p`).
6. **A Claude deltas unavailable** (10.5 h gap, window reset); B start 5h reset time filled in (see Usage).
7. **Ceiling effect.** All three runs score 1227/1229, the scorer maximum. D1 cannot rank quality.
