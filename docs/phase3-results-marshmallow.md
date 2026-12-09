# Phase 3 results, run 2: Commit0 marshmallow, single agent vs workflow

Run on 2026-12-09 on the user's Mac. Setup and rules: `~/Projects/commit0-marshmallow/PHASE3.md`.
Library: Commit0 `marshmallow` (stubbed, 1229 unit tests, about 2,500 lines of source, 73 stubbed bodies).

**Both the library and the lead model changed from the tinydb run** (tinydb with an Opus lead, then
marshmallow with a Sonnet 5.5 lead). Differences from run 1 cannot be assigned to one of the two changes.

Score: `commit0 evaluate --backend local` (Docker). The reference solution scores 1227/1229 there, although its
own pytest run passes all 1229 (the scorer loses 2 test ids), so **1227/1229 is the maximum**. Claude figures
were **typed by the user** from the desktop app (percent used) at the start and end of each arm. Codex figures
come from `scripts/usage.py`. One run per arm, back to back in the same 5-hour window.

| | Baseline (one agent) | Workflow (Sonnet lead + builders + reviewers) |
|---|---|---|
| Who | one `claude -p` Sonnet 5.5 session (medium effort), 97 turns | Sonnet 5.5 lead; 5 Codex Sol builds (T-1 to T-3 medium, T-4 and T-5 high) + 1 fix (medium); 5 Claude Sonnet reviews (T-4 and T-5 at high) |
| Score (Docker) | 1227/1229 (maximum) | 1227/1229 (maximum) |
| Local pytest | 1228/1229 | 1228/1229 |
| Wall time | 7 min 2 s | 29 min (start to final score; includes 5 reviews, 1 fix and scoring) |
| Retries | 0 | 1 (T-4, after review) |
| Reviewer findings | not applicable | 2 confirmed (1 real, 1 low), see below |
| Claude 5-hour (typed) | +7 points (6 -> 13) | +15 points (13 -> 28) |
| Claude weekly (typed) | +1 point (45 -> 46) | +2 points (46 -> 48) |
| Codex 5-hour | none used | unavailable (the start reading was stale; only T-5 has a valid 5-hour delta, +6 points) |
| Codex weekly | none used | +4 points (95 -> 91 left) |
| Tokens | Sonnet: 74k output, 177k cache write, 3.45M cache read (API equivalent $1.79) | Codex builds: 445,936 (61,058 + 57,709 + 54,705 + 161,981 incl. fix + 110,483). Claude reviewers: 311,125 (47,727 + 41,294 + 21,511 + 135,047 + 65,546). Lead tokens: unavailable |

The two local pytest runs fail only `test_version_attributes_deprecated`, which needs the package installed;
Docker scoring installs it, so it is not a code failure. Per-task rows: `arms/workflow/.workflow/log.csv` in the
Phase 3 folder (T-1 to T-5, dated 2026-12-09).

## Reviewer findings
| Task | Tier | Review | Result |
|---|---|---|---|
| T-1 utils, error_store, registry, exceptions, orderedset | 1 | Sonnet medium | 1 low, confirmed at the line: `pprint` lost OrderedDict order. No test covers it. The lead fixed the one line. |
| T-2 validate | 1 | Sonnet medium | PASS. 1 note from memory of upstream (URL unicode hostnames), not confirmed. |
| T-3 decorators | 1 | Sonnet medium | PASS, no findings. |
| T-4 fields | 2 | Sonnet high | **1 real defect**, confirmed at the line and by test: `Nested._serialize` and `Pluck._serialize` returned `None` before loading the schema, so `test_registry.py::test_invalid_class_name_in_nested_field_raises_error` would fail. The builder fixed it in one retry. 2 further notes (Float/Decimal NaN on dump, TimeDelta on dump) came from memory of upstream and were not confirmed, so they were not acted on. |
| T-5 schema | 2 | Sonnet high | PASS. 5 low notes from memory of upstream, not verified. |

## The three Phase 3 questions
1. **Handoff cost.** The workflow used about 2.1x the Claude 5-hour share of the single agent (15 vs 7
   points; weekly +2 vs +1), plus 4 points of Codex weekly use, and took about 4x as long (29 vs 7 min) for the
   same score. On tinydb the ratio was 2.75x (11 vs 4) with an Opus lead, but the library also changed, so the
   Sonnet lead's effect cannot be isolated. The Claude share here is the lead plus five reviews (the reviewers
   alone used 311k tokens), not the building.
2. **Can small tasks skip review?** Tier 1 reviews (T-1, T-2, T-3): 1 low defect that no test covers, nothing else.
   Tier 2 reviews (T-4, T-5): 1 real defect in T-4, none in T-5. Together with tinydb (4 tier-1 reviews with
   no defects, 1 tier-2 review with one real defect), tier 2 is where reviews paid off in both runs. Weak evidence
   (10 reviews in total) still supports skipping review at tier 0 to 1 and keeping it at tier 2+. One
   qualification: the T-4 defect lives in a test file (`test_registry.py`) that the builder was not given, and
   the full suite could not run until T-5. The final full-suite run would probably have shown it, at the cost
   of a later and more expensive fix.
3. **Startup cost per handoff.** A Codex build used 54,705 tokens for T-3, a change of 20 lines in one file,
   and 57,709 to 61,058 for T-1 and T-2, against 110k to 137k for the two large files. That points to a floor of
   about 55k tokens per `codex exec` call here (32k on tinydb, with a different prompt and spec). The split
   between startup and work is still not separable from these totals.

## Caveats
- One run per arm, one library. Both arms hit the scorer's maximum, so pass rate does not separate them; only
  cost and time do. The baseline finished the whole library in 7 minutes, so marshmallow may also be familiar to
  both arms (the library is public).
- Claude figures are typed whole-account percentages. They include the lead's own work on Sonnet, this chat's
  overhead, and the setup and scoring done between the arms. The baseline start (6%) was typed before the
  baseline began and the workflow start (13%) equals the baseline end, so the baseline figure includes the
  time spent scoring it.
- The spec was wrong at first: `exceptions.py` and `orderedset.py`, and helper functions in several files,
  were stripped entirely, not only stubbed. The lead found this from the baseline's diff and widened the
  T-1 claim before any build, so no builder was blocked on it.
- `schema.py` was stubbed until T-5, so the suite could not import for tasks T-1 to T-4. Builders verified in a
  throwaway copy with `Schema._get_fields` patched to return `[]`. 162 of the T-4 tests could not run until
  T-5. The lead repeated the T-4 check independently (510 passed, 162 failed, same as the builder).
- The tinydb task rows were copied into the marshmallow `log.csv` by mistake and used by `route.py` for its
  cost estimates ("median of 3") until they were removed after T-5. They did not change a routing decision.
  T-2 to T-5 were routed AUTO to Codex Sol. At T-1 the first `route.py` call showed a decision card because the
  Codex readings were stale (Codex had not run since the day before, weekly 95% left). The lead went ahead
  because the user had asked for Sol builders.
- Codex 5-hour use is unavailable for the arm as a whole, because the start reading was stale (the 5-hour
  window had reset). Claude per-task use is unavailable, because the figures were typed only at arm boundaries.
- Reviewer notes "from memory of upstream" are the reviewer's recollection of marshmallow 3.21; nothing in the
  repo confirmed them, and agents were not allowed to read the upstream history, so they were not acted on.

## What I would test next
- A library where the baseline does not reach the maximum in minutes (a bigger or less well known one), so
  quality can separate the arms, not only cost.
- The same workflow with the dependency order changed so the core class (here `Schema`) is built first, so
  every builder can run the real suite instead of a patched copy.
- A run with no reviews at tier 1 and reviews kept at tier 2, to measure the saving directly.
- A repeat of the baseline and the workflow on marshmallow, to get a spread, before any routing rule.
- Sonnet builders against Sol builders for the same split, to see whether the 55k-token floor per Codex call
  matters for the Claude 5-hour share.
