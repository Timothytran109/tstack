#!/usr/bin/env python3
"""Read the latest local Claude and Codex usage limits."""
import argparse
import datetime
import json
import math
import os
import pathlib
import time

WINDOWS = ("5h", "weekly")
CODEX_WINDOWS = {300: "5h", 10080: "weekly"}


def fields(value):
    return value if isinstance(value, dict) else {}


def number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def local_time(epoch):
    return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).astimezone().isoformat(
        timespec="seconds")


def reading(tool, window, data, used_key, captured_at, now, reason=None):
    used, resets_at = data.get(used_key), data.get("resets_at")
    if reason is None:
        if not (number(used) and 0 <= used <= 100 and number(resets_at) and number(captured_at)):
            reason = "window data missing or invalid"
        else:
            try:
                local_time(resets_at)
                local_time(captured_at)
            except (OverflowError, OSError, ValueError):
                reason = "window timestamp invalid"
            else:
                if resets_at <= now:
                    reason = "reset time has passed"
    return {
        "tool": tool,
        "window": window,
        "left_percent": round(100 - used) if reason is None else None,
        "resets_at": resets_at if reason is None else None,
        "captured_at": captured_at if reason is None else None,
        "unavailable": reason,
    }


def claude_readings(folder, now):
    data, reason = {}, None
    try:
        data = fields(json.loads((folder / "claude-limits.json").read_bytes()))
    except FileNotFoundError:
        reason = "Claude usage file missing"
    except (OSError, ValueError, RecursionError):
        reason = "Claude usage file unreadable or damaged"
    for window, key in zip(WINDOWS, ("five_hour", "seven_day")):
        entry = fields(data.get(key))
        yield reading("claude", window, entry, "used_percentage", entry.get("captured_at"), now, reason)


def codex_events(folder):
    try:
        for path in folder.rglob("*.jsonl"):
            try:
                with path.open("rb") as stream:
                    for line in stream:
                        try:
                            event = fields(json.loads(line))
                        except (ValueError, RecursionError):
                            continue
                        payload = fields(event.get("payload"))
                        limits = fields(payload.get("rate_limits"))
                        if payload.get("type") != "token_count" or limits.get("limit_id") != "codex":
                            continue
                        timestamp = event.get("timestamp")
                        if not isinstance(timestamp, str):
                            continue
                        try:
                            if timestamp.endswith("Z"):
                                timestamp = timestamp[:-1] + "+00:00"
                            captured = datetime.datetime.fromisoformat(timestamp)
                            if captured.tzinfo is not None:
                                yield captured.timestamp(), limits
                        except (OverflowError, OSError, ValueError):
                            continue
            except OSError:
                continue
    except OSError:
        return


def codex_readings(folder, now):
    captured_at, limits = max(codex_events(folder), key=lambda event: event[0], default=(None, {}))
    reason = "no valid Codex rate limit event" if captured_at is None else None
    found = {}
    for key in ("primary", "secondary"):
        entry = fields(limits.get(key))
        minutes = entry.get("window_minutes")
        if number(minutes) and minutes in CODEX_WINDOWS:
            found[CODEX_WINDOWS[minutes]] = entry
    for window in WINDOWS:
        yield reading("codex", window, found.get(window, {}), "used_percent", captured_at, now, reason)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the four readings as JSON")
    args = parser.parse_args()

    usage_dir = pathlib.Path(os.environ.get("USAGE_DIR") or pathlib.Path.home() / ".claude" / "usage")
    sessions_dir = pathlib.Path(os.environ.get("CODEX_SESSIONS_DIR") or pathlib.Path.home() / ".codex" / "sessions")
    now = time.time()
    readings = [*claude_readings(usage_dir, now), *codex_readings(sessions_dir, now)]
    if args.json:
        print(json.dumps(readings))
        return

    labels = {"claude": "Claude", "codex": "Codex"}
    windows = {"5h": "5-hour", "weekly": "weekly"}
    for result in readings:
        label = f"{labels[result['tool']]} {windows[result['window']]}"
        if result["unavailable"]:
            print(f"{label}: reading unavailable ({result['unavailable']})")
        else:
            resets_at = local_time(result["resets_at"])
            captured_at = local_time(result["captured_at"])
            print(f"{label}: {result['left_percent']}% left, resets {resets_at}, read {captured_at}")
    print("Copilot: check /usage in the copilot CLI")


if __name__ == "__main__":
    main()
