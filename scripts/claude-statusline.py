#!/usr/bin/env python3
"""Claude Code status line that saves the usage limits it is given.

Claude Code sends session JSON on stdin and shows what this prints. Only the 5-hour and
7-day limit numbers are saved, to ~/.claude/usage/claude-limits.json (override the folder
with USAGE_DIR). A window that is missing keeps its older entry; check captured_at and
resets_at before trusting it. If resets_at has passed, there is no current reading.
"""
import json
import math
import os
import pathlib
import sys
import tempfile
import time

WINDOWS = {"five_hour": "5h", "seven_day": "7d"}


def number(value):
    ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    return ok and math.isfinite(value)


def read_windows(data, now):
    limits = data.get("rate_limits") if isinstance(data, dict) else None
    found = {}
    for name in WINDOWS:
        window = limits.get(name) if isinstance(limits, dict) else None
        if not isinstance(window, dict):
            continue
        used, resets = window.get("used_percentage"), window.get("resets_at")
        if number(used) and number(resets):
            found[name] = {"used_percentage": used, "resets_at": resets, "captured_at": now}
    return found


def save(found):
    folder = pathlib.Path(os.environ.get("USAGE_DIR") or pathlib.Path.home() / ".claude" / "usage")
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / "claude-limits.json"
    try:
        saved = json.loads(target.read_text(encoding="utf-8"))
        assert isinstance(saved, dict)
    except Exception:
        saved = {}
    saved.update(found)
    # Write to a temporary file first, so a reader never sees half a file.
    handle, temp = tempfile.mkstemp(dir=folder, suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        json.dump(saved, out, indent=2)
    os.replace(temp, target)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        data = {}
    found = read_windows(data, int(time.time()))
    if not found:
        print("usage: no reading")
        return
    text = "  ".join(f"{WINDOWS[n]} {100 - w['used_percentage']:.0f}% left" for n, w in found.items())
    try:
        save(found)
    except OSError:
        text += "  (not saved)"
    print(text)


if __name__ == "__main__":
    main()
