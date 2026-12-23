# Logging (lead only)

Every task gets a log row, including ones you did yourself.

Add one row to `.workflow/log.csv` on the feature branch. Write `unavailable` for any number you
cannot read; never estimate it. No secrets or real data, and no commas inside a field.
Fill `defects_later` as [described below](#defects-found-later). Copy `path` (direct, single, parallel or dependency) and `path_reason` from
`plan.py`. If you do a builder-path task yourself, put `override: <reason>` in `path_reason` and
keep the planned `path`. For a [small change](playbooks/small-change.md), put `small: <reason>` there.
`tests` is your own test run. `verdict` is the AI review only; [review.md](review.md) says when your own
code needs one and how to name a same-provider reviewer.

Also add one row to `.workflow/runs.csv` per agent run (lead, builder, reviewer, rescuer; a retry is a
new row with the next `attempt`). `agent-run.py` writes the row for runs it starts. For other runs use
`python3 ~/Projects/tstack/scripts/telemetry.py record-run` with the run's start and end times (ISO 8601, `Z`):
- a Claude Agent-tool subagent: `--provider claude --total-tokens <subagent_tokens> --token-source
  claude-agent-total` (the tool reports one total and no categories);
- a Codex run started another way: `--provider codex --session <session id>` reads its tokens from the
  Codex session log;
- your own lead row for the task: `--role lead`, started when you began the task (planning included)
  and ended after the integration check on the feature branch.
Token columns keep each provider's meaning (Codex input includes cached input; Claude input does not).
Never add tokens across providers, and never write 0 for a figure you do not have.
A resumed Codex session reports totals that include its earlier runs; start a fresh session per run.

Measure what each task costs. When you start a task, and again just before you log it, run
`date +%s` and save `python3 ~/Projects/tstack/scripts/usage.py --json` to a file outside the worktree.
- `started_at`, `ended_at`, `elapsed_seconds`, `agent_seconds`: from
  `python3 ~/Projects/tstack/scripts/telemetry.py task-summary --runs .workflow/runs.csv --task <task-id>`. Elapsed is wall
  clock; agent seconds add up every agent run, so parallel runs can make it larger than elapsed.
- `minutes`: elapsed, in whole minutes.
- `*_pct` columns: `python3 ~/Projects/tstack/scripts/usage.py --compare <start file> <end file> --started <start epoch>`.
  It accepts reset times up to 60 seconds apart (Codex reports them 1 to 2 seconds apart within one
  window) and rejects readings across a genuine reset, a stale start reading, and a rising percent
  left. Copy each `used_percent_delta`, or `unavailable` when it gives a reason.
The figures include any other use of that allowance during the task.

Claude in the Claude desktop app: usage.py's Claude figures go stale there, because only the status
line of a terminal Claude Code session refreshes them. Read the app's usage tool instead
(`mcp__ccd_session_mgmt__get_usage`): percent left is 100 minus `percentUsed`, and its `resetsAt` is
the reset time for the same-window check. A 5-hour window with no `resetsAt` has not started yet, so
a start reading taken then cannot be compared. If the tool reports unavailable, ask the user for
their `/usage` figures and note in the report that the user typed them.

For `route.py` in the desktop app, pass the same figures with `--claude-5h-left` and
`--claude-weekly-left`, plus `--claude-source app` and the reset times with `--claude-5h-resets` and
`--claude-weekly-resets`.

## Defects found later

`defects_later` counts the defects found in a task after it was archived.
- Blank: nobody has checked. Leave it blank when you log the task.
- `0`: a probe or later work checked the task and found none.
- After a probe, confirm the findings, then write a whole number in the last `log.csv` row of every task
  the probe covered. Count each defect once, for the task that caused it, and add it to any number
  already there. The [probe steps](playbooks/feature.md#probe-pass-once-per-feature) say which tasks count.
- For a bug found another way, add one for the task that caused it, if you know which (blank becomes `1`).
  Do not count a defect again when you fix a probe's finding.
- Old rows stay blank. Never guess a past value.

## Finishing

After a task is merged into the feature branch and the integration check passes, run
`plan.py --archive <task-id>` and commit. The command refuses a task without a row in
`.workflow/log.csv` or without a lead row in `.workflow/runs.csv`. For a builder path, it also
requires a builder or rescuer run for the task, or a `path_reason` starting with `override:`.
It also refuses:
- your own code without a `PASS` or `FAIL` verdict ([when a review is needed](review.md#your-own-code));
- a `small:` mark on a task outside the [small-change limits](playbooks/small-change.md);
- a probe while a task it covers has no whole number in `defects_later`.

It computes the path from the task row and claims. A row with `unavailable` for all figures counts
as logged. There is no flag to skip these checks.

Add `--no-branch` for your own task without a `feat/` branch. The command moves the row to
`project-log/tasks.md` and releases the claim. Archive one task at a time.
Append the old `.workflow/HANDOFF.md` to `project-log/handoffs.md`, then overwrite `HANDOFF.md`.
Name the PR in `HANDOFF.md` as "open for review". Omit merge status.
