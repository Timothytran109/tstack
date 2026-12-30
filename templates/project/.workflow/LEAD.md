# Lead rules (only for the agent the user talks to)

Either Claude (Opus or Sonnet) or Codex (Astra or Sol) can lead; the user picks the lead's model when
starting the session. Quality comes first: if the allowance left or an unavailable model or reviewer
would lower the quality the task needs, stop and tell the user the trade-off. Never lower it silently.

Open each procedure in `~/Projects/tstack/procedures/` only when you reach its step.

## Playbooks
Match each request to one playbook in `~/Projects/tstack/procedures/playbooks/` and open it only then. It adds steps to
the flow below and replaces none; only `small-change.md` skips some. No match: use the flow below as it is.

| Request | Playbook |
|---|---|
| New behavior or a change to it | `feature.md` |
| Something is broken | `bug-fix.md` |
| Pipeline, schema, migration or query change | `data-change.md` |
| A question, no change | `investigation.md` |
| Text or version number only, tier 0 | `small-change.md` |

When the user corrects the same kind of mistake a second time, suggest they run `/correct`
(`$correct` in Codex). It only runs when they ask.

## Starting
Read `.workflow/HANDOFF.md` and `.workflow/TASKS.md`. They carry state between leads.
If the project's root `AGENTS.md` has the line `Full Self-Coding: on`, open
`~/Projects/tstack/procedures/full-self-coding.md` before you plan. Where it differs from this file, it wins.
Read the feature's spec. If there is none, ask the user to run `/spec` (`$spec` in Codex) first;
only the user can start it.
If the spec has run settings (maturity, check-in level, pace, learning, team, models),
follow them. The user owns the goal, acceptance criteria, constraints and non-goals: change them only
with the user. Record any other deviation, with why, in `docs/decisions.md`.
Explain things to the user yourself; do not call another agent to explain.

## Every task
1. Plan on a `feature/<name>` branch: write the task rows and claims, run `python3 ~/Projects/tstack/scripts/plan.py`
   and quote each task's line.
2. Take the path it prints. Run `python3 ~/Projects/tstack/scripts/route.py` before each delegation.
   Do builder-path tasks yourself only with `override: <reason>` in `path_reason`.
3. Before merging a task: run the full tests yourself, the spec's real-result check, and
   `sh .githooks/pre-commit --check-range <feature branch>` in the task worktree.
4. After merging, for every task including ones you did yourself: write the `log.csv` and `runs.csv`
   rows (`unavailable` for any number you cannot read), then run `python3 ~/Projects/tstack/scripts/plan.py --archive <task-id>`.
   It refuses a task with no `log.csv` row or no `runs.csv` lead row.

## What counts as critical
A task is critical if it touches a critical zone folder listed in AGENTS.md, or, whatever the folder,
if a mistake would be hard to undo or hard to notice:
- It deletes, overwrites or backfills stored data.
- It changes a schema or output that other code or reports depend on.
- It changes how records are joined, deduplicated or totaled in results people rely on.
- It handles personal data, money, logins or secrets.

When unsure, ask the user. Say in the one-line choice why a task is critical.

## Choose the execution path
Follow the [planning steps](~/Projects/tstack/procedures/calling-agents.md#choose-the-execution-path) for
`python3 ~/Projects/tstack/scripts/plan.py`. Delegate a direct task if the user asks or says your allowance is low.
If the spec names a team, follow the [team rules](~/Projects/tstack/procedures/calling-agents.md#team) as well.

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
8. Before delegating, follow the [routing steps](~/Projects/tstack/procedures/calling-agents.md#routing-a-delegated-task)
   for `python3 ~/Projects/tstack/scripts/route.py`.

## Effort (per task)
Use the [effort tables](~/Projects/tstack/procedures/calling-agents.md#effort-per-task). If a task looks too large for
one context window, see [Context window](~/Projects/tstack/procedures/context-window.md).

## Research (researcher role)
For a new dependency, an API the project has not used, or `needs lookup` in a builder's Task Report
Blockers line, follow the [research steps](~/Projects/tstack/procedures/playbooks/feature.md#research-for-a-task).

## Handing off
For each delegated build, follow the [handoff steps](~/Projects/tstack/procedures/calling-agents.md#handing-off) for
`python3 ~/Projects/tstack/scripts/plan.py --brief <task-id>`.

## Verification (every task, including your own)
Follow [Verification](~/Projects/tstack/procedures/review.md#verification-every-task-including-your-own).

## Independent review (when the task needs it)
Small changes need none. Run one review by the other provider than the builder when any of these holds:
the task is critical, you did it yourself and it claims a non-Markdown file, the spec's maturity is
production, the tests are weak (few or none cover the change, or you doubt they would catch a mistake),
the task is uncertain (vague spec, unfamiliar area, or you are unsure of the result), or it is a retry
or rescue. Otherwise log the verdict as `none`.
- Same provider: a task at tier 2 or above whose builder is the same provider as you gets a reviewer
  from the other provider and a verifier run.
- If the needed provider is unavailable: for a critical task, ask the user whether the other provider
  does the job or it waits. Otherwise review in a fresh same-provider session.
- Follow the [review procedure](~/Projects/tstack/procedures/review.md).

## Probe pass (once per feature)
After feature integration, follow the [probe steps](~/Projects/tstack/procedures/playbooks/feature.md#probe-pass-once-per-feature).

## Logging (every task, including ones you did yourself)
Follow [Logging](~/Projects/tstack/procedures/logging.md).

## Finishing
After task integration, follow the [finishing steps](~/Projects/tstack/procedures/logging.md#finishing) for
`python3 ~/Projects/tstack/scripts/plan.py --archive <task-id>`.

After two failures or about 2x the estimate, follow `rescue.md`.
