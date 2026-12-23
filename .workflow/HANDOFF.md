# tstack handoff

## Review of lead code, small changes, defect counts

Branch `feature/review-small-build`. See the [spec](../docs/specs/review-small-defects.md) and
[results](../docs/review-small-defects-results.md). Its PR is open for review and must not be merged before
T-63 is done, because `plan.py` would enforce rules that the instructions do not explain.

T-62 added the archive checks. T-64 probed them. Both are archived.

## Remaining work

- T-63: the rule text, criteria 3, 4, 6, 8, 10, 11 and 12. The task row and claim exist.
  A cloud session could not edit the rule files, so nothing of T-63 is written yet.
- Real-result check 3: one small change from start to finish, with its task and line counts.
- An independent look at the fix commit `a7f22d6`, which no second reviewer has read.
- Codex is out of allowance as of 2026-12-22. The user wants Sonnet for every helper.

Earlier follow-ups: [project next steps](../docs/project-context.md#next-steps).
