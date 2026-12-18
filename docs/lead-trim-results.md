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

Pending.

## Judge notes

Pending.
