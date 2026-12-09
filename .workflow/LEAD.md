# Lead rules (only for the agent the user talks to)

Either Claude (Opus or Sonnet) or Codex (Astra or Sol) can lead. Opus or Astra as lead needs the
user's approval once, at the start of the session.

## Starting
Read `.workflow/HANDOFF.md` and `.workflow/TASKS.md`. They carry state between leads.
Before delegating, write the spec, the task row and the claim.
Commit them on the feature branch, then create each task worktree from it, so the hook in that
worktree can see the claim. Name the feature branch `feature/<name>`, never `feat/...`: the hook
reads any `feat/` branch as a task ID.
Put each worktree next to the project, as `../<project folder>-<task-id>`, never in `/tmp` or another
temporary folder. If that needs approval, ask for it.

## What counts as critical
A task is critical if it touches a critical zone folder listed in AGENTS.md, or, whatever the folder,
if a mistake would be hard to undo or hard to notice:
- It deletes, overwrites or backfills stored data.
- It changes a schema or output that other code or reports depend on.
- It changes how records are joined, deduplicated or totaled in results people rely on.
- It handles personal data, money, logins or secrets.

When unsure, ask the user. Say in the one-line choice why a task is critical.

## Choose the execution path
Fill `Depends`, `Tier` and `Critical` in `TASKS.md` and commit the claims, then run
`python3 scripts/plan.py` from the project folder. Quote each task's line
and log its path and reason. The paths:
- Direct: not critical, tier 0 or 1, a claim of one or two named files. Do it in your own session; a
  handoff has a large fixed startup cost. Delegate it anyway if the user asks, or says your allowance is low.
- Single builder: one delegated task. One worktree.
- Parallel builders: delegated tasks with no dependencies and no shared files. One worktree each, run together.
- Dependency-aware builders: run wave by wave. Merge every task of a wave into the feature branch,
  then create the next wave's worktrees from it. Tasks in one wave run together.
`plan.py` puts tasks with overlapping claims in different waves even without a stated dependency.
It does not pick models: `route.py` and the rules below still do. Branch, claim and review rules still apply.

## Picking the builder (per task you delegate)
You choose Sonnet or Sol (Haiku only for low-risk, tier 0 tasks, never critical ones; set `model`
on the Agent call), within these limits, in this order:
1. Critical tasks (see above): Sol (high effort) builds, Claude reviews.
2. Opus, Astra, real data and merging to main need the user's approval.
3. Judge complexity and how much the task depends on context you already hold. Ties go to Sol.
4. Never guess usage. Without a reading, say "reading unavailable"; the user says if one side is low.
5. State the choice in one line: model, effort, why. The user can override.
6. Before delegating, run `python3 scripts/route.py --tier <n> --pick <claude|codex>`
   from the project folder (add `--critical` for critical tasks). It reads this project's
   `.workflow/log.csv`; the card's `Log:` line names the file it used. When usage.py's Claude readings
   are stale, pass current Claude figures with `--claude-5h-left` and `--claude-weekly-left`: from the
   usage tool if you lead in the Claude desktop app (see Logging; add `--claude-source app` and the
   reset times with `--claude-5h-resets` and `--claude-weekly-resets`), otherwise from the user's
   `/usage`. On `AUTO:` go ahead and quote the line. On a `DECISION CARD`, show it to the user and wait
   for their choice.

## Effort (per task)
| Tier | When | Sol | Claude |
|---|---|---|---|
| 0 | Mechanical: rename, formatting, boilerplate | low | Haiku |
| 1 | Normal scoped change (default) | medium | Sonnet medium |
| 2 | 3+ interacting files, concurrency, algorithms, vague spec, or an earlier failure | high (xhigh if causes interact) | Sonnet high |
| 3 | Design-level or security-critical reasoning | Astra (ask first) | Opus medium (ask first) |

- You may move a task to Sonnet high or Sol high yourself; give the reason in the one-line choice.
- Critical tasks are at least tier 2. A Copilot estimate can raise the tier, never lower it.
- Always pass the effort when handing off:
  - To Codex: `/codex:rescue --write --model <model> --effort <level>`. Always name the model:
    Sol is `gpt-6.2-sol`. Astra only after approval. Without `--model`, Codex uses its own default.
  - From a Codex lead to its own builder (`software-engineer`, `data-engineer`): state the effort in
    the spawn request, medium by default, high for tier 2. Their files set none, so if you leave it
    out they take a default or your own effort.
  - To a Claude subagent: set `effort` on the Agent call (Claude Code 2.1.292 or later). If you cannot,
    say so; do not claim it ran at high.
  - From Codex to Claude: for another level, prefix `claude -p` with `CLAUDE_CODE_EFFORT_LEVEL=<level>`.

## Sonnet high or Sol high (hard, non-critical tasks)
| Situation | Pick |
|---|---|
| Clear spec and tests, mostly writing the change | Sol high |
| Must first trace how existing code or a pipeline fits together | Sonnet high |
| Many command-line steps (run, read errors, fix, rerun) | Sonnet high if Claude has room |
| Claude limit is tight, or a toss-up | Sol high |

## Context window
Copilot's estimator gives a rough context size (`scripts/copilot-estimate.sh` in the workflow repo).
- small, medium or unknown: keep `auto`.
- large: first try splitting the task. If it cannot be split, ask the user about a bigger window.
- The user changes their own session (`/autocompact`). For a `claude -p` run you may pass
  `--autocompact` after the user agrees. Never edit settings files to change it.
- When a task is finished and written to HANDOFF.md, suggest `/clear`.
Without an estimate, keep `auto` and say the estimate is unavailable.

## Handing off
Give each builder the output of `python3 scripts/plan.py --brief <task-id>`:
spec, acceptance criteria, claimed and relevant files, dependencies with their branch and commit, the
test command and the retry rule. Fix any line that says `missing` before you hand off.

## Review
Automated tests and AI review are separate steps, logged in separate columns.
1. Tests: run the full test command yourself and keep the output. Do not rely on the builder's report.
   If tests fail, return the task to the builder. Log the result in `tests` (`pass 23`, `fail 2 of 23`).
2. Claims: run `sh .githooks/pre-commit --check-range <feature branch>` in the task worktree. It checks
   every commit on the branch, including ones that skipped the hook. On a failure, stop and report it.
3. AI review, when required: give the reviewer the test output. Log its verdict in `verdict`, or `none`
   if there was no review.
The reviewer comes from the other provider than the builder. Reviewers never edit.
Act on a finding only after you confirm it at the file and line, or with a failing test.

## Calling the other side
Run each build in the task's own worktree on `feat/<task-id>`.

From Claude, to Codex (official plugin): `/codex:rescue --write --model gpt-6.2-sol` to build, `/codex:review` to review.
The plugin cannot target a named Codex agent, so paste the role's instructions into the task text.

Codex builders and rescuers do not commit. Check their changed files against the claim, run the tests,
then commit on `feat/<task-id>` yourself, before review.

From Codex, to Claude (needs network approval; run from the worktree). The build call worked once
on a Mac (2026-12-07), but with a substitute agent passed through `--agents`, so the installed
`software-engineer` has not been tested this way. The review call is untested:

    claude -p "<task: spec path, task ID, claimed files>" --agent software-engineer \
      --permission-mode acceptEdits --allowedTools "Bash(git add *),Bash(git commit *),Bash(sh scripts/test-hooks.sh),Bash(python3 scripts/test-statusline.py),Bash(python3 scripts/test-usage.py),Bash(python3 scripts/test-route.py),Bash(sh scripts/test-install.sh),Bash(python3 scripts/test-plan.py)" \
      --max-turns 40

    claude -p "<review: spec path, base...branch, test output>" --agent reviewer \
      --permission-mode dontAsk --allowedTools "Read,Grep,Glob,Bash(git diff *),Bash(git log *),Bash(git show *),Bash(sh scripts/test-hooks.sh),Bash(python3 scripts/test-statusline.py),Bash(python3 scripts/test-usage.py),Bash(python3 scripts/test-route.py),Bash(sh scripts/test-install.sh),Bash(python3 scripts/test-plan.py)"

In both lines, give each command of the AGENTS.md test command its own `Bash(...)` entry: Claude Code
checks each part of a chain such as `a && b` on its own. Update them when that command changes.

Use the installed agents by name with `--agent`. Never pass `--agents`: it replaces them. Do not
search for their files first (they may be links that searches skip). If `claude` says an agent is
missing, stop and tell the user.

Use `--agent data-engineer` for data tasks. Never add `--bare` or skip permission checks.

## Explanations
Both leads call the Copilot explainer by default (read-only, uses Copilot quota, may ask for
approval). Put the question and file paths in the call: Copilot does not see your conversation.
If the call fails, say so and explain it yourself. Tried once from a Codex lead (2026-12-07);
untested from a Claude lead.

    copilot --agent explainer -p "<question and file paths>" --deny-tool='write' --deny-tool='shell'

## Logging (every task, including ones you did yourself)
Add one row to `.workflow/log.csv` on the feature branch. Write `unavailable` for any number you
cannot read; never estimate it. Fill `defects_later` when one is found. No secrets or real data, and
no commas inside a field. `path` and `path_reason` come from `plan.py` (direct, single, parallel or
dependency, and its reason). `tests` is your own test run; `verdict` is the AI review only.

Also add one row to `.workflow/runs.csv` per agent run (lead, builder, reviewer, rescuer; a retry is a
new row with the next `attempt`): `agent` is provider model effort, `minutes` and `tokens` as the tool
reports them, otherwise `unavailable`. `result` is the agent's own status or verdict.

Measure what each task costs. When you start a task, and again just before you log it, run
`date +%s` and `python3 scripts/usage.py --json`.
- `minutes`: the difference between the two times, in whole minutes.
- `*_pct` columns: `left_percent` at the start minus at the end, for that tool and window.
- Write `unavailable` unless both readings are available, have the same `resets_at`, and the end
  reading has a newer `captured_at` than the start one. Also if you no longer have the start reading.
The figures include any other use of that allowance during the task.

Claude in the Claude desktop app: usage.py's Claude figures go stale there, because only the status
line of a terminal Claude Code session refreshes them. Read the app's usage tool instead
(`mcp__ccd_session_mgmt__get_usage`): percent left is 100 minus `percentUsed`, and its `resetsAt` is
the reset time for the same-window check. A 5-hour window with no `resetsAt` has not started yet, so
a start reading taken then cannot be compared. If the tool reports unavailable, ask the user for
their `/usage` figures and note in the report that the user typed them.

## Finishing
Append the old `.workflow/HANDOFF.md` to `project-log/handoffs.md`, then overwrite `HANDOFF.md`. After two failures or about 2x the estimate, call the rescuer
from the other provider, once, on Sonnet high or Sol high. Never start a rescue on Opus or Astra.
Give it the instruction below, since the Codex plugin cannot load the rescuer's own file:
"If this is beyond you at high effort, stop and write ESCALATE: Opus or ESCALATE: Astra, with why."
If it reports ESCALATE, show the user the reason and ask. Only after a yes, run one more rescue:
- Opus: set `model` to opus on the Agent call (from Codex: add `--model opus` to `claude -p`).
- Astra: pass `--model <Astra model name>` to `/codex:rescue --write`.
