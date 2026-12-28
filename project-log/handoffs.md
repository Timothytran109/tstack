# Handoff history (append the old HANDOFF.md here before you overwrite it; newest last)

## Previous handoff: T-10

Task: T-10 check copilot-estimate.sh against Copilot CLI 1.0.123 (docs/specs/copilot-estimate-check.md)
State: done. All flags exist in CLI 1.0.123; the script now fails early on a missing spec or missing copilot. One end-to-end run: estimate returned, no files changed, 0.37 AI credits. Claude reviewer PASS-WITH-NOTES. Merged into feature/copilot-estimate-check.
Branch / last commit: feature/copilot-estimate-check (stacked on feature/dry-run-once).
Next step: user merges PRs 16 to 19 in order. Log more tasks: route.py needs 3 per tier and provider.
Gotchas: the end-to-end run covered one spec only. Claude figures from the desktop app usage tool.

## Previous handoff: T-13

Task: T-13, adopt the PR #24 workflow changes in this repository.
State: Rollout applied. The task table accepts dependency, tier, and critical-zone fields. The installed hook and spec template match their sources. The lead instructions include planning, verification, and logging. All six test suites passed, and the planner accepts the live task table.
Branch / base commit: `feature/pr-24-rollout` based on `69cec11` (PR #24).
Next step: Review the rollout pull request before merge. After adoption, collect paired Copilot estimates and task outcomes for Phase 4 calibration.
Gotchas: The installer keeps `TASKS.md` for existing projects. Update its columns by hand before running the planner. The previous handoff is in `project-log/handoffs.md`.

## Previous handoff: T-14

Task: T-14, fix the four post-merge reliability audit findings.
State: The planner schedules overlapping claims without introducing cycles and recognizes completed dependencies in `project-log/tasks.md`. Fresh installs start with an empty task table. The upgrade guide explains how to migrate a legacy table. All six test suites passed.
Branch / base commit: `feature/post-merge-reliability-fixes` based on `4d956a0` (PR #25).
Next step: Review the audit fixes before merge. After adoption, collect paired Copilot estimates and task outcomes for Phase 4 calibration.
Gotchas: Record a finished task in the archive after it merges into its feature branch. Existing project task tables still require a manual migration if they lack the planner columns.

## Previous handoff: Phase 4 start


## Current state

`main` includes [PR #26](https://github.com/Timothytran109/Multiagent-workflow/pull/26) at `b17f7cd`.
The active task table is empty. This handoff is local on `feature/phase-4-handoff`, based on that merge.

- [PR #24](https://github.com/Timothytran109/Multiagent-workflow/pull/24) added committed-claim enforcement, safe project updates, project-local routing costs, and a deterministic planner for direct, single-builder, parallel, and dependency-ordered work. It also added builder briefs, separate test and review records, and run and handoff logs.
- [PR #25](https://github.com/Timothytran109/Multiagent-workflow/pull/25) installed those changes in this repository. The post-merge audit used disposable fresh and upgrade fixtures.
- PR #26 fixed all four audit findings. The planner keeps valid dependency plans acyclic when claims overlap. Completed tasks in `project-log/tasks.md` satisfy dependencies after they leave the active table. Fresh installs start with an empty task table. The [upgrade guide](../SETUP.md#updating) explains the manual migration for older tables and a regression test verifies that existing rows are preserved.

## Verification

All 91 checks across the six suites in [AGENTS.md](../AGENTS.md) passed on `66b765b`. The merged
tree at `b17f7cd` is identical to that tested commit. A disposable fresh install produced an empty
plan without edits. `python3 scripts/plan.py --json` also returned an empty plan on the merged checkout.

## Next task

Start Phase 4 by proposing a small calibration trial for the [read-only Copilot estimator](../scripts/copilot-estimate.sh).
Pair each estimate, recorded before work starts, with the outcome for the same task. Capture the task
ID, estimated size, difficulty and relative cost, then record elapsed time, retries, test and review
results, and measured usage where available. Decide how to store and compare the pairs before changing
routing rules. The single end-to-end run in T-10 verified the wrapper. Calibration still needs paired observations.

Routing is a separate measurement. The [router](../scripts/route.py) needs three numeric cost samples in the
current project's [task log](log.csv) per provider, tier, and usage window. This repo has enough samples
for Codex tiers 1 and 2 in both windows. Claude tier 1 has enough weekly samples and needs one more
5-hour sample. Keep provider and review policy tuning deferred while collecting data.

## Context for the next lead

- Read [AGENTS.md](../AGENTS.md) and [LEAD.md](LEAD.md) before acting. New work belongs on a feature branch. Record unavailable measurements as `unavailable`, and get user approval before merging to `main`.
- Record a finished task in the [task archive](../project-log/tasks.md) after it merges into its feature branch. Existing installed projects keep their own task tables during upgrades.
- The [TinyDB](../docs/phase3-results.md) and [Marshmallow](../docs/phase3-results-marshmallow.md) benchmarks found equal scores and higher time and Claude usage for the workflow. Tier 2 review caught one substantive defect in each benchmark. Changes to both the library and the lead model prevent a clean comparison of Opus and Sonnet.
- Read [project context](../docs/project-context.md) for the earlier decisions and [handoff history](../project-log/handoffs.md) for completed milestones. Windows, desktop setup, and rescue escalation remain unverified in the project records.

## Handoff replaced on 2026-12-10 (end of Phase 4)

# Multi-agent workflow handoff

## Current state

Phase 4 calibration trial is complete on `claude/project-thread-oxs1nr` (draft PR 27, not merged).
Results: [docs/phase4-results.md](../docs/phase4-results.md). 12 paired records in
`project-log/copilot-calibration.csv` and `project-log/copilot-calibration-outcomes.csv`.
The expansion criteria were not met: Copilot size tracked elapsed time about as well as human size
(0.67 vs 0.66) but added nothing beyond it, and builder tokens were unavailable for all tasks.

Task folders, datasets, and scripts live outside the repo in `~/Projects/phase4-bench` (see its README.md and RESUME.md).

## Next task

Tim decides whether to stop, or to fix measurement first (record builder tokens per run) and then
run real tasks from his own projects. Workflow issues found: the `codex:codex-rescue` forwarder runs
Codex from the session folder (task worktrees become read-only); `usage.py` Codex `resets_at` jitters
by 1 second; `install.sh project` copies `.DS_Store` files.

## Context for the next lead

- Read AGENTS.md and LEAD.md before acting. Get Tim's approval before merging to `main`.
- The duplicate remote branch `feature/phase-4-calibration` is still there; delete only if Tim says so.


---

# Multi-agent workflow handoff

## Current state

Phase 5 (operational reliability and observability) is merged to `main` (PR 28).
Spec: [docs/specs/phase5-reliability.md](../docs/specs/phase5-reliability.md).
Phase 4 (PR 27) is merged; its results are in [docs/phase4-results.md](../docs/phase4-results.md).
Phase 7 (controlled efficiency benchmark, PR 29) is merged; results in [docs/phase7-results.md](../docs/phase7-results.md).
In short: Sonnet alone was fastest and solved 4 of 6 workloads; Opus-led builder setups solved 6 of 6 at
2 to 13 times the time. Prefer the direct path for small, well-specified tasks.

What changed:
- Codex builds and reviews go through `scripts/agent-run.py`. It refuses the lead's checkout and the
  main worktree, sets the working folder and sandbox, and logs one `runs.csv` row with tokens.
  `/codex:rescue` is no longer used for builds (its forwarder ran Codex in the session folder).
- The Claude `reviewer` agent has only Read, Grep and Glob. `scripts/review-guard.py` checks the
  worktree before and after every review.
- `runs.csv` and `log.csv` have new columns for times and per-provider tokens. `install.sh update`
  migrates them in installed projects.
- `usage.py --compare` accepts reset times up to 60 seconds apart (Codex reports them 1 to 2 seconds
  apart within one window).
- `plan.py --archive` moves merged tasks to `project-log/tasks.md` and releases claims.
- The installer skips `.DS_Store` and other OS metadata.
- The Phase 4 analysis runs from a fresh checkout.

## Next task: PR (c), planning, agents and skills

PR (b) (rules) is merged: see `docs/project-context.md` (Current state) and `docs/decisions.md`.
Run (c) through the workflow in a fresh local lead session, following the new `LEAD.md`: spec template
(maturity, run settings, assumptions, open questions, real-result check, section owners), agents cut
from 8 to 4, a `skills/` folder (`/plan`, probe, data engineering), and `install.sh` installing the
skills into Claude Code and Codex (a critical zone: the lead writes the spec, Sol builds, Claude
reviews). Tim installs Matt Pocock's plugin in Codex. Then Phase 6, real-project evaluation:
1. Run `install.sh update <project>` on each real project, commit the
   migrated `log.csv` and `runs.csv`, merge `LEAD.md.new` by hand, and copy the new `AGENTS.md`
   sections from the template.
2. Run `install.sh global` so installed agents and skills match `main`.
3. Decide with Tim how many tasks and which projects. Do not expand the Phase 4 calibration set.

## Known limitations (verified 2026-12-10)

- Claude Agent-tool subagents report only one token total; categories stay `unavailable`.
- A Claude builder started with the Agent tool and `isolation: worktree` gets a temporary worktree from
  the default branch, not the feature branch. Not changed in Phase 5.
- The review guard detects changes; it does not prevent them. It ignores git-ignored files. Refs and
  stash are repository-wide, so a commit elsewhere in the repository during a review reads as a change.
- The Claude reviewer smoke test showed the tool limit (only Read, Grep, Glob, even under
  `acceptEdits`), but the model never attempted a write, so a blocked write was not observed directly.
  The Codex read-only sandbox did block writes in the smoke test.
- Codex session logs are not a documented format. `telemetry.py` falls back to `unavailable`.
- `plan.py --archive` is not safe to run twice at once on one project.
- The Codex macOS sandbox cannot run `rm` in shell traps or use the system temp folder; builders work
  around it inside `.agent-tmp/`. Empty `.agent-tmp/.tmp*` folders can remain (git ignores them).
- Claude usage readings from `usage.py` are stale outside a terminal Claude Code session; ask Tim.

## Context for the next lead

- Read AGENTS.md and LEAD.md before acting. Get Tim's approval before merging to `main`.
- Disposable smoke-test repos are in `~/Projects/phase5-smoke` on the Mac; task worktrees
  `../Multiagent-workflow-T-16` to `-T-24` can be removed after the PR merges.

## Handoff replaced 2026-12-17 (roles, researcher, guards)

# Multi-agent workflow handoff

## Current state

PR (c), planning, agents and skills, is built on `feature/planning-agents-skills` and open as a PR to
`main` (not merged; Tim approves the merge). Spec: [docs/specs/planning-agents-skills.md](../docs/specs/planning-agents-skills.md).
Phases 4, 5 and 7 and PRs (a) and (b) are merged; see `docs/project-context.md`.

What PR (c) changes:
- Spec template: user's sections (goal, acceptance criteria, real-result check, out of scope,
  constraints, maturity, run settings, assumptions, open questions) and lead's sections, marked by owner.
- Agents 8 to 4: `builder` (was `software-engineer`; the Claude one has `Skill` in its tools) and
  `reviewer` per provider. The data-engineer agents became the `data-engineering` skill; the rescuer
  agents became the `## Rescuer instructions` section of `procedures/rescue.md`, which
  `agent-run.py --role rescuer` sends with the builder. The Copilot estimator is in `agents/retired/`.
- `skills/`: `spec` (planning; not `plan`, which collides in both tools), `probe`, `data-engineering`.
  `install.sh global` links them into `~/.claude/skills` and `~/.agents/skills` (copies on Windows),
  and backs up retired installed agents to `.bak.<timestamp>`.
- `LEAD.md`: run `spec` when a feature has no spec; a probe pass once per feature.

## Next steps
1. Tim reviews and merges the PR.
2. Tim installs Matt Pocock's skills plugin in Codex (`$spec` stops with "install Matt Pocock's skills
   plugin" until then), then runs `install.sh global` from `main`.
3. Phase 6, real-project evaluation:
   - Run `install.sh update <project>` on each real project, commit the migrated `log.csv` and
     `runs.csv`, merge `LEAD.md.new` and the spec template by hand where edited, and copy the new
     `AGENTS.md` sections from the template.
   - Decide with Tim how many tasks and which projects. Do not expand the Phase 4 calibration set.

## Known limitations (verified 2026-12-14 unless dated)
- `claude -p` builders and rescuers run through `agent-run.py` may run only the test command from
  `AGENTS.md` (fixed 2026-12-14, untested with a real run); the lead commits their work.
- `codex exec` waits on stdin when started from a background shell; pass `</dev/null`.
- Skills loading in headless runs was checked with project-level skills only; user-level folders are
  assumed to behave the same (`/spec` was checked in both CLIs at project level).
- `scripts/copilot-estimate.sh` needs the retired estimator agent.
- Task ID T-25 was used twice (2026-12-10 and 2026-12-14); rows are told apart by date. `plan.py` now
  refuses a task ID that is already in `project-log/tasks.md`.
- From 2026-12-10: Claude Agent-tool subagents report one token total; a Claude builder started with
  the Agent tool and `isolation: worktree` gets a worktree from the default branch; the review guard
  detects changes but does not prevent them; Codex session logs are not a documented format;
  `plan.py --archive` is not safe to run twice at once; Claude readings from `usage.py` go stale
  outside a terminal Claude Code session.

## Context for the next lead
- Read AGENTS.md and LEAD.md before acting. Get Tim's approval before merging to `main`.
- Task worktrees `../Multiagent-workflow-T-25` to `-T-27` (and older `-T-16` to `-T-24`) can be
  removed after the PR merges.
# tstack handoff

## Current state

`main` has the roles, researcher, guards and hooks feature (PR #37, merged 2026-12-18). Spec:
[docs/specs/roles-research-guards.md](../docs/specs/roles-research-guards.md). Results with command
output: [docs/roles-research-results.md](../docs/roles-research-results.md). Follow-up on
`feature/plan-trace-and-tweaks`: criteria coverage in `plan.py`, the optional spec `Bug` section,
researcher effort low, and `scripts/check-upstream.py`.

## Next steps
1. Repo renamed to `tstack` (2026-12-18): on each machine, follow "Moving from the old name" in
   `SETUP.md` (move the folder, remote URL, `install.sh global`, status line, `install.sh update`).
2. Run the full test command once on the Windows PC (Git Bash); not run there yet.
3. Try one Claude researcher run with `--live` (needs Tim's approval each time).
4. `LEAD.md` trim as its own spec: vendor pstack `no-prose`, move enforceable rules into checks, add a
   rule table, and compare behavior before and after on a smoke task.
5. Phase 6, real-project evaluation.
6. `check-upstream.py` reports `@playwright/cli` 0.1.27 (pinned 0.1.26): update through a PR if wanted.

## Known limitations (verified 2026-12-17 unless dated)
- `claude -p` permission rules: `Write(<path>)` rules never match; use `Edit(<path>)`, which covers
  Write. `acceptEdits` alone denies writes in print mode.
- A Codex shell resets `TMPDIR` to a folder the sandbox cannot write; tell builders to run tests with
  `TMPDIR="$PWD/.agent-tmp"`.
- The review guard also flags commits on other branches of the same repository: make no commits
  (in any worktree of that repo) while a reviewer, verifier or researcher runs.
- A forged merge commit (`git merge --no-commit` plus a staged dependency file) passes the
  dependency rule; the lead's merge review is the control.
- Ignored files are outside the guard, so a researcher could change one and pass (accepted 2026-12-18).
- Earlier limitations: see `project-log/handoffs.md`.

## Context for the next lead
- Smoke project: `~/Projects/smoke-roles` (branch `feature/smoke`, worktrees `../smoke-roles-T-1` to
  `-T-4`); disposable.
- Task worktrees `../Multiagent-workflow-T-28` to `-T-31` can be removed after the PR merges.

# tstack handoff

## Current state

`feature/lead-trim` (draft PR 41): `LEAD.md` trimmed from 1,888 to 907 words, with a rule table in
`docs/lead-rules.md`. New refusals: `plan.py` on a `feat/` branch, `agent-run.py` for a misplaced
worktree or an incomplete builder brief (`plan.py --brief --check`). pstack `no-prose` copied. Results
with the comparison scorecards: [docs/lead-trim-results.md](../docs/lead-trim-results.md). Not merged:
Tim merges.

## Next steps
1. Repo renamed to `tstack` (2026-12-18): on each machine, follow "Moving from the old name" in
   `SETUP.md` (move the folder, remote URL, `install.sh global`, status line, `install.sh update`).
2. Run the full test command once on the Windows PC (Git Bash); not run there yet.
3. Try one Claude researcher run with `--live` (needs Tim's approval each time).
4. Merge PR 41 after Tim's review. Low follow-up: `agent-run.py` should show `plan.py`'s stderr when
   `--check` exits 1 with no output (an uncaught exception).
5. Phase 6, real-project evaluation.
6. `check-upstream.py` reports `@playwright/cli` 0.1.27 (pinned 0.1.26): update through a PR if wanted.

## Known limitations (verified 2026-12-17 unless dated)
- `claude -p` permission rules: `Write(<path>)` rules never match; use `Edit(<path>)`, which covers
  Write. `acceptEdits` alone denies writes in print mode.
- A Codex shell resets `TMPDIR` to a folder the sandbox cannot write; tell builders to run tests with
  `TMPDIR="$PWD/.agent-tmp"`.
- The review guard also flags commits on other branches of the same repository: make no commits
  (in any worktree of that repo) while a reviewer, verifier or researcher runs.
- A forged merge commit (`git merge --no-commit` plus a staged dependency file) passes the
  dependency rule; the lead's merge review is the control.
- Ignored files are outside the guard, so a researcher could change one and pass (accepted 2026-12-18).
- Earlier limitations: see `project-log/handoffs.md`.

## Context for the next lead
- Smoke project: `~/Projects/smoke-roles` (branch `feature/smoke`, worktrees `../smoke-roles-T-1` to
  `-T-4`); disposable.
- Task worktrees `../tstack-T-36` to `-T-42` and smoke projects `~/Projects/smoke-lead-trim`,
  `~/Projects/smoke-cmp-*` are disposable after PR 41 merges.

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

# tstack handoff

## Current state

`feature/path-override` implements [visible path override](../docs/specs/path-override.md).
T-49 checks builder paths at archive time. T-50 documents the override and handoff rules.
T-51 records the [smoke results](../docs/path-override-results.md). The full test command
passed with 200 Python tests and zero failures in both shell suites.

The T-52 Claude Sonnet probe found no defect within scope. A lead-only archive requires a
valid task row and claim to determine the path. Missing claims or invalid Tier or Critical
values stop the archive without changes. The check accepts a literal `override:` prefix.
The user evaluates the reason.

## Next steps

- Open a PR for `feature/path-override`. This session was authorized to push the branch only.
- Codex lead work has its own spec. The workspace sandbox restricts writes to Git metadata.
- Earlier follow-ups remain in [handoff history](../project-log/handoffs.md), including
  Windows tests, a live Claude researcher trial with approval, and Phase 6.

# tstack handoff

## Permission parity

Local branch `feature/permission-parity`. See the [spec](../docs/specs/permission-parity.md),
[results](../docs/permission-parity-results.md) and [role permissions](../docs/permissions.md).
T-53 measured Git access. T-54 and T-55 added builder checkpoints, post-run claims checks,
global rules and the opt-in Codex lead profile. T-56 and T-57 recorded evidence and limits.

Both Sol high builds received Claude Sonnet high reviews with notes. The installer verifier
confirmed its own task but could not verify the runner on a separate branch. The runner
verifier passed. The integrated command passed 214 Python tests and both shell suites.
The Sonnet probe (T-58) reported 19 temporary checks and kept no failing tests.

## Remaining work

- Tim runs a small feature in a desktop lead session with **Approve for me**. Append what
  it approved, blocked and asked about to the results, including the active profile.
- Global installation was tested in temporary homes only. Follow [SETUP.md](../SETUP.md)
  to activate the rules. Reconcile any existing conflicting policy files first.
- The final range check cannot detect a temporary branch switch or every change to shared
  Git metadata. The pre-existing hook filter omits type-only changes. Consider separate
  hook hardening. Windows and earlier follow-ups remain in the handoff history.

# tstack handoff

## Playwright CLI 0.1.27

The [Playwright CLI 0.1.27 PR #49](https://github.com/Timothytran109/tstack/pull/49)
is open for review. T-59 updated the setup and upstream pins. The generated skill and
ten references matched the repository. The license matched after LF normalization.
The live checker reported all copied skills current. T-60 recorded the
[desktop approval observation](../docs/permission-parity-results.md#desktop-lead-observation).
T-61 found no stale active pin. The full command passed 214 Python tests and both shell suites.

## Next steps

See [project next steps](../docs/project-context.md#next-steps). The verification used a
temporary installation. Existing machine-wide installations remain unchanged.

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

# tstack handoff

## Review of lead code, small changes, defect counts

[PR #53](https://github.com/Timothytran109/tstack/pull/53) from `feature/review-small-build` is open for review.
See the [spec](../docs/specs/review-small-defects.md) and [results](../docs/review-small-defects-results.md).

All tasks are archived: T-62 (checks), T-64 (probe), T-63 (rule text) and T-65 (refuse a `small:` mark on an empty
or folder claim). All four real-result checks passed. The full command passed 221 Python tests and both shell suites.

## Remaining work

- `skills/probe/SKILL.md` still says that the provider that built the feature may not run the probe. The new rules allow
  it when the other provider is unavailable. The feature playbook works around this in the prompt.
- After the merge, projects that already use tstack need `install.sh update` and a hand merge of `AGENTS.md`.
- No separate lead agent has tried the small-change playbook from its text alone.

Earlier follow-ups: [project next steps](../docs/project-context.md#next-steps).

# tstack handoff

## Full Self-Coding

[PR #58](https://github.com/Timothytran109/tstack/pull/58) from `feature/full-self-coding` is open for review.
See the [spec](../docs/specs/full-self-coding.md), [procedure](../procedures/full-self-coding.md) and
[trial results](../docs/full-self-coding-results.md).

All tasks are archived: T-67 to T-71, T-73 (security skill wording), T-74 (probe) and T-75 (probe fixes). The probe found
three defects, all in how T-67 read the on/off line. The full command passed 252 Python tests and both shell suites on macOS.

## Remaining work

- After the merge, run `install.sh global` again for the security skill wording, and `install.sh update` in projects that
  should get the mode. The mode is off until a project's root `AGENTS.md` says `Full Self-Coding: on`.
- Not tested: Windows, a large project, and a critical task built with the mode on.
- The trial's product questions were answered from the plan, not by a person.

Earlier follow-ups: [project next steps](../docs/project-context.md#next-steps).
