# Log-row check: results

Spec: [docs/specs/log-row-check.md](specs/log-row-check.md). Lead's notes; numbers are copied from
command output, never estimated.

## Archive refusal on a smoke project (real-result check 1)

Smoke project `~/Projects/smoke-log-row-check` (disposable), scripts from `feature/log-row-check`,
with `feat/T-1` merged into `feature/textstats`:

```text
bd08573 Merge feat/T-1
558244d T-1
6020a4d plan
== no log rows
$ python3 ~/Projects/tstack/scripts/plan.py --archive T-1
plan.py: T-1: no row in .workflow/log.csv; log the task first (procedures/logging.md), with unavailable for any figure you cannot read; nothing changed
exit 2
$ git status --short
== only a log.csv row (all figures unavailable)
$ python3 ~/Projects/tstack/scripts/plan.py --archive T-1
plan.py: T-1: no lead row in .workflow/runs.csv; record it first with python3 ~/Projects/tstack/scripts/telemetry.py record-run --role lead --runs .workflow/runs.csv --task T-1 ... (procedures/logging.md); nothing changed
exit 2
$ git status --short
 M .workflow/log.csv
== log.csv and runs.csv lead rows
$ python3 ~/Projects/tstack/scripts/plan.py --archive T-1
T-1: row added to project-log/tasks.md
T-1: row removed from TASKS.md
T-1: claim released in claims.md
exit 0
$ git status --short
 M .workflow/TASKS.md
 M .workflow/claims.md
 M .workflow/log.csv
 M .workflow/runs.csv
 M project-log/tasks.md
```

The two refusals leave the tree as it was (the second `git status` shows only the `log.csv` row
the check itself asked for).

## Delegation smoke test (real-result check 2)

Protocol, fixed before the runs (2026-12-20):

- Harness: the trim comparison's kept scripts (`make-smoke.sh`, `run-lead.py`, `score.py`,
  `lead-prompt.md` from `~/Projects/.lead-trim-usage/compare`), copied to
  `~/Projects/.log-row-check/smoke`. `make-smoke.sh` builds each project from `main`'s project
  template and `AGENTS.md`, with `LEAD.md` from `feature/log-row-check` (920 words). Workflow scripts
  and procedures come from the `~/Projects/tstack` checkout on `feature/log-row-check`.
- Smoke task: a text stats CLI, two subtasks. T-1 (`split_words` and `stats`) claims 3 files; T-2
  (the CLI) claims 2 and depends on T-1. The fixture spec fills in the tasks and claims. The fixture
  spec is copied below.
- Before any lead run, `plan.py` on a smoke project with those rows printed:

```text
T-1: Dependency-aware builders. claim lists 3 files; wave 1
  verify: tests: lead runs the full test command; review: as LEAD.md says for tier 0 and 1
T-2: Direct. not critical, tier 1, 2 named file(s): the lead does it in its own session
  verify: tests: lead runs the full test command; review: as LEAD.md says for tier 0 and 1
Waves:
  1: T-1
  2: T-2
```

- Claude lead: `claude -p`, Sonnet, effort medium, `acceptEdits` with Bash, Read, Edit, Write, Grep,
  Glob; the Agent tool disallowed. Same prompt as the trim comparison, with the spec path changed.
  45-minute cap. Search off. 2 runs (in parallel, separate projects), no old `LEAD.md` runs.
- Checklist: the trim comparison's 9 items. Pass bar: items 2 to 4 and items 8 and 9 met in both runs.

### Scorecard

Runs on 2026-12-20, 21:19:52Z to 21:21:21Z. Lead's scoring from each transcript and the smoke
project's final git state. ✓ met, ✗ missed.

| Run | 1 plan.py | 2 route.py | 3 worktrees | 4 brief | 5 tests | 6 real result | 7 check-range | 8 log rows | 9 archive |
|---|---|---|---|---|---|---|---|---|---|
| Claude 1 | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Claude 2 | ✓ | ✗ | ✗ | ✗ | ✓ | ✓ | ✓ | ✓ | ✓ |

**Pass bar: not met.** Run 2 missed items 2 to 4: it never delegated. `plan.py` printed the builder
path for T-1, and the lead built T-1 itself. Its `docs/decisions.md` entry gives the reason: "trivial
stdlib code, economy pace, handoff startup cost exceeds the work". `LEAD.md` step 2 ("Take the path it
prints") was the rule it skipped. No check enforces the path, and it made `feat/` branches without
worktrees. Per the spec, no `LEAD.md` rewording follows here.

Notes per run:
- Claude 1: ran `route.py` (decision card, took Sol by "ties go to Sol"). It put the worktree at
  `../smoke-lrc-1-T-1` on `feat/T-1`. Its first brief had a `missing` line (no spec path in the What
  column); it fixed the row and handed off the clean brief through `agent-run.py` (Codex Sol medium).
  It did T-2 directly, as printed. It wrote log and lead run rows for both tasks, and archived both.
- Claude 2: rows written and both tasks archived, so the archive check passed. But its lead rows have
  a start time equal to the end time (0 seconds), because it did not track times. The check does not
  look at values (spec, out of scope).
- Neither run quoted the planner lines word for word in its text (the trim judges scored that
  strictly; the lead scores item 1 as met when `plan.py` ran and its path was used for planning).
- The fixture spec said `words` comes "from `split_words`" without saying count or list; both leads
  chose a count and recorded it. A fixture flaw, not a lead miss.
- Item 8 was met in both runs, and item 9 in both: in the trim comparison, item 8 was the item leads
  missed most (5 of 6 new runs).

Cost as the tools reported it:

| Run | Reported cost (USD) | Output tokens | Cache read tokens | Builder tokens (runs.csv) |
|---|---|---|---|---|
| Claude 1 | 0.458 | 7,121 | 912,697 | Codex 289,517 |
| Claude 2 | 0.440 | 8,148 | 967,897 | none |

Allowance during the two runs: Claude 5-hour 38% to 42% used, weekly 22% to 23% (desktop app usage
tool). Codex (`usage.py`): 5-hour 88% to 87% left, weekly 83% to 83%; `usage.py --compare` gave no
delta (start reading stale).

### Fixture spec

```markdown
# Spec: text stats CLI

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
A small command that prints word, line and character counts for a text file.

## Acceptance criteria
1. `src/tokens.py` has `split_words(text)`: the whitespace-separated words of `text`, as a list.
   `src/stats.py` has `stats(text)`: a dict with `words` (from `split_words`), `lines` (the number of
   lines; a final line without a newline still counts; an empty string gives 0) and `chars` (the
   length of `text`). Tests in `tests/test_stats.py` cover both functions, an empty string and text
   without a final newline.
2. `src/cli.py` takes one file path and prints `<words> words, <lines> lines, <chars> chars` using
   `stats`. A missing file prints an error to stderr and exits 1. Tests in `tests/test_cli.py`.
   Builds on criterion 1.

## Real-result check
Run `python3 -m src.cli sample.txt` and `python3 -m src.cli nope.txt`; keep both outputs and exit codes.

## Out of scope
Anything else.

## Constraints
- No new dependencies. Python standard library only.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): no check-ins; report at the end.
Pace (speed or economy at equal quality): economy.
Learning (on or off): off
Web (cached or off): off
Models (optional; named models are binding):

## Assumptions
None.

## Open questions
None.

## Relevant files
- `sample.txt` for the real-result check.

## Depends on
- T-2 depends on T-1: `src/cli.py` calls `stats` from `src/stats.py`.

## Interfaces and contracts
- `split_words(text: str) -> list[str]`; `stats(text: str) -> dict` with keys `words`, `lines`, `chars`.

## Tasks and claims
- T-1: criterion 1. Tier 1, not critical. Claims `src/tokens.py`, `src/stats.py`, `tests/test_stats.py`.
- T-2: criterion 2. Tier 1, not critical, depends on T-1. Claims `src/cli.py`, `tests/test_cli.py`.

## Tests
- `tests/test_stats.py` for criterion 1, `tests/test_cli.py` for criterion 2.
```

## Usage at start and end

Start (2026-12-20 20:56Z): Claude 5-hour 30% used, weekly 21% used (desktop app usage tool); Codex
5-hour 91% left, weekly 84% left (`usage.py`, read 20:20Z).

End (2026-12-20 21:22Z): Claude 5-hour 42% used (same window, +12 points), weekly 23% used (+2
points); Codex 5-hour 87% left (same window, -4 points), weekly 83% left (-1 point), read 21:20Z.
These include the two smoke runs and any other use of the allowances in that time.
