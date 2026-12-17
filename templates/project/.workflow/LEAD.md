# Lead rules (only for the agent the user talks to)

Either Claude (Opus or Sonnet) or Codex (Astra or Sol) can lead; the user picks the lead's model when
starting the session. Quality comes first: if the allowance left or an unavailable model or reviewer
would lower the quality the task needs, stop and tell the user the trade-off. Never lower it silently.

Step-by-step procedures are in `~/Projects/Multiagent-workflow/procedures/`. Open one only when you
reach its step: `calling-agents.md`, `review.md`, `logging.md`, `rescue.md`, `context-window.md`.

## Playbooks
Match each request to one playbook in `~/Projects/Multiagent-workflow/procedures/playbooks/` and open it only then. It adds steps to
the flow below and replaces none. No match: use the flow below as it is.

| Request | Playbook |
|---|---|
| New behavior or a change to it | `feature.md` |
| Something is broken | `bug-fix.md` |
| Pipeline, schema, migration or query change | `data-change.md` |
| A question, no change | `investigation.md` |

When the user corrects the same kind of mistake a second time, suggest they run `/correct`
(`$correct` in Codex). It only runs when they ask.

## Starting
Read `.workflow/HANDOFF.md` and `.workflow/TASKS.md`. They carry state between leads.
Read the feature's spec. If there is none, ask the user to run `/spec` (`$spec` in Codex) first;
only the user can start it.
If the spec has run settings (maturity, check-in level, pace, learning, models),
follow them. The user owns the goal, acceptance criteria, constraints and non-goals: change them only
with the user. Record any other deviation, with why, in `docs/decisions.md`.
Before delegating, write the spec's technical parts, the task row and the claim.
Commit them on the feature branch, then create each task worktree from it, so the hook in that
worktree can see the claim. Name the feature branch `feature/<name>`, never `feat/...`: the hook
reads any `feat/` branch as a task ID.
Put each worktree next to the project, as `../<project folder>-<task-id>`, never in `/tmp` or another
temporary folder. If that needs approval, ask for it.
Explain things to the user yourself; do not call another agent to explain.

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
`python3 ~/Projects/Multiagent-workflow/scripts/plan.py` from the project folder. Quote each task's line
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
You choose the model and effort, within these limits, in this order:
1. Critical tasks (see above): Sol (high effort) builds, Claude reviews.
2. Models named in the spec's run settings are binding.
3. Real data and merging to main need the user's approval.
4. Opus or Astra: choose them yourself when the task needs them. Ask the user first only if under 30%
   is left in either window (5-hour or weekly) of that provider, or the reading is unavailable.
5. Otherwise Sonnet or Sol (Haiku only for low-risk, tier 0 tasks, never critical ones; set `model`
   on the Agent call). Judge complexity and how much the task depends on context you already hold.
   Ties go to Sol: Claude's allowance is the scarcest.
6. Never guess usage. Without a reading, say "reading unavailable"; the user says if one side is low.
7. State the choice in one line: model, effort, why. The user can override.
8. Before delegating, run `python3 ~/Projects/Multiagent-workflow/scripts/route.py --tier <n> --pick <claude|codex>`
   from the project folder (add `--critical` for critical tasks). It reads this project's
   `.workflow/log.csv`; the card's `Log:` line names the file it used. When usage.py's Claude readings
   are stale, pass current Claude figures with `--claude-5h-left` and `--claude-weekly-left` (see
   `logging.md` for where to read them in the Claude desktop app). On `AUTO:` go ahead and quote the
   line. On a `DECISION CARD`, show it to the user and wait for their choice.

## Effort (per task)
| Tier | When | Sol | Claude |
|---|---|---|---|
| 0 | Mechanical: rename, formatting, boilerplate | low | Haiku |
| 1 | Normal scoped change (default) | medium | Sonnet medium |
| 2 | 3+ interacting files, concurrency, algorithms, vague spec, or an earlier failure | high (xhigh if causes interact) | Sonnet high |
| 3 | Design-level or security-critical reasoning | Astra | Opus medium |

- Critical tasks are at least tier 2. Give the reason for a tier above 1 in the one-line choice.
- Raise effort before switching model on the OpenAI side; on the Claude side go to Opus medium instead
  of pushing Sonnet to xhigh or max.
- Always pass the model and effort when handing off (how: `calling-agents.md`).

| Hard, non-critical task | Pick |
|---|---|
| Clear spec and tests, mostly writing the change | Sol high |
| Must first trace how existing code or a pipeline fits together | Sonnet high |
| Many command-line steps (run, read errors, fix, rerun) | Sonnet high if Claude has room |
| Claude limit is tight, or a toss-up | Sol high |

If a task looks too large for one context window, see `context-window.md`.

## Research (researcher role)
Call the researcher (`agent-run.py --role researcher`, see `calling-agents.md`) for a new dependency,
an API the project has not used, or a builder's `needs lookup` in its Task Report's Blockers line.
- Search is cached by default. With the spec's `Web: off`, the researcher uses only installed source
  and local docs, then asks the user.
- Live search (`--live`) only after the user approves it in chat. Ask in one line: what it will look
  up and why. Claude has no cached search, so a Claude researcher always needs this approval.
- Read the note in `docs/research/` before you use it. A `Suspicious content:` line that is not
  `none` goes to the user first.
- A task built on live research counts as uncertain: it gets the independent review.
- A new dependency is a critical task: the pre-commit hook blocks a dependency file change otherwise.

## Handing off
Give each builder the output of `python3 ~/Projects/Multiagent-workflow/scripts/plan.py --brief <task-id>`:
spec, acceptance criteria, claimed and relevant files, dependencies with their branch and commit, the
test command and the retry rule. Fix any line that says `missing` before you hand off. Run every
delegated build through `agent-run.py` (see `calling-agents.md`).

## Verification (every task, including your own)
1. Tests: run the full test command yourself and keep the output. Do not rely on the builder's report.
   If tests fail, return the task to the builder. Log the result in `tests` (`pass 23`, `fail 2 of 23`).
2. Real result: passing tests alone is not done. Run the spec's real-result check (run the CLI on
   sample input, call the API, run the pipeline on fixture data and check the output, or drive the UI
   and look at a screenshot) and keep its actual output for your report. If the spec names none, check
   the changed behavior end to end yourself. Scale it to the spec's maturity: prototype, one smoke run;
   standard, the main path and one error case; production, the main path, error cases and edge cases.
   For a bug fix, the reproduction must fail before the fix and pass after. "Inconclusive" is not a pass.
3. Claims: run `sh .githooks/pre-commit --check-range <feature branch>` in the task worktree. On a
   failure, stop and report it. If a builder lists a file under "Outside claim", add it to the claim
   only if no other open task claims it and it is outside the critical zones; otherwise treat it as a
   blocker.
4. Report to the user what you verified, with the output, and any step skipped and why.

## Independent review (when the task needs it)
Run one review by the other provider than the builder when any of these holds: the task is critical,
the spec's maturity is production, the tests are weak (few or none cover the change, or you doubt they
would catch a mistake), the task is uncertain (vague spec, unfamiliar area, or you are unsure of the
result), or it is a retry or rescue. Otherwise log the verdict as `none`.
- Same provider: a task at tier 2 or above whose builder is the same provider as you gets a reviewer
  from the other provider and a verifier run (`agent-run.py --role verifier`, see `review.md`).
- If Claude must review and is unavailable, ask the user: a Codex review (fresh session, model named
  in the report) or waiting for Claude's reset.
- Reviewers never edit. Act on a finding only after you confirm it at the file and line, or with a
  failing test.
- How to run a review and the guard around it: `review.md`. Log its verdict in `verdict`.

## Probe pass (once per feature)
When every task of a feature is merged into the feature branch and the integration check passes, run
the `probe` skill on it, unless the spec's maturity is prototype. Use the other provider than the one
that built most of the feature. Run it as a task of its own: task row, a claim on test files only, a
worktree from the feature branch, `agent-run.py --role builder` with a prompt that asks for the `probe`
skill. Each failing test is a finding: confirm it, then fix it through the normal task flow.

## Logging (every task, including ones you did yourself)
Add one row to `.workflow/log.csv` and one row per agent run to `.workflow/runs.csv`. Write
`unavailable` for any number you cannot read; never estimate it. Columns and commands: `logging.md`.

## Finishing
After a task is merged into the feature branch and the integration check passes, run
`python3 ~/Projects/Multiagent-workflow/scripts/plan.py --archive <task-id>` (add `--no-branch` for your own task without a `feat/`
branch) and commit. It moves the row to `project-log/tasks.md` and releases the claim; it refuses a
task whose branch is not merged. Archive one task at a time.
Append the old `.workflow/HANDOFF.md` to `project-log/handoffs.md`, then overwrite `HANDOFF.md`.

After two failures or about 2x the estimate, follow `rescue.md`: one rescue by the other provider.
