# Phase 3 results: Commit0 tinydb, single agent vs workflow

Run on 2026-12-08 on the user's Mac. Setup and rules: `~/Projects/commit0-tinydb/PHASE3.md`.
Library: Commit0 `tinydb` (stubbed, 201 unit tests). Reference code 201/201, stubs 0/201.
Score: `commit0 evaluate --backend local` (Docker). Claude figures from the desktop app usage tool
(percent of the window used); Codex figures from `scripts/usage.py`. One run per arm, same 5-hour window.

| | Baseline (one agent) | Workflow (lead + builders + reviewers) |
|---|---|---|
| Who | one `claude -p` Sonnet session, 63 turns | Opus lead; 5 Codex Sol builds (4 medium, 1 high) + 1 fix; 5 Claude Sonnet reviews |
| Pass rate | 201/201 | 201/201 |
| Wall time | 2 min 16 s | 13 min 26 s |
| Claude 5-hour | +4 points (20 -> 24) | +11 points (24 -> 35) |
| Claude weekly | +1 point | +1 point |
| Codex 5-hour | 0 | +14 points (83 -> 69) |
| Codex weekly | 0 | +2 points |
| Tokens | Sonnet: 23k out, 145k cache write, 548k cache read (API equivalent $0.87) | Codex: 313k (39k, 32k, 85k, 69k + 38k fix, 51k); Claude: not available |

Per-task rows: `arms/workflow/.workflow/log.csv` in the Phase 3 folder.

## The three Phase 3 questions
1. **Handoff cost.** For this library the workflow cost almost 3x the Claude 5-hour share of the
   single agent (11 vs 4 points) and added 14 points of Codex. Most of the Claude share is the
   lead (Opus) and five reviews, not building. The single agent finished 6x faster at the same pass rate.
2. **Can small tasks skip review?** 4 tier-1 reviews found no defects. The one tier-2 review (T-4,
   table.py) found a real defect that would have cost 1 of 201 tests (`test_read_once`); the builder
   fixed it in one retry. Weak evidence (5 reviews) for: skip review at tier 0-1, keep it at tier 2+.
3. **Startup cost per handoff.** Codex `codex exec` builds used 32k to 85k tokens per task. The
   per-call share for startup alone was not separable from these totals, so it stays open.

## Caveats
- One run per arm, one small library. tinydb is public and well known, so both arms may recall it;
  the 2-minute baseline suggests that.
- The workflow arm's Claude figure includes the lead's own overhead on Opus.
- Builders could not run the full suite until the last task, because the modules depend on each other.
  The T-4 defect showed up only through a reviewer-built stand-in for the database module.
- `route.py` showed a decision card for the first task: the Codex reading was 22 minutes old, so it
  was stale. Codex readings refresh only when Codex runs. The lead proceeded (Codex had 83% left).

## Suggested follow-ups
- Repeat on a larger Commit0 library (for example `voluptuous` or `marshmallow`), where a single
  context may not hold the whole library, before drawing a routing rule.
- Run the lead on Sonnet in one workflow run to measure lead overhead.
- Consider skipping review for tier 0-1 tasks, after more data.
