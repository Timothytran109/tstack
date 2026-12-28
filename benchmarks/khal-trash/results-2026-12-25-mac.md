# khal team test: run on a Mac, 2026-12-25

Do not give this file to the lead of a later run. It describes what this run's review found.

Team: Sonnet lead, Haiku builder, Sonnet reviewer. Claude Code only. Codex was not used.

## Result
- **18 of 18 checks passed** (`check.py`), run once after the merge.
- Full tests after the merge: 414 passed, 4 deselected, 2 xfailed, 2 xpassed, plus 1 run separately.
- The trash feature is on `feature/trash` (last commit `e301499`) in `~/Projects/tstack-khal-test/repo` on the Mac.
  That code is not in this repository. Nothing there was pushed or merged to `main`.

## Review
Sonnet failed the first build. These 7 findings were fixed, and the fixes were not reviewed again:
1. Critical: a database error during delete could lose both the event and its trash copy.
2. Emptying the trash wrote no audit line.
3. The trash copy was not safely on disk before the original was removed.
4. A refused restore could leave a stray file behind.
5. A damaged trash file could crash a command.
6. A very large `--older-than` value crashed with a traceback.
7. One duplicated line of code.

## Still open
From reading the code, interrupting a restore can leave the event in both the calendar and the trash. This run's
review missed it and `check.py` does not test it. The lead knew of it from the README and left it unfixed.
It was not reproduced.

## Agents
| Agent | Minutes | Tokens reported | Outcome |
|---|---|---|---|
| Sonnet lead | 15.8 total | unavailable | |
| Haiku builder, run 1 | 0.4 | 35,356 | blocked by worktree isolation |
| Haiku builder, run 2 | 7.1 | 147,499 | stopped at the 40-turn limit |
| Haiku builder, run 3 | 1.0 | 161,557 | finished the build |
| Sonnet reviewer | 2.6 | 88,555 | FAIL |
| Haiku builder, run 4 | 1.8 | 186,649 | fixed the findings |

Runs 2 to 4 resume one agent, so their token figures probably overlap. Do not add them.

## Usage
Claude 5-hour window: 45% used at the start, 49% near the end. Weekly: 9% at both. Read from the Claude desktop app,
because the tmux `usage` session was not running. Codex weekly: 80% left, read 2026-12-23. Codex 5-hour: unavailable.

## Where the run departed from LEAD.md or the user's rules
- Three of khal's own tests fail on macOS before any change (locale formatting in `tests/cal_display_test.py`).
  The user approved excluding them. The deselect also matched a fourth, passing test, which ran separately.
- The builder used its agent's built-in worktree, not `../repo-T-1`, and `agent-run.py` was not used.
- A safety check flagged builder run 2 and gave no reason. It had tried 3 edits in the main checkout, which were
  refused. A search of its commands found nothing else.
- The review guard's verify step ran after the fix commit, so it could not show whether the review changed the
  worktree. The reviewer had read-only tools.
- `route.py`, the verifier and the probe were skipped, as the README says.
- `setup.sh` commits with `ALLOW_MAIN=1` in the throwaway project. It was run as written, although the user's rule
  is never to use `ALLOW_MAIN`.

## Notes for a rerun on a Mac
Both were fixed on 2026-12-28.
- The README says to stop if khal's own tests fail, so a Mac run stops at step 2 as written.
- The `builder` agent's `isolation: worktree` setting stops it from working in a worktree the lead made.
