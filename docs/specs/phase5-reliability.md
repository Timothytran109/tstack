# Spec: Phase 5 operational reliability and observability

Audit and plan approved by Tim on 2026-12-10. Base: `main` at `42fbc5d`. Feature branch:
`claude/project-thread-i1xf6a`. Tasks T-16 to T-23. Each task section below is the spec for that task.
Do not change model assignments, effort policy, routing thresholds, review selection, Copilot logic,
or calibration observations. Stdlib only. No new dependencies.

## Shared contracts (written before building; every task follows them)

### Timestamps and numbers
- Times are UTC ISO 8601 with a `Z` suffix and whole seconds: `2026-12-10T03:30:00Z`.
- `seconds` is a whole number: `ended_at - started_at`, rounded down.
- A value that was not measured is the literal string `unavailable`. Never write 0 for a missing value.
  An empty field in an old row (added by a column migration) means "not recorded" and readers treat it
  as `unavailable`.

### `.workflow/runs.csv` (one row per agent invocation)
Header (the first 8 columns are unchanged; 13 are appended):

    date,task_id,role,agent,attempt,minutes,tokens,result,started_at,ended_at,seconds,provider,model,effort,session_id,input_tokens,cached_input_tokens,cache_write_tokens,output_tokens,reasoning_tokens,token_source

- `role`: `lead`, `builder`, `reviewer`, `rescuer`, `estimator`, `explainer`.
- `provider`: `codex` or `claude` (or `copilot`). `model`, `effort`: as passed to the tool, else `unavailable`.
- Token columns keep each provider's own meaning. Never add them across providers.
  - Codex (from the session rollout's last `token_count.info.total_token_usage`):
    `input_tokens` = `input_tokens` (includes cached input), `cached_input_tokens` = `cached_input_tokens`,
    `cache_write_tokens` = `cache_write_input_tokens`, `output_tokens` = `output_tokens` (includes
    reasoning), `reasoning_tokens` = `reasoning_output_tokens`. `token_source` = `codex-rollout`.
  - Claude (from `claude -p --output-format json`, field `usage`): `input_tokens` = `input_tokens`
    (excludes cache), `cached_input_tokens` = `cache_read_input_tokens`, `cache_write_tokens` =
    `cache_creation_input_tokens`, `output_tokens` = `output_tokens`, `reasoning_tokens` =
    `usage.output_tokens_details.thinking_tokens` when present (seen in Claude Code 2.1.x during the
    smoke test), else `unavailable`. `token_source` = `claude-json`.
  - Claude Agent-tool subagent (one total and a duration, T-24): legacy `tokens` = the total, the five
    columns `unavailable`, `token_source` = `claude-agent-total`.
  - Nothing available: all five are `unavailable` and `token_source` = `unavailable`.
- Legacy `minutes` = `seconds // 60` when seconds is known, else `unavailable`. Legacy `tokens` =
  Codex `total_tokens` or Claude input + cache read + cache creation + output, else `unavailable`.
- No commas inside fields.

### `.workflow/log.csv` (one row per task)
Append 4 columns after `tests`: `started_at,ended_at,elapsed_seconds,agent_seconds`.
- `started_at`: when the lead started the task (planning included). `ended_at`: when the lead finished
  integration verification (tests and claim check on the feature branch after the merge).
- `elapsed_seconds`: wall clock, `ended_at - started_at`. `agent_seconds`: sum of `seconds` over the
  task's non-lead `runs.csv` rows; `unavailable` if any of them is unavailable. Parallel runs make
  `agent_seconds` larger than `elapsed_seconds`; that is expected and must not be "fixed".
- `minutes` stays (wall clock, whole minutes) for compatibility.

## T-16: Telemetry library and CLI (`scripts/telemetry.py`)
Goal: read per-invocation tokens and record timing without double counting.

Acceptance criteria:
1. `codex_session(sessions_dir, session_id)` returns a dict with `session_id`, `cwd`, `model`,
   `cli_version`, `started_at`, and the five token columns, from the rollout file whose `session_meta`
   payload `id` equals `session_id` (search `**/*.jsonl` under `sessions_dir`). Tokens come from the
   last `event_msg` with `payload.type == "token_count"` and a dict `payload.info.total_token_usage`
   (cumulative; never sum events). `model` is the last `turn_context.payload.model`, else the last
   `token_usage_record.payload.model`, else `unavailable`. Missing file, missing session, or no usable
   token event gives `unavailable` tokens and a `reason`; never 0. Damaged lines are skipped.
2. `claude_result(obj)` maps a `claude -p --output-format json` result object to the five token
   columns per the contract, plus `session_id` and `model` (the only key of `modelUsage` when there is
   exactly one, else `unavailable`). Missing fields give `unavailable`.
3. `append_run(path, row)` appends one row in the contract's column order. It refuses (raises, CLI exit
   2) when the file header is not exactly the new header, with a message that names
   `install.sh update`. It refuses commas and newlines in values.
4. `task_summary(runs_path, task_id)` returns `started_at`, `ended_at`, `elapsed_seconds` (from the task's
   `lead` row), and `agent_seconds` per the contract; `unavailable` where data is missing.
5. CLI: `telemetry.py codex-session --session ID [--sessions-dir DIR]` prints JSON;
   `telemetry.py record-run --runs FILE --task T --role R --provider P --model M --effort E
   --attempt N --started ISO --ended ISO --result S [--session ID] [--codex-sessions-dir DIR |
   --claude-json FILE]` appends one row; `telemetry.py task-summary --runs FILE --task T` prints JSON.
   `--sessions-dir` defaults to `$CODEX_SESSIONS_DIR` or `~/.codex/sessions` (same as usage.py).

Tests (`scripts/test-telemetry.py`, unittest, fixtures in temp dirs): repeated cumulative events in one
session (last wins, not the sum); two sessions in the same tree; session not found; token event without
`info`; damaged lines; Claude JSON with and without cache fields; header mismatch refusal; comma
refusal; parallel builder rows where `agent_seconds > elapsed_seconds`; missing seconds gives
`unavailable`.
Out of scope: calling providers, editing usage.py.
Critical: yes (record schema other reports depend on).

## T-17: Usage window comparison (`scripts/usage.py --compare`)
Root cause (audit): Codex reports `resets_at` 1 to 2 seconds apart within one window. A genuine reset
moves `resets_at` forward by at least the window length (5 hours or 7 days).

Acceptance criteria:
1. `usage.py --compare START.json END.json [--started EPOCH] [--max-age SECONDS]` reads two outputs of
   `usage.py --json` and prints a JSON list, one entry per tool and window, with `tool`, `window`,
   `used_percent_delta` (start `left_percent` minus end `left_percent`) or null, and `unavailable`
   (null or a reason).
2. Same window only when: both readings available; `abs(end.resets_at - start.resets_at) <= 60`;
   `end.captured_at > start.captured_at`; `end.captured_at < start.resets_at`; and end `left_percent`
   is not above start `left_percent`. Each failure has its own reason text.
3. With `--started`, a start reading older than `--max-age` seconds (default 600) before `--started` is
   `unavailable` ("start reading stale").
4. Existing `usage.py` and `--json` output do not change.

Tests (`scripts/test-usage.py`): equal resets; 1 and 2 seconds apart (accepted); 61 seconds apart and
a genuine 5-hour reset (rejected); missing start; missing end; end captured after the start reset;
rising `left_percent`; stale start.
Critical: no.

## T-18: Reviewer isolation
Root cause (audit): the Claude reviewer has unrestricted Bash; read-only is prompt-only; subagent
`permissionMode` is ignored when the parent runs in acceptEdits, auto, or bypassPermissions.

Acceptance criteria:
1. `agents/claude/reviewer.md`: `tools: Read, Grep, Glob` and `disallowedTools: Bash, Edit, Write,
   NotebookEdit`. The instructions say the lead passes the diff file, test output file, spec path, and
   claim; the reviewer must not ask for or run commands. Model and effort unchanged.
2. `agents/codex/reviewer.toml`: the note names the enforced launch: `codex exec --sandbox read-only`
   (through `scripts/agent-run.py codex --role reviewer`, T-22) or `/codex:review`. Model and effort
   unchanged.
3. `scripts/review-guard.py snapshot WORKTREE OUT.json` records: HEAD commit, symbolic ref (or
   detached), `git ls-files -s` digest, `git status --porcelain=v1 -z --untracked-files=all` entries,
   and a sha256 of the content of every file listed in that status, plus a digest of
   `git for-each-ref` and `git stash list`. It writes nothing inside the worktree (refuse an OUT path
   inside it).
4. `scripts/review-guard.py verify WORKTREE SNAPSHOT.json` exits 0 when nothing changed and 1 with a
   list of differences otherwise; exit 2 on bad input. Ignored files are out of scope (documented).

Tests (`scripts/test-review-guard.py`, temp repos): clean; tracked edit; edit of an already dirty file;
new untracked file; staged change; commit; branch switch; detached checkout; new tag; stash; OUT inside
the worktree refused; reviewer.md frontmatter has no Bash, Edit, or Write in `tools`.
Critical: yes (hard to notice).

## T-19: Installer metadata and runs.csv migration (critical zone: install.sh)
Acceptance criteria:
1. `install.sh project` and `install.sh update` never copy `.DS_Store`, `._*`, `Thumbs.db`, or
   `desktop.ini` from `templates/project/`, at any depth. Other files are unchanged.
2. Template headers follow the shared contract: `templates/project/.workflow/runs.csv` has the new
   21-column header; `templates/project/.workflow/log.csv` has the 4 new trailing columns.
3. `install.sh update` migrates `.workflow/runs.csv` the same way it migrates `log.csv`: when the old
   header is a prefix of the new one, append empty fields to every row, keep a `.bak.<stamp>` backup,
   and preserve line endings; otherwise list it under "Merge by hand". Dry run changes nothing.
   `runs.csv` joins the dirty-file check. A missing `runs.csv` is added.
4. `scripts/test-plan.py` template header test updated to the new headers.

Tests (`scripts/test-install.sh`): fresh install and update with `.DS_Store`, `._x`, `Thumbs.db`,
`desktop.ini` in the template source (none copied); runs.csv migration keeps rows and makes a backup;
dry run leaves runs.csv unchanged; all existing cases pass.
Threat model: a migration that drops or reorders rows (caught by row diff test); copying through a
symlink (existing check kept); metadata excluded too broadly (test that normal dotfiles such as
`.workflow/` and `.githooks/` still install).
Critical: yes (zone).

## T-20: Task archival (`plan.py --archive`)
Root cause (audit): archiving is manual and missing from LEAD.md; T-15 and claims T-2 to T-15 are stale.

Acceptance criteria:
1. `plan.py --archive T-N [--root DIR]` (run on the feature branch) checks `feat/T-N` exists and is an
   ancestor of HEAD (merged); otherwise exits 2 and changes nothing. `--force-unmerged` is not provided.
   A lead task with no `feat/` branch may pass `--no-branch` explicitly.
2. It moves the task's row from `.workflow/TASKS.md` to the table in `project-log/tasks.md`, mapping
   columns by header name (missing columns left empty), and removes the `T-N |` line(s) from
   `.workflow/claims.md`. Other lines, comments, and `ALWAYS` are kept byte for byte.
3. Repeating it after a successful archive exits 0 and changes nothing. For a task that is already in
   `project-log/tasks.md` but still has a claim line (stale claims from before this tool), it only
   removes that claim line. A task that an active task
   still depends on can be archived (dependencies are satisfied from `project-log/tasks.md`).
4. Writes are atomic (temp file then rename). It does not commit.

Tests (`scripts/test-plan.py`): merged task archived; unmerged refused with no change; repeat is a
no-op; claim of another task untouched; dependent active task still plans after archival.
Critical: no.

## T-21: Calibration analysis portability (`project-log/calibration/`)
Acceptance criteria:
1. `analyze.py` reads its inputs relative to the repository (`--records DIR`, default the
   `project-log/` folder next to it) and never uses a home-directory path.
2. `project-log/calibration/task-logs.csv`: a verbatim snapshot of the 12 matching rows from the
   external bench `log.csv` files, each with `project` and `source` (path relative to the bench root)
   columns added in front. Original values unchanged. `analyze.py` reads retries and Codex deltas from it.
3. `project-log/calibration/README.md` lists inputs, which statistics are reproducible from the repo,
   and which need external artifacts (bench folder, Docker images, hidden tests).
4. From a fresh checkout `python3 project-log/calibration/analyze.py` prints the same figures as
   `docs/phase4-results.md`.

Tests: `scripts/test-calibration.py` runs the analysis from a temp copy with `HOME` set to an empty
folder and checks the headline figures.
Critical: no.

## T-22: Execution boundary (`scripts/agent-run.py`)
Root cause (audit): the `codex:codex-rescue` forwarder never passes `--cwd`, so Codex runs in the
Claude session folder with write access there.

Acceptance criteria:
1. `agent-run.py codex --task T-N --role builder|reviewer|rescuer --worktree DIR --model M --effort E
   --prompt-file F [--runs FILE] [--attempt N]` and `agent-run.py claude ... --agent NAME` (same
   options) run the agent with its working directory set to the worktree.
2. Before running, it refuses (exit 2, nothing started) unless: DIR exists; `git -C DIR rev-parse
   --show-toplevel` equals DIR (resolved); DIR is a linked worktree (its git dir differs from the common
   dir); the branch is `feat/T-N` for builder and rescuer roles; DIR is not the current working
   directory's toplevel, and not the main worktree.
3. Codex: `codex exec --json --cd DIR --sandbox workspace-write` for builder and rescuer, `--sandbox
   read-only` for reviewer, `-m M -c model_reasoning_effort=E`, prompt on stdin. The session id comes
   from the `thread.started` event. Tokens come from `telemetry.codex_session`. `TMPDIR` is set to `DIR/.agent-tmp` (created if missing) for
   workspace-write runs, because the macOS Codex sandbox cannot write the system temp folder and a
   linked worktree's git dir is outside the writable root. `.agent-tmp/` is added to the repository's
   `info/exclude` (`git rev-parse --git-path info/exclude`) if not already there.
4. Claude: `claude -p --output-format json --agent NAME` with `cwd=DIR`; builder uses
   `--permission-mode acceptEdits`; reviewer uses `--permission-mode dontAsk --allowedTools
   "Read,Grep,Glob"`. Tokens from `telemetry.claude_result`. Never `--agents`, `--bare`, or skipped
   permission checks.
5. It records start and end times and appends one `runs.csv` row through `telemetry.append_run`, even
   when the agent fails (result `failed`). The agent's exit status is passed through.
6. For reviewer runs it takes a `review-guard.py` snapshot before and verifies after; a change makes the
   result `rejected: worktree changed` and exit 3.

Tests (`scripts/test-agent-run.py`): fake `codex` and `claude` on `PATH` that record cwd, args, and
stdin and emit fixture output; refusal cases (lead checkout, main worktree, wrong branch, missing dir,
subfolder of a worktree); cwd and sandbox flags; token row written; failed run still logged; reviewer
that edits a file is rejected.
Depends: T-16 (telemetry), T-18 (review-guard), T-19 (runs.csv header).
Critical: yes (hard to notice).

## T-24: Total-only token figures (`telemetry.py record-run`)
Found while building: the Claude Code Agent tool reports one token total and a duration for a subagent
run (`subagent_tokens`, `duration_ms`), with no categories.

Acceptance criteria:
1. `record-run` accepts `--total-tokens N --token-source NAME` (both required together; not with
   `--claude-json` or a Codex session lookup). It writes N to the legacy `tokens` column, `unavailable`
   to the five category columns, and NAME (for example `claude-agent-total`) to `token_source`.
2. N must be a whole number of at least 0; anything else exits 2 and writes nothing.

Tests (`scripts/test-telemetry.py`): row written as above; flag missing its partner refused; combined
with `--claude-json` refused; negative or non-integer refused.
Depends: T-16. Critical: no.

## T-23: Docs and wiring (lead)
1. Both LEAD.md files: build and review through `agent-run.py`; Claude reviewer gets the diff and test
   output as files; review guard; `usage.py --compare`; `telemetry.py task-summary`; archive step in
   Finishing. The `/codex:rescue` build line is replaced; `/codex:review` stays allowed for review.
2. AGENTS.md (this repo and template where it applies): test command includes the new test files.
3. README and SETUP: new scripts, upgrade notes (`install.sh update` migrates runs.csv and log.csv).
4. HANDOFF.md reconciled with git history; old handoff appended to `project-log/handoffs.md`.
5. `docs/phase4-results.md`: the unavailable-delta reasons, the forwarder impact, the analysis command.
   No original observation changes.
6. Migrate this repo's `.workflow/runs.csv` and `log.csv` headers; archive T-15 to T-23 and stale claims.

## Done when
All acceptance criteria above are met, the full AGENTS.md test command passes on Linux and macOS, every
critical task had an independent review whose confirmed findings are resolved, and the approved smoke
tests have run.
