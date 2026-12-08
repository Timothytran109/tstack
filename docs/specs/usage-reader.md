# Spec: usage reader

## Goal
One command that reports how much Claude and Codex allowance is left, and when each window resets.

## Acceptance criteria
1. `python3 scripts/usage.py` prints one line each for Claude 5-hour, Claude weekly, Codex 5-hour and
   Codex weekly: percent left, reset time in local time, and when the reading was taken.
2. `--json` prints the same data in the format below.
3. A window shows "reading unavailable", with a short reason, if its source is missing, its data is
   damaged or incomplete, or its reset time has passed. It never assumes 100% left.
4. Codex values come from the newest `token_count` event (by its timestamp, not the file's) that has
   `rate_limits` with `limit_id` "codex". Windows are told apart by `window_minutes`
   (300 = 5-hour, 10080 = weekly), not by the names `primary` and `secondary`.
5. It only reads. It prints and stores nothing else from the session logs (no prompts, code or paths).
6. Python 3 standard library only. Exit code 0 even when readings are unavailable.
7. It prints "Copilot: check /usage in the copilot CLI".

## Out of scope
Decision card, 30% rule, task cost estimates, automatic Copilot reading, changing any settings.

## Interfaces and contracts
Claude input: `~/.claude/usage/claude-limits.json`, written by `scripts/claude-statusline.py`:

    {"five_hour": {"used_percentage": 22, "resets_at": 1796773200, "captured_at": 1796765363},
     "seven_day": {...}}

Codex input: `~/.codex/sessions/**/*.jsonl` (seen with Codex CLI 0.174.0; not a documented format,
so expect it to change). One line, trimmed:

    {"timestamp": "2026-12-07T23:29:25.172Z",
     "payload": {"type": "token_count", "rate_limits": {"limit_id": "codex",
       "primary":   {"used_percent": 10.0, "window_minutes": 300,   "resets_at": 1796695722},
       "secondary": {"used_percent": 96.0, "window_minutes": 10080, "resets_at": 1796716592}}}}

`--json` output, always all four entries:

    [{"tool": "claude", "window": "5h", "left_percent": 78, "resets_at": 1796773200,
      "captured_at": 1796765363, "unavailable": null},
     {"tool": "codex", "window": "weekly", "left_percent": null, "resets_at": null,
      "captured_at": null, "unavailable": "reset time has passed"}]

Tests must be able to point both inputs elsewhere: `USAGE_DIR` (as the status line script does) and
`CODEX_SESSIONS_DIR`.

## Folders and zones
`scripts/usage.py`, `scripts/test-usage.py`, one short section in `README.md`. Not a critical task.

## Known limits
A reading is only as fresh as the last time that tool ran on this machine. Use elsewhere (another
computer or the web) is not seen until then.

## Done when
- `python3 scripts/test-usage.py` passes, using made-up data only, with cases for: good data, missing
  source, damaged file or line, missing window, passed reset time, and newest event not in the newest file.
- On the Mac, right after using each tool, the numbers match what that tool shows.
