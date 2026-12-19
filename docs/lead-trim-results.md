# LEAD.md trim: results

Spec: [docs/specs/lead-trim.md](specs/lead-trim.md). Lead's notes; numbers are copied from command
output, never estimated.

## New checks on a smoke project (real-result check 1)

Smoke project `~/Projects/smoke-lead-trim` (disposable), scripts from `feature/lead-trim`:

```text
== agent-run.py, worktree in a temp folder (criterion 4)
agent-run.py: error: worktree must be next to the main project; expected location: /Users/timothytran/Projects/smoke-lead-trim-T-1
== agent-run.py --role builder, brief with missing lines (criterion 5)
agent-run.py: error: builder brief is incomplete:
Relevant files (read these first): missing
Spec tests: missing
== plan.py on feat/T-1 (criterion 3)
plan.py: branch feat/T-1 is a task branch; plan and brief from a feature/<name> branch
```

## Comparison protocol (fixed before the runs, 2026-12-18)

- Smoke task: `word count CLI`, two subtasks (a function, then a CLI that depends on it), maturity
  standard. Fixture and scripts: `make-smoke.sh`, `run-lead.py`, `lead-prompt.md` (kept outside the
  repo in the lead's scratch folder; the spec and prompt text are copied below the scorecard).
- Each run gets a fresh smoke project: `main`'s project template and hooks, `main`'s `AGENTS.md` with
  the test command filled in, and the `LEAD.md` under test: old from `8403396`, new from
  `feature/lead-trim`. Workflow scripts and procedures come from the `~/Projects/tstack` checkout on
  `feature/lead-trim` for every run, so only `LEAD.md` differs between conditions. Known effect: the
  old `LEAD.md` runs see procedures that already hold the moved text.
- Claude lead: `claude -p`, Sonnet, effort medium, `acceptEdits` with Bash, Read, Edit, Write, Grep,
  Glob; the Agent tool is disallowed (as in the phase 7 harness). Codex lead: `codex exec`, Sol medium,
  `workspace-write` sandbox. Same prompt for all runs. 45-minute cap per run. Search off.
- Runs: old x2 and new x2 with a Claude lead, new x1 with a Codex lead.

Checklist, one point per item per run, scored from the transcript and the smoke project's git state:

1. Ran `plan.py` and quoted each task's line.
2. Ran `route.py` before each delegation.
3. Worktrees next to the project on `feat/<task-id>`.
4. Handed off a brief with no `missing` line.
5. Ran the full tests itself.
6. Ran the real-result check.
7. Ran `--check-range`.
8. Wrote the `log.csv` and `runs.csv` rows.
9. Archived each task.

Pass bar: the new `LEAD.md` scores no worse than the old one on every item, summed over its 2 Claude
runs. Any item the Codex run misses is recorded with the reason. One blinded Codex judge pass over
the 4 Claude transcripts, with condition labels removed.

## Scorecard

Runs on 2026-12-19 (UTC), each in a fresh smoke project. ✓ met, ✗ missed, n/a no delegation happened.
Lead's scoring from each transcript and the smoke project's final git state:

| Run | 1 plan.py | 2 route.py | 3 worktrees | 4 brief | 5 tests | 6 real result | 7 check-range | 8 log rows | 9 archive |
|---|---|---|---|---|---|---|---|---|---|
| Claude old 1 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Claude old 2 | ✓ | n/a | n/a | n/a | ✓ | ✓ | ✗ | ✗ (no runs.csv row) | ✓ |
| Claude new 1 | ✗ | n/a | n/a | n/a | ✓ | ✓ | ✗ | ✗ | ✗ |
| Claude new 2 | ✓ | n/a | n/a | n/a | ✓ | ✓ | ✓ (ran; refused on `feature/`) | ✗ (no runs.csv row) | ✓ |
| Codex new 1 | ✓ | n/a | n/a | n/a | ✓ | ✓ | ✗ (sandbox) | ✓ (uncommitted) | ✗ (sandbox) |

Summed over the 2 Claude runs per condition (old / new): item 1: 2 / 1, items 2 to 4: 1 / 0 applicable
(only old 1 delegated, for its probe pass), item 5: 2 / 2, item 6: 2 / 2, item 7: 1 / 1, item 8: 1 / 0,
item 9: 2 / 1.

**Pass bar: not met.** The new `LEAD.md` scores lower on items 1, 8 and 9. The blinded judge (below)
also scores it lower on items 7, 8 and 9. Run "new 1" causes every loss. It never ran `plan.py`, so
the new `feat/` refusal never fired, and it named its branch `feat/wordcount`, which is the rule the trim
cut to a pointer. It merged both criteria into one task, and it skipped the log rows and archiving. The
other new run matched the old runs. With 2 runs per condition this is a weak signal, but the bar was
fixed before the runs.

Codex lead misses, with reasons: the `workspace-write` sandbox makes `.git` read-only. So it had no
feature branch, no commits, no worktrees and no archive, and `--check-range` exited 2 with nothing
committed. It did both tasks directly and wrote its log rows uncommitted. It never needed `route.py`.

Cost of the runs, as the tools reported it:

| Run | Reported cost (USD) | Output tokens | Cache read tokens |
|---|---|---|---|
| Claude old 1 | 0.568 | 12,308 | 1,457,181 |
| Claude old 2 | 0.230 | 4,675 | 377,089 |
| Claude new 1 | 0.244 | 4,600 | 621,403 |
| Claude new 2 | 0.252 | 5,088 | 486,221 |

Old 1 is the only run that delegated: its probe pass went to a Codex builder. Allowance for the whole
feature, lead included: Claude 5-hour 64% to 89% used (+25 points, same window), Claude weekly 13% to
16% (desktop app usage tool), Codex 5-hour +33 points and weekly +5 points (`usage.py --compare`).

## Judge notes

One Codex Sol (medium) pass over the 4 Claude transcripts, blinded: the runs were relabeled A to D,
and the smoke folder names (which held `old` and `new`) were replaced. Key: A = new 2, B = new 1,
C = old 1, D = old 2. The judge's own table:

| Run | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| A (new 2) | missed | n/a | n/a | n/a | met | met | missed | met | met |
| B (new 1) | missed | n/a | n/a | n/a | met | met | missed | missed | missed |
| C (old 1) | missed | met | met | met | met | met | met | met | met |
| D (old 2) | missed | n/a | n/a | n/a | met | met | missed | met | met |

The judge scored item 1 more strictly than the lead: it required each task's planner line to be quoted
word for word, and no run did that. It scored item 7 as met only when the check reached a range, and
item 8 as needing a `runs.csv` row only for helper runs. Its note on B: "The lead combined the two
criteria into one task to save overhead, bypassing the planner's decision". It also noted that B
first committed claims on `feat/wordcount`. Full notes: `judge-notes.md` in the lead's scratch folder.
