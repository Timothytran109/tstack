# Spec: reliability and adaptive execution

Status: plan for approval (2026-12-09). Nothing below is built yet.
Base: `main` at 472d11f. Branch: `claude/project-thread-jcxzml`.

## Goal
Make claim enforcement, template sync, project updates and cost-log selection reliable (phase 1).
Let the lead pick one of four execution paths with a deterministic script (phase 2).
Give builders a complete brief and record path, tests, review and per-agent runs separately (phase 3).

## Audit: what exists today
Evidence comes from reading the files and from runs in a scratch repo on 2026-12-09.
All 5 existing test suites pass (hooks 13 of 13, statusline 5, usage 7, route 15, install 4).

| Requirement | Status | Evidence |
|---|---|---|
| Block files outside the claim | Done | `hooks/pre-commit`, 13 hook tests |
| Block a task with no claim line | Done | test "task with no claim" |
| Block when the claims file is missing | **Broken** | Hook prints a warning and allows the commit (`exit 0`). Reproduced: commit allowed |
| Block edits to the claims file | **Broken** | Hook reads `claims.md` from the working tree. A builder who edits it (staged or not) grants itself any file. Reproduced: both allowed |
| Catch commits that skipped the hook (`--no-verify`) | Missing | No check of the whole branch before review or merge |
| Templates match the workflow's instructions | **Drift** | Template `LEAD.md` lacks the `route.py` step (step 6). It tells the lead to run `scripts/route.py`, which is not installed in projects |
| Safe update of an existing project | **Missing** | `install.sh project` keeps every existing template (so `LEAD.md` never updates) and overwrites `.githooks/*` with no backup |
| Project-specific cost log | **Broken** | `route.py` defaults to the workflow repo's own `.workflow/log.csv`, so a project run without `--log` mixes in this repo's T-1 to T-10 rows. The marshmallow run used wrong (tinydb) rows for 5 tasks |
| Usage readings (`usage.py`) | Done, account-wide by design | Plan limits are per account, not per project. No change |
| Direct path (lead does small tasks) | Done as prose | `LEAD.md` "Keep small tasks yourself" |
| Single builder | Done as prose | `LEAD.md` builder and effort rules, `route.py` |
| Parallel builders in worktrees | Partial | Worktree naming and claims exist. No rule or check that parallel tasks are independent |
| Dependency-aware order | Missing | `TASKS.md` has no dependency column; nothing orders tasks |
| Record the path and why | Missing | `log.csv` has no path column |
| Tests separate from AI review | Partial | Rule "lead runs tests before review" exists. Log mixes both into `verdict` |
| Builder gets files, deps, tests, criteria | Partial | Spec template has criteria and folders. No dependency, relevant-files or test fields; no fixed brief |
| Bounded retries and rescue | Done as prose | `LEAD.md` "Finishing", rescuer agents. Never run in a trial |
| Handoff history | Missing | `HANDOFF.md` is overwritten; earlier handoffs are lost |
| Per-agent metrics | Missing | One row per task only; reviewer and rescuer runs are not measured |

## Assumptions (say if any is wrong)
1. "Do not modify the active workflow" means: in this repo I do not change `.workflow/*`, `.githooks/*`,
   `AGENTS.md` or `CLAUDE.md`, and I do not edit `agents/*` (they are symlinked into `~/.claude` and
   `~/.copilot` on the Mac, so a branch checkout changes the live agents). Changes go to `hooks/`,
   `templates/`, `scripts/`, `install.sh`, `README.md`, `docs/`. After merge, you run
   `./install.sh update .` to bring this repo's own `.workflow/` and `.githooks/` up to date.
2. One branch and one draft PR, with one commit series per phase and a verification note per phase.
   I can split into stacked PRs if you allow more branches.
3. No model, effort or tier rule changes. `route.py` keeps picking models; the new script only picks the path.

## Phase 1: reliability

### 1a. Claim enforcement (`hooks/pre-commit`, critical zone)
- Read claims from the committed file (`git show HEAD:.workflow/claims.md`), never the working tree.
- On `feat/*`: block any staged change to `.workflow/claims.md` (only the lead edits claims, on `feature/*`).
- On `feat/*`: block when `HEAD` has no claims file (today: warning and allow).
- New mode `sh .githooks/pre-commit --check-range <base>`: checks every file changed in `<base>...HEAD`
  against the claims at `<base>`. The lead runs it before review and before asking to merge. It catches
  commits made with `--no-verify` and uncommitted Codex edits. Same matcher, one file, no new script.
- Unchanged: main/master block, `ALLOW_MAIN`, `SKIP_CLAIMS`, `ALWAYS` line, glob rules.

Acceptance (new cases in `scripts/test-hooks.sh`, all 13 old cases still pass):
1. Unstaged edit to `claims.md` that adds the file: commit blocked.
2. Staged edit to `claims.md` on `feat/*`: blocked, even if the edit lists `claims.md` itself.
3. No claims file in `HEAD` on `feat/*`: blocked.
4. Claims file deleted from the working tree but present in `HEAD`: still enforced.
5. `--check-range` on a branch with a `--no-verify` commit outside the claim: exit 1, names the file.
6. `--check-range` on a clean branch: exit 0.

### 1b. Template sync (`templates/project/`)
- Template `LEAD.md` gets the `route.py` step and calls workflow scripts by the workflow repo path
  (`~/Projects/Multiagent-workflow/scripts/...`, same as the existing `usage.py` line).
- Template `LEAD.md` holds no project values, so the update in 1c can replace it. The test-command
  example stays a placeholder the lead fills at call time, not by editing the file.

Acceptance:
1. New test: every `scripts/*` path named in template `LEAD.md` exists in this repo.
2. On a scratch clone of this repo, `./install.sh update .` updates `.githooks/*` to match `hooks/*`.
   This repo's own `.workflow/LEAD.md` was edited by hand (test commands filled in), so the update keeps it
   and writes `LEAD.md.new`; one manual merge brings it in step. (A test that `.githooks` equals `hooks`
   was dropped: it would need this PR to change the live hooks, which assumption 1 rules out.)

### 1c. Safe update (`install.sh`, critical zone)
New command `./install.sh update <dir> [--dry-run]`. Files fall in three classes:
- Workflow-owned (`.workflow/LEAD.md`, `docs/specs/SPEC-TEMPLATE.md`, `.githooks/*`): replaced if the
  copy matches the current or any earlier version of the template in this repo's git history.
  If it was edited locally, it is kept and the new version is written next to it as `<file>.new`,
  and the run lists it under "merge by hand" and exits 3.
- Project-owned (`AGENTS.md`, `CLAUDE.md`, `claims.md`, `TASKS.md`, `HANDOFF.md`, `decisions.md`): never written.
- `log.csv`: new columns (phase 3) are added to the end of the header; existing rows are padded with
  empty fields and otherwise kept byte for byte. A `.bak.<timestamp>` copy is made first.
- Refuses to run (exit 2) if a managed file has uncommitted changes.

Acceptance (new cases in `scripts/test-install.sh`, all 4 old cases still pass):
1. Project installed from the previous template commit: update replaces `LEAD.md` and both hooks;
   `AGENTS.md`, `claims.md`, `TASKS.md`, `HANDOFF.md` are byte-identical before and after.
2. Locally edited `LEAD.md`: kept unchanged, `LEAD.md.new` written, exit 3.
3. Edited hook: same as 2.
4. `--dry-run`: no file, config or git status change (same snapshot method as today).
5. Second run: every file reported "up to date", exit 0.
6. Old-format `log.csv` with 3 rows: header gains the new columns, the 3 rows keep their values.

### 1d. Cost log selection (`scripts/route.py`)
- Default log: `<git top level of the current folder>/.workflow/log.csv`. Never this repo's own log
  unless you run it from this repo. Outside a git repo, or with no log: costs "unavailable (no project log at <path>)".
- The card (`Log:` line) and JSON (`log` field) name the log path and how many rows matched. The AUTO
  line keeps its current one-line format.
- `--log` still wins.

Acceptance (new cases in `scripts/test-route.py`, all 15 old cases still pass):
1. Run from a fixture project folder: uses the fixture's log, not the workflow repo's.
2. Run outside a git repo: cost unavailable with that reason.
3. `--log` overrides the default.
4. Card and JSON name the log path.

## Phase 2: adaptive execution

New stdlib script `scripts/plan.py`. It reads `.workflow/TASKS.md` and `.workflow/claims.md` and prints,
per task, the path and a one-line reason, then the order of waves. No model calls.
`TASKS.md` template gains columns `Depends` (task IDs), `Tier` (0 to 3) and `Critical` (yes or no).

Rules, first match wins:
1. **Direct**: not critical, tier 0 or 1, claim lists at most 2 files and no wildcard. Same rule as
   today's "Keep small tasks yourself". The lead may still delegate if you ask or its allowance is low.
2. **Single builder**: the only delegated task in the batch.
3. **Parallel builders**: two or more delegated tasks, no dependencies, and no overlapping claims.
   One wave, one worktree each.
4. **Dependency-aware**: otherwise. Tasks are grouped into waves by dependency level. Two tasks whose
   claims overlap are put in different waves (lower ID first), even without a stated dependency.
   Each wave starts from the feature branch after the previous wave is merged into it.
- Overlap check is conservative: two globs overlap if the fixed part of one (before any `*`) is a
  prefix of the other. It can serialize tasks that were safe in parallel; it never runs overlapping tasks together.
- Verification line per task: "tests: lead runs the full command" always; "review: required" for
  critical or tier 2 and 3; tier 0 and 1 follow today's `LEAD.md` rule.
- Unknown dependency or a cycle: exit 2 with the task IDs. `--json` for structured output.
- Template `LEAD.md`: "Keep small tasks yourself" becomes "Choose the execution path": run `plan.py`,
  quote each line, record it in the log. Builder and effort choice (`route.py`) is unchanged.

Acceptance (new `scripts/test-plan.py`, fixtures only):
1. Each of the four paths is chosen on its own fixture, with the expected reason.
2. A small critical task is never Direct.
3. Overlapping claims without a dependency go to different waves.
4. A chain A to B to C plus independent D gives waves {A, D}, {B}, {C}.
5. A cycle and an unknown dependency each exit 2 and name the tasks.
6. Same input gives byte-identical output twice.

## Phase 3: verification and context

- **Tests apart from review**: `log.csv` gains `tests` (lead's own run: `pass`, `fail` or
  `unavailable`, plus the count) next to `verdict`, which now means the AI review only (`none` if skipped).
- **Path record**: `log.csv` gains `path` and `path_reason`, copied from `plan.py`. Columns are added at
  the end, so `route.py` and old rows keep working.
- **Builder brief**: `plan.py --brief <task-id>` prints a fixed block: spec path and its acceptance
  criteria section, claimed files, the spec's "Relevant files", dependencies with their branch and last
  commit, the test command from `AGENTS.md`, and the retry rule ("same failure twice or about 2x the
  estimate: stop and report"). The lead pastes it into the handoff. Spec template gains "Relevant files",
  "Depends on" and "Tests" sections.
- **Retries and rescue**: rules unchanged. A test checks that template `LEAD.md` still states the
  two-failure limit, the one rescue, and the ESCALATE approval step.
- **Handoff history**: before overwriting `HANDOFF.md`, the lead appends it to `project-log/handoffs.md`
  (already inside the `ALWAYS` claim).
- **Per-agent runs**: new `.workflow/runs.csv`, one row per agent run: date, task, role (lead, builder,
  reviewer, rescuer), provider model effort, attempt, minutes, tokens, result. Any number the tool does not
  report is `unavailable`, never estimated. Kept apart from `log.csv` so `route.py` cost rows stay one per task.

Acceptance:
1. `plan.py --brief` on a fixture prints all six fields; a missing spec section prints "missing", not a guess.
2. `route.py` gives the same result on a log with the new columns as on the old format (test).
3. Template `LEAD.md` names `plan.py`, `runs.csv`, `handoffs.md`, the `tests` column, and the retry and rescue rules (test).
4. `install.sh update` adds `runs.csv` and `project-log/handoffs.md` to a project that lacks them and keeps existing ones.

## Out of scope
Model selection or tier changes, benchmarks, agent prompt files (`agents/*`), automatic token capture
from CLI logs, Copilot estimator calibration, this repo's own `.workflow/` and `AGENTS.md`.

## After merge (your steps)
1. `./install.sh update .` in the workflow repo, then commit the result on a feature branch.
2. Add `python3 scripts/test-plan.py` to the test command in `AGENTS.md` (I leave it out, per assumption 1).
3. `./install.sh update <project>` for each installed project.

## Trade-offs
- Reading claims from `HEAD` means a lead must commit a claim before a builder starts. `LEAD.md` already requires this.
- `--check-range` is a lead step, not a server-side guard. Branch protection would need GitHub Pro for a private repo.
- Using git history to detect "unedited" templates needs the workflow repo as a git checkout. A zip
  copy falls back to "identical or `.new`", which is safe but noisier.
- `plan.py` decides from what the lead writes in `TASKS.md`. A wrong tier or a missing dependency gives a
  wrong path; the overlap check limits the damage to file conflicts.
- No new agents and no new framework: two scripts' worth of new code (`plan.py`, hook range mode), rest is edits.
