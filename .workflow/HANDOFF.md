# tstack handoff

## Current state

`feature/log-row-check` (draft PR 43, spec `docs/specs/log-row-check.md`): `plan.py --archive`
refuses a task with no `log.csv` row or no `runs.csv` lead row (T-43); `agent-run.py` shows
`plan.py`'s stderr when the brief check crashes (T-44); `LEAD.md` step 4, `logging.md`,
`lead-rules.md` and `decisions.md` name the refusal (T-45, `LEAD.md` 920 words). Results:
[docs/log-row-check-results.md](../docs/log-row-check-results.md). The delegation smoke test missed
its pass bar: one of 2 Claude leads built a builder-path task itself (items 2 to 4). Not merged: Tim
merges.

Probe pass (T-47, Codex Sol medium): two failing tests. Confirmed: `agent-run.py` read a planner
crash after stdout text as an incomplete brief; fixed in T-48 (196 tests pass). Rejected: a `log.csv`
field over 131,072 characters makes `--archive` exit 2 with the csv module's field-limit error; log
fields are short by procedure, and the archive still refuses rather than changing anything.

## Next steps
1. Tim reviews and merges PR 43.
2. Decide what to do about leads skipping `plan.py`'s builder path (no rewording in this spec). One
   option: a check, for example `plan.py --archive` comparing the path with `runs.csv` builder rows.
3. Codex lead spec (the `workspace-write` sandbox makes `.git` read-only).
4. Older items still open: run the full tests on the Windows PC; one Claude researcher run with
   `--live` (Tim approves each time); Phase 6; `@playwright/cli` 0.1.27 update if wanted.

## Known limitations
- The archive check tests that rows exist, not their values: a lead row with 0 seconds passes.
- See the previous handoff in `project-log/handoffs.md` for the rest (still current).

## Context for the next lead
- Smoke harness: `~/Projects/.log-row-check/smoke`; smoke projects `~/Projects/smoke-log-row-check`
  and `~/Projects/smoke-lrc-1`, `-2` are disposable after PR 43 merges.
