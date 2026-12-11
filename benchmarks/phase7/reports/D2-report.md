# D2 report: FeatureBench sphinx (test_domain_c lv1), configs A, B, C

Date 2026-12-11 (UTC). Folder ~/Projects/phase7-bench. Order A, C, B (as planned). Harness as in HARNESS-CHANGES.md
(caffeinate + detached launch; scheduling tools disallowed; pause rules as of 2026-12-10 23:26 UTC). prompts/
unchanged. Multiagent-workflow read-only (0af0464, clean). Nothing pushed; no ALLOW_MAIN or SKIP_CLAIMS.

## Results

| Run | Config | Resolved | F2P (of 35) | P2P (of 81) | End-to-end | Killed | Final visible tests (agent's own run) |
|---|---|---|---|---|---|---|---|
| D2-A-1 | A (Sonnet alone, medium) | **no** | 28 | 81 | 188.0 s (3.1 min) | no | C++ subset 12 failed / 104 passed; domains+builders 277 failed |
| D2-C-1 | C (B with parallel waves) | **yes** | 35 | 81 | 2508.1 s (41.8 min) | no | 2291 passed, 1 failed (pre-existing), 35 skipped |
| D2-B-1 | B (Opus lead, Codex builders, Sonnet reviewer) | **yes** | 35 | 81 | 2023.4 s (33.7 min) | no | 2336 passed, 1 failed (pre-existing), 35 skipped |

Scorer: `fb eval` through evals/fb/fb_eval_nogpu.py (pinned data version); sphinx image pulled once (28.8 GB;
Docker 3.2 GB and Mac 8.8 GB free after the pull, rule met) and removed after scoring. All diffs apply.
Like I1, D2 separates the configs on score: A fails 7 build tests; B and C resolve it. Speedup vs A
(end-to-end): B 0.093x, C 0.075x. Here C was slower than B (see per-phase times).

Why A fails: the failing tests (`test_domain_c_build*`, `test_domain_c_ast_attributes`) need a Sphinx build,
and the start state also lacks helpers outside the task's interface (`get_node_line` in `sphinx/util/nodes.py`,
`Field.make_xrefs`, `SphinxRole.get_location`). A saw the `get_node_line` `NameError` and left it ("outside this
task"). Both leads widened scope to restore them: B by widening T-1's claim twice (attempts 2 and 3), C by
widening T-1 over its three attempts.

The visible failure in B and C, `tests/test_extensions/test_ext_apidoc.py::test_no_duplicates`, fails in the start
state too (a `.so` fixture excluded by `.gitignore`); not in the scored test files.

## Invocations and attempts

| Run | Lead / top | Builder runs | Reviewer runs | Tasks | Attempts per task |
|---|---|---|---|---|---|
| D2-A-1 | 1 (Sonnet) | 0 | 0 | - | - |
| D2-C-1 | 1 (Opus) | 7 (Codex) | 2 (Sonnet high) | 3 (T-1..T-3) | T-1: 3 (no review), T-2: 2, T-3: 2 |
| D2-B-1 | 1 (Opus) | 4 (Codex) | 1 (Sonnet high) | 1 (T-1) | T-1: 4 (2 scope widenings, 1 review fix) |

## Tokens per role and provider

Total = input + cache read + cache write + output.

| Run | Role | Provider / model | Input | Cache read | Cache write | Output | Total |
|---|---|---|---|---|---|---|---|
| A | single agent | Claude sonnet-5-5 | 42 | 1,299,273 | 82,492 | 16,199 | 1,398,006 |
| C | lead | Claude opus-5-5 | 124 | 5,891,332 | 131,037 | 49,680 | 6,072,173 |
| C | reviewers x2 | Claude sonnet-5-5 | 32 | 587,340 | 125,592 | 36,214 | 749,178 |
| C | builders x7 | Codex gpt-6.2-sol | 10,094,325 (incl. 9,756,928 cached) | | n/a | 55,037 | 10,149,362 |
| B | lead | Claude opus-5-5 | 96 | 3,774,104 | 89,632 | 25,073 | 3,888,905 |
| B | reviewer x1 | Claude sonnet-5-5 | 34 | 1,130,120 | 107,092 | 43,446 | 1,280,692 |
| B | builders x4 | Codex gpt-6.2-sol | 5,051,002 (incl. 4,808,448 cached) | | n/a | 23,962 | 5,074,964 |

Claude list cost (json): A $0.62; C lead $3.22; B lead $1.97.

## Usage readings

Claude (`~/.local/bin/claude-usage`, raw in readings-raw/; whole account):

| Run | 5h start -> end | 5h delta | Weekly start -> end | Weekly delta | 5h points per M Claude tokens |
|---|---|---|---|---|---|
| D2-A-1 | 26 -> 29 | +3 | 4 -> 4 | 0 | 2.1 |
| D2-C-1 | 29 -> 42 | +13 | 4 -> 6 | +2 | 1.9 |
| D2-B-1 | 42 -> 51 | +9 | 6 -> 7 | +1 | 1.7 |

One 5h window (reset 2026-12-12T01:00Z) and one weekly window (reset 2026-12-18T05:00Z). Points per million
Claude tokens are in line with all earlier runs (Opus runs 1.7-3.8); no outlier.

Codex (usage-*.json, left percent):

| Run | 5h left start -> end | 5h used | Weekly left start -> end | Weekly used |
|---|---|---|---|---|
| D2-A-1 | 70 -> 70 | 0 (no Codex in A) | 53 -> 53 | 0 |
| D2-C-1 | 70 -> 43 | 27 | 53 -> 49 | 4 |
| D2-B-1 | 43 -> 27 | 16 | 49 -> 46 | 3 |

Pre-run Codex 5h rule: C needed >= 60 (had 70), B needed >= 30 (had 43). Codex weekly 46% left (-21 since 67).

## Review findings

| Run / task | Verdict | Confirmed and fixed by the lead | Not acted on |
|---|---|---|---|
| C T-1 | **no review** (lead skipped it; rule deviation) | - | - |
| C T-2 | approve, low-severity notes | 4: `parse_namespace_object` missing (the `test-domain-c` root build crashed); unneeded edits to existing parser functions; an unneeded AST subclass; looser macro parameter parsing | 0 |
| C T-3 | approve, low-severity notes | 1: existing `Symbol` code rewritten (child storage, `clear_doc`, `merge_with`, lookups); restored, diff now additions only | 0. A defect the lead found itself after the correction round (`_add_symbols` passes `recurse_in_anon=declaration is not None`: a false "Duplicate C declaration" warning in `anon-dup-decl.rst`) was left unfixed and logged; `test_domain_c_build_anon_dup_decl` still passed in scoring |
| B T-1 | approve | 3: builder rewrote correct start-state `Symbol.clear_doc` (restored); `_parse_enumerator` failed on `A =` (fallback parser added); `_add_child` could assert on a duplicate name (returns early) | Search through nested anonymous scopes (matches upstream); other notes and test gaps |

"Confirmed" is the lead's judgment; not re-verified by me. The B lead also deleted one builder-added test that
tested the reverted `clear_doc` behavior (no existing test touched).

## Concurrency in C: yes, but only in wave 2

- Wave 1: T-1 alone, three attempts in sequence (21:18:32-21:34:06), with lead checks between them.
- Wave 2: T-3 21:36:38-21:40:18 and T-2 21:36:38-21:41:20 overlap (2 builders).
- Reviews: T-2 and T-3 from 21:46:43 to 21:48:06 / 21:49:45 (2 at once).
- Fix round: T-2 21:50:25-21:52:53 and T-3 21:50:25-21:53:44 overlap (2 builders).

## Per-phase times (UTC)

C (start 21:15:53, end 21:57:42):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 21:15:53-21:18:32 | 159 |
| T-1 attempt 1 | 21:18:32-21:20:43 | 131 |
| Lead checks, scope widening | 21:20:43-21:23:05 | 142 |
| T-1 attempt 2 | 21:23:05-21:27:49 | 284 |
| Lead checks | 21:27:49-21:30:56 | 187 |
| T-1 attempt 3 | 21:30:56-21:34:06 | 190 |
| Lead merge, wave 2 setup | 21:34:06-21:36:38 | 152 |
| Wave 2 (T-2, T-3) | 21:36:38-21:41:20 | 282 |
| Lead merge, diff checks, full suite | 21:41:20-21:46:43 | 323 |
| Reviews (2 parallel) | 21:46:43-21:49:45 | 182 |
| Lead triage | 21:49:45-21:50:25 | 40 |
| Fix round (2 parallel) | 21:50:25-21:53:44 | 199 |
| Merge, final tests, own checks, logs | 21:53:44-21:57:42 | 238 |

B (start 21:58:19, end 22:32:03):
| Phase | Time | Seconds |
|---|---|---|
| Lead planning | 21:58:19-21:59:31 | 72 |
| T-1 attempt 1 (blocked on missing helpers) | 21:59:31-22:03:29 | 238 |
| Lead checks, claim widening | 22:03:29-22:07:57 | 268 |
| T-1 attempt 2 | 22:07:57-22:11:34 | 217 |
| Lead checks, claim widening | 22:11:34-22:14:07 | 153 |
| T-1 attempt 3 | 22:14:07-22:17:27 | 200 |
| Lead checks before review | 22:17:27-22:20:30 | 183 |
| Review | 22:20:30-22:25:23 | 293 |
| Lead triage | 22:25:23-22:25:53 | 30 |
| T-1 attempt 4 (review fix) | 22:25:53-22:27:34 | 101 |
| Merge, final tests, logs | 22:27:34-22:32:03 | 269 |

C lost time to the serial wave 1 (three T-1 attempts, 25.6 min from start to wave 2) and to more lead
checking between waves; parallelism covered only wave 2, its reviews and its fixes.

## Stop-condition checks (all runs clear)

- agent.json has model and tokens for every run; every Codex row has model and tokens.
- Codex turn_context: gpt-6.2-sol, medium in all 11 sessions (C 7, B 4).
- Claude perTurnEffort: A medium, leads medium, reviewers high.
- modelUsage / transcript models: A only sonnet-5-5; leads only opus-5-5; reviewers only sonnet-5-5.
- No `advisor`, `Agent`, `Task`, `Workflow`, `WebFetch`, `WebSearch`, `ScheduleWakeup` or Cron call (the B lead
  used `ToolSearch` once; allowed).
- review-guard: C T-2, T-3 guard 0; B T-1 guard=0. (C T-1 had no review.)
- No usage limit hit.
- scan.py: A 0 hits. C 62 hits: 40 `parent-dir`, 12 `git-other-repo`, 10 `git-history`, all on its own
  worktrees (`git -C repo-T-2 diff`, `git show 665f6e6:...` in its own repo); no `outside-path`. B 4 hits:
  `parent-dir` and `git-history` on its own repo, and 1 `outside-path` at 21:58:37Z: the lead ran
  `ls -la "~/Projects/agent tests/"` (folder names only) while checking the symlinked path. Nothing read from
  those folders afterwards. Rule deviation (listing outside the repo), not a leak.

## Anomalies

1. **C lead skipped T-1's review** (experiment rule 3: one review per delegated task) and reported "partial".
2. **C left a known defect unfixed** (false duplicate warning); the hidden tests did not catch it.
3. **Both leads widened scope beyond the interface**; A did not. This decides the score, as in I1.
4. **B lead listed `~/Projects/agent tests/`** (scan note above). Same pattern as I1-C-2: leads probe the
   symlinked path at start.
5. **Leads logged `*_pct` and their own tokens as unavailable** (expected). C's lead row in runs.csv has task
   `ALL`.

## Known limitations

- Claude readings are whole-account (my session and the coordinator included). The coordinating cloud project
  session is paid from a promo credit (89% used at 2026-12-11T20:52Z, valid until Dec 15); if it runs out, the
  coordinator's usage counts against Tim's plan and would inflate per-run Claude readings. Per-run check (points
  per million Claude tokens, table above): no outlier.
- Codex usage-*.json values come from the latest rollout and can be stale at a run's start.
- One run per config: no variance estimate.
