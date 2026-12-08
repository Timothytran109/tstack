# Spec: decision card and 30% rule

## Goal
One command the lead runs before handing out a task. It either assigns the task automatically, with
a one-line note, or prints a decision card for the user. It never invents a usage figure or a task
cost: anything it cannot back with data says "unavailable".

## Acceptance criteria
1. `python3 scripts/route.py --tier <0-3> --pick <claude|codex>` prints either one line starting
   `AUTO:` or a card starting `DECISION CARD`. `--json` prints the same result as one JSON object
   (format below). Exit code 0 in both cases; 2 for bad arguments.
2. Readings. Claude and Codex readings come from `usage.py` (import its functions; do not copy them).
   The user may type Claude readings instead: `--claude-5h-left N` and `--claude-weekly-left N`
   (0-100, percent left). A typed reading replaces the file reading for that window, has
   `captured_at` = now, and is marked `source: "typed by user"`. File readings are marked
   `source: "usage.py"`.
3. Old readings are not current. A reading counts as current only if it is available, its
   `resets_at` is in the future, and it was captured at most `--max-age` minutes ago (default 15).
   Otherwise the window shows `reading unavailable (<reason>)`, for example
   `reading unavailable (stale: taken 13:50, 95 min ago)`. A stale reading is never used in any
   calculation. A typed reading is current when given, even if the file reading for that window is
   missing or its reset has passed. Its reset time comes from the file reading for that window if
   that file reading is available, else it is unavailable.
4. Task cost estimates come only from `.workflow/log.csv` (path override: `--log`). For an option on
   provider P (claude or codex), take the rows with the same tier whose `builder` column starts with
   P, and whose `P_5h_pct` (or `P_weekly_pct`) is a whole number. With at least `--min-samples`
   such rows (default 3), the estimate is their median, rounded up to a whole number. With fewer,
   the estimate is unavailable and the card says `cost unavailable (N of M tasks logged)`.
   Rows are never mixed across tiers or providers. Missing log file: every estimate unavailable.
5. Options for the card: tier 0: Claude Haiku, Codex Sol low; tier 1: Claude Sonnet medium, Codex
   Sol medium; tier 2: Claude Sonnet high, Codex Sol high; tier 3: Claude Opus medium, Codex Astra
   (both marked `needs your approval`). With `--critical`, the only build option is Codex Sol high
   (tier raised to at least 2), as LEAD.md requires.
6. 30% rule. AUTO only when all hold: the picked option exists after rule 5, it does not need
   approval, its provider's 5-hour reading is current, its 5-hour cost estimate is available, and
   5-hour left minus 5-hour cost is more than 30. The AUTO line names agent, model, effort, estimated
   cost, and left after, for example
   `AUTO: codex Sol high, est. cost 5h 4% (median of 3), Codex 5h 94% -> 90% left`.
   Weekly is a warning only: when the weekly reading is unavailable, or weekly left minus weekly cost
   is 30 or less, add ` WARNING: weekly <reason>` to the line (or the card) but do not block AUTO.
7. Otherwise print the card. It lists every option from rule 5, each with: estimated cost per window
   (or unavailable), and for each of the four windows (Claude 5-hour and weekly, Codex 5-hour and
   weekly) the percent left now, its source and age, and left after the task where both numbers
   exist. It always ends with `Copilot month: reading unavailable (check /usage in the copilot CLI)`
   and a `Wait for reset` option that lists each window's reset time in local time, or
   unavailable. The card's first line after `DECISION CARD` says why AUTO did not apply.
8. Python 3 standard library only. Reads only; writes nothing.

## Out of scope
Mid-task limit handling, parallel-work balancing, Copilot readings, Copilot estimator labels,
changing any settings, writing the log.

## Interfaces and contracts
`--json` output:

    {"result": "auto" | "card",
     "reason": "<why auto did not apply, or null>",
     "pick": {"provider": "codex", "model": "Sol", "effort": "high", "needs_approval": false},
     "options": [{"provider": "codex", "model": "Sol", "effort": "high", "needs_approval": false,
                  "cost": {"5h": 4, "weekly": 1}, "cost_samples": {"5h": 3, "weekly": 3},
                  "left_after": {"5h": 90, "weekly": 98}}],
     "readings": [{"tool": "claude", "window": "5h", "left_percent": 50, "resets_at": 1796773200,
                   "captured_at": 1796772120, "source": "typed by user", "current": true,
                   "unavailable": null}],
     "warnings": ["weekly ..."]}

Unavailable numbers are `null`. `readings` always has the four windows in the order of `usage.py`.

## Folders and zones
`scripts/route.py`, `scripts/test-route.py`, one short section in `README.md`. Not a critical zone.
The lead updates `AGENTS.md` and `.workflow/LEAD.md` (test command, routing step) after review.

## Done when
- `python3 scripts/test-route.py` passes with made-up readings and a made-up log in temporary
  folders (use `USAGE_DIR`, `CODEX_SESSIONS_DIR` and `--log`), with cases for: AUTO; card because
  cost unavailable (fewer than min samples); card because left after is 30 or less (exactly 30 is
  not AUTO); stale file reading shown as unavailable and not used; typed reading replaces a stale
  file reading; passed reset; `--critical`; tier 3 needs approval; weekly warning does not block
  AUTO; missing log; rows of another tier or provider are not used.
- On the Mac, `python3 scripts/route.py --tier 1 --pick codex` with today's real log prints a card
  that says cost unavailable, because fewer than 3 tasks are logged per tier and provider.

## Amendment (T-7): figures from the desktop app's usage tool
9. `--claude-source typed|app` (default `typed`) sets the source of `--claude-5h-left` and
   `--claude-weekly-left`: `typed by user` or `desktop app usage tool`.
10. `--claude-5h-resets` and `--claude-weekly-resets` give the reset time for those figures, as an
    ISO 8601 time with a UTC offset or `Z` (for example `2026-12-09T04:39:59Z`) or epoch seconds.
    The given reset time replaces the one from usage.py. If it has already passed, that window is
    `reading unavailable (reset time has passed)`. A reset time without the matching `-left` figure
    is a bad argument (exit 2), and so is a time that cannot be read.
11. Done when: tests cover both sources, a given reset time shown on the card and in JSON, a passed
    given reset time, and the bad-argument cases. The full test command passes.
