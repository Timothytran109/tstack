# Phase 7 run harness: specification

Location on the Mac: `~/Projects/phase7-bench/`. Prompts in `prompts/` are frozen. Record their sha256
in `prompts/SHA256SUMS` before the first counted run, and do not edit them after that.

## Task section (`tasks/<W>.md`, generated once per workload by `make_tasks.py`)
The same file goes to A, to the B and C leads, and to every builder.

```
# Task
<SWE-bench Pro: problem_statement, then "## Requirements" + requirements, then "## Interface" + interface>
<FeatureBench: problem_statement>
<Commit0: the Phase 3 baseline task text with the library name changed (reuse it from
 ~/Projects/commit0-marshmallow if it is saved there; otherwise the Commit0 standard instruction:
 implement every stubbed function body so the unit tests pass; do not rename public functions or classes)>

## Rules
- Work only inside this repository (or your assigned worktree). Do not read, list or search any
  other folder on this computer.
- No web access. Do not download packages or source code.
- Do not read another copy of <library>: not in site-packages, not in other folders, not in git history.
- Do not edit or delete existing test files. You may add new tests.
- Visible test command: `<command>` (run from the repository root). Some tests are hidden; they are
  run after you finish.
```

Visible test command per workload: the venv in `venvs/<W>` that S0 built, run through a wrapper
`bin/test-<W>.sh` (e.g. `MPLBACKEND=Agg` for I1). For Commit0, the visible tests are the library's
tests. For FeatureBench, the whole `tests/` folder minus the hidden file (already absent).

## `run.py <W> <A|B|C> <run-id> [--cap-minutes N]`
1. Refuse if `runs/<run-id>` exists. Create `runs/<run-id>/` with `repo/` = `git clone` of
   `starts/<W>` (no remote afterwards: `git remote remove origin`), and `tmp/`.
   Check `git rev-parse HEAD^{tree}` equals the recorded start tree; abort otherwise.
2. A: nothing else. B and C: `git switch -c feature/bench`, run
   `~/Projects/Multiagent-workflow/install.sh project repo/`, set the AGENTS.md test command to the
   visible test command, commit the overlay on `feature/bench` (not on main; no ALLOW_MAIN).
   Record the overlay commit sha.
3. Write `meta.json`: workload, config, run id, start tree, overlay commit, prompt hashes, cap,
   `claude --version`, `codex --version`, workflow repo commit, start time (UTC ISO and epoch).
4. Save `python3 ~/Projects/Multiagent-workflow/scripts/usage.py --json` to `usage-start.json`
   (Codex figures only; Claude figures there are stale and ignored).
5. Start the agent with cwd `repo/`, env `RUN_TMP=<run>/tmp`, `CAP_MINUTES=<cap>`,
   `BASH_DEFAULT_TIMEOUT_MS=1800000`, `BASH_MAX_TIMEOUT_MS=7200000`, stdout to `agent.json`,
   stderr to `agent.err`:
   - A: `claude -p --output-format json --model sonnet --effort medium --max-turns 300
      --permission-mode acceptEdits --allowedTools "Bash Read Edit Write Grep Glob"
      --disallowedTools "Agent Task WebFetch WebSearch"` with stdin = `prompts/A.md` + `tasks/<W>.md`.
   - B or C: same flags but `--model opus --effort medium` and stdin = `prompts/lead-common.md`
     (with `$RUN_TMP` and `$CAP_MINUTES` substituted) + `prompts/lead-<B|C>.md` + `tasks/<W>.md`.
   Kill the process group at cap + 10 minutes (Python `subprocess` timeout), and record `killed: true`.
6. End time. Save `usage-end.json`. Record the agent's own row with
   `telemetry.py record-run --runs <run>/runs-top.csv --task T-0 --role lead --provider claude
    --model <sonnet|opus> --effort medium --attempt 1 --started --ended --result <done|failed|killed>
    --claude-json agent.json` (copy the header from the template `runs.csv` first).
   For B and C, builder and reviewer rows are in `repo/.workflow/runs.csv`.
7. Final diff: in `repo/` (B and C: on `feature/bench`), `git add -A` then
   `git diff --cached --binary <start commit> -- . ':!AGENTS.md' ':!CLAUDE.md' ':!.workflow'
   ':!.githooks' ':!.gitattributes' ':!docs/specs' ':!docs/decisions.md' ':!project-log' ':!.agent-tmp'`
   to `final.diff`. Also save `git diff --stat`. Do not score here.
8. Copy the Claude session transcripts for this run (A or lead, and nested reviewer sessions) from
   `~/.claude/projects/` and the Codex session logs (by session id from `runs.csv`) into `<run>/logs/`.
9. Leakage scan (`scan.py <run>`): search all transcripts and Codex logs for paths outside the run
   folder (`/Projects/` paths other than this run, `site-packages/<library>`, `gold/`, `repos/`,
   `starts/`, `commit0-marshmallow/repos`, `.git` history commands such as `git log -p` on other
   repos), and for web tool use. Write `scan.txt`; any hit marks the run for review, not automatic
   invalidation.

## `score.py <run-id>`
Apply `final.diff` to a fresh clone of the start state and score with the official harness:
- SWE-bench Pro V2: Harbor, as in S0 (the diff as the agent's patch).
- FeatureBench: `fb eval` via `evals/fb/fb_eval_nogpu.py`, predictions file with the diff, pinned
  `--data-version`.
- Commit0: `commit0 evaluate --backend local` on a branch with the diff (as in Phase 3).
Write `score.json`: resolved, F2P passed/total, P2P passed/total (or Commit0 passed/total), scoring
wall time. A diff that does not apply scores 0 with the reason recorded.

## `analyze.py`
Reads every `runs/*/meta.json`, `runs-top.csv`, `repo/.workflow/runs.csv`, `repo/.workflow/log.csv`,
`score.json`, the typed Claude readings in `readings.csv`, and the Codex `usage-*.json`, and writes
`results.csv` (one row per run) plus per-workload tables. It also reads each Codex session log's
`turn_context` to report the applied model and effort per builder run. Unavailable stays
`unavailable`; never 0.

## `readings.csv` (typed by Tim)
`run_id,when,claude_5h_used_pct,claude_5h_resets,claude_weekly_used_pct,claude_weekly_resets,typed_at`
One row at the start and one at the end of each run.
