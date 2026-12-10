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
# Codex reports resets_at 1 to 2 seconds apart within one window (seen in Phase 4). A genuine reset
# moves it forward by at least the window length, so 60 seconds cannot hide one.
RESET_TOLERANCE = 60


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


def compare_pair(start, end, started=None, max_age=600):
    """Return (used_percent_delta, reason). The delta is None whenever reason is set."""
    if not isinstance(start, dict) or start.get("unavailable") or start.get("left_percent") is None:
        return None, "start reading unavailable"
    if not isinstance(end, dict) or end.get("unavailable") or end.get("left_percent") is None:
        return None, "end reading unavailable"
    values = [start.get(k) for k in ("left_percent", "resets_at", "captured_at")]
    values += [end.get(k) for k in ("left_percent", "resets_at", "captured_at")]
    if not all(number(v) for v in values):
        return None, "reading values invalid"
    if started is not None and start["captured_at"] < started - max_age:
        return None, "start reading stale"
    if abs(end["resets_at"] - start["resets_at"]) > RESET_TOLERANCE:
        return None, "reset time changed (window reset between readings)"
    if not end["captured_at"] > start["captured_at"]:
        return None, "end reading not newer than start reading"
    if not end["captured_at"] < start["resets_at"]:
        return None, "end reading taken after the start window reset"
    if end["left_percent"] > start["left_percent"]:
        return None, "percent left rose (window reset or inconsistent readings)"
    return start["left_percent"] - end["left_percent"], None


def finite(value):
    number_value = float(value)
    if not math.isfinite(number_value):
        raise argparse.ArgumentTypeError("must be a finite number")
    return number_value


def compare(start_readings, end_readings, started=None, max_age=600):
    def index(readings):
        found = {}
        for entry in readings if isinstance(readings, list) else []:
            if isinstance(entry, dict) and entry.get("tool") in ("claude", "codex") \
                    and entry.get("window") in WINDOWS:
                found.setdefault((entry["tool"], entry["window"]), entry)
        return found

    starts, ends = index(start_readings), index(end_readings)
    results = []
    for tool in ("claude", "codex"):
        for window in WINDOWS:
            delta, reason = compare_pair(starts.get((tool, window)), ends.get((tool, window)),
                                         started, max_age)
            results.append({"tool": tool, "window": window, "used_percent_delta": delta,
                            "unavailable": reason})
    return results


def load_readings(path):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="print the four readings as JSON")
    parser.add_argument("--compare", nargs=2, metavar=("START", "END"),
                        help="compare two saved --json outputs; print per-window deltas as JSON")
    parser.add_argument("--started", type=finite, help="task start (epoch seconds), for --compare")
    parser.add_argument("--max-age", type=finite, default=600,
                        help="oldest start reading in seconds before --started (default 600)")
    args = parser.parse_args()
    if args.compare:
        start, end = (load_readings(path) for path in args.compare)
        print(json.dumps(compare(start, end, args.started, args.max_age)))
        return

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
