#!/usr/bin/env python3
"""Pick a builder or print a decision card from local usage readings and task history."""
import argparse
import csv
import datetime
import json
import os
import pathlib
import subprocess
import sys
import time

# Import the reader without creating a bytecode cache on a read-only run.
sys.dont_write_bytecode = True
from full_self_coding import ModeError, mode_enabled
import usage


MODELS = (
    (("claude", "Haiku", None), ("codex", "Sol", "low")),
    (("claude", "Sonnet", "medium"), ("codex", "Sol", "medium")),
    (("claude", "Sonnet", "high"), ("codex", "Sol", "high")),
    (("claude", "Opus", "medium"), ("codex", "Astra", None)),
)
PROVIDERS = {"claude": "Claude", "codex": "Codex"}
WINDOW_LABELS = {"5h": "5-hour", "weekly": "weekly"}
THRESHOLD = 30


def nonnegative_number(value):
    number = float(value)
    if not usage.number(number) or number < 0:
        raise argparse.ArgumentTypeError("must be a finite number at least 0")
    return int(number) if number.is_integer() else number


def percent(value):
    number = nonnegative_number(value)
    if number > 100:
        raise argparse.ArgumentTypeError("must be a percent from 0 to 100")
    return number


def positive_integer(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def reset_time(value):
    try:
        try:
            epoch = float(value)
        except ValueError:
            if value.endswith("Z"):
                value = value[:-1] + "+00:00"
            timestamp = datetime.datetime.fromisoformat(value)
            if timestamp.tzinfo is None:
                raise ValueError
            epoch = timestamp.timestamp()
        usage.local_time(epoch)
    except (OverflowError, OSError, ValueError):
        raise argparse.ArgumentTypeError("must be an ISO 8601 time with a UTC offset or epoch seconds")
    return int(epoch) if epoch.is_integer() else epoch


def route_readings(args, now):
    usage_dir = pathlib.Path(os.environ.get("USAGE_DIR") or pathlib.Path.home() / ".claude" / "usage")
    sessions_dir = pathlib.Path(
        os.environ.get("CODEX_SESSIONS_DIR") or pathlib.Path.home() / ".codex" / "sessions")
    claude_left = {"5h": args.claude_5h_left, "weekly": args.claude_weekly_left}
    claude_resets = {"5h": args.claude_5h_resets, "weekly": args.claude_weekly_resets}
    source = "desktop app usage tool" if args.claude_source == "app" else "typed by user"
    readings = [*usage.claude_readings(usage_dir, now), *usage.codex_readings(sessions_dir, now)]
    for reading in readings:
        reading["source"] = "usage.py"
        window = reading["window"]
        if reading["tool"] == "claude" and claude_left[window] is not None:
            reading.update(left_percent=claude_left[window], captured_at=now,
                           source=source, unavailable=None)
            reset = claude_resets[window]
            if reset is not None:
                reading["resets_at"] = reset
                if reset <= now:
                    reading["unavailable"] = "reset time has passed"

        if reading["unavailable"] is None:
            age = (now - reading["captured_at"]) / 60
            if age < 0:
                reading["unavailable"] = "capture time is in the future"
            elif age > args.max_age:
                taken = usage.local_time(reading["captured_at"])[11:16]
                reading["unavailable"] = f"stale: taken {taken}, {int(age)} min ago"

        reading["current"] = reading["unavailable"] is None
        if not reading["current"]:
            reading["left_percent"] = None
    return readings


def project_root():
    """The git project that holds the current folder, or None outside a git project."""
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return pathlib.Path(top) if top else None


def log_info(path, tier):
    if path is None:
        return {"path": None, "rows": None, "unavailable": "not in a git project, pass --log"}
    if not path.is_file():
        return {"path": str(path), "rows": None, "unavailable": f"no project log at {path}"}
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            rows = sum((row.get("tier") or "").strip() == str(tier) for row in csv.DictReader(stream))
    except (OSError, ValueError, csv.Error):
        return {"path": str(path), "rows": None, "unavailable": f"log unreadable at {path}"}
    return {"path": str(path), "rows": rows, "unavailable": None}


def cost_samples(path, tier):
    samples = {(provider, window): [] for provider in PROVIDERS for window in usage.WINDOWS}
    if path is None:
        return samples
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                if (row.get("tier") or "").strip() != str(tier):
                    continue
                builder = row.get("builder") or ""
                provider = next((name for name in PROVIDERS if builder.startswith(name)), None)
                if provider is None:
                    continue
                for window in usage.WINDOWS:
                    value = (row.get(f"{provider}_{window}_pct") or "").strip()
                    if value.isascii() and value.isdecimal() and int(value) <= 100:
                        samples[provider, window].append(int(value))
    except (OSError, ValueError, csv.Error):
        return {}
    return samples


def estimated_cost(samples, min_samples):
    if len(samples) < min_samples:
        return None
    ordered = sorted(samples)
    # Use both middle positions to round an even sample's median up with integer arithmetic.
    return (ordered[(len(ordered) - 1) // 2] + ordered[len(ordered) // 2] + 1) // 2


def mode_problem(provider, model, unavailable, readings, costs):
    if model.lower() in unavailable:
        return "model unavailable"
    for window in usage.WINDOWS:
        reading = readings[provider, window]
        label = window_label(reading)
        left = reading["left_percent"]
        if left is None:
            return f"{label} reading unknown ({reading['unavailable']})"
        cost = costs.get(window)
        if cost is not None:
            left -= cost
            label += " after the task"
        if left <= THRESHOLD:
            return f"{label} has {left}% left ({THRESHOLD}% or less)"
    return None


def mode_choices(args):
    opus = ("claude", "Opus", "medium")
    astra = ("codex", "Astra", "medium")
    sol = ("codex", "Sol", "medium")
    sonnet = ("claude", "Sonnet", "medium")
    if args.role == "lead":
        return (opus, astra) if args.pick == "claude" else (astra, opus)
    if args.role == "reviewer":
        if args.builder_provider == "claude":
            return (astra, sol)
        return (opus,) if args.critical else (("claude", "Sonnet", "high"), opus)
    if args.role == "researcher" or (args.text and not args.critical):
        choices = (("codex", "Sol", "low"), ("claude", "Haiku", None))
    else:
        choices = (sol, sonnet)
    return choices[:1] if args.critical else choices


def mode_result(args, readings):
    choices = mode_choices(args)
    builder = args.role == "builder"
    tier = max(args.tier, 2) if args.critical else args.tier
    samples = cost_samples(args.log, tier) if builder else {}
    blocked = []
    for provider, model, effort in choices:
        costs = {}
        if builder:
            costs = {window: estimated_cost(samples.get((provider, window), []), args.min_samples)
                     for window in usage.WINDOWS}
        cost_note = " (cost unknown)" if None in costs.values() else ""
        problem = mode_problem(provider, model, args.unavailable, readings, costs)
        if problem:
            blocked.append(f"{model}: {problem}{cost_note}")
            continue
        if builder and args.critical:
            review_problem = mode_problem("claude", "Opus", args.unavailable, readings, {})
            if review_problem:
                blocked.append(f"Opus review: {review_problem}")
                break
        if builder and args.retry and effort is not None:
            effort = "high"
        pick = {"provider": provider, "model": model, "effort": effort}
        reason = f"{model} has room{cost_note}"
        if blocked:
            reason = f"Switch from {choices[0][1]} to {model}. {'. '.join(blocked)}. {reason}"
        return {"result": "auto", "reason": reason, "pick": pick}
    return {"result": "wait", "reason": ". ".join(blocked), "pick": None}


def build_options(args, readings):
    tier = max(args.tier, 2) if args.critical else args.tier
    models = (MODELS[2][1],) if args.critical else MODELS[tier]
    samples = cost_samples(args.log, tier)
    picks, options = {}, []
    for provider, model, effort in models:
        pick = {"provider": provider, "model": model, "effort": effort,
                # Opus and Astra need the user's approval only when either window would fall to the
                # threshold or below, or its reading or cost is unavailable (decision 2026-12-11).
                "premium": model in ("Opus", "Astra")}
        picks[provider] = pick
        option = dict(pick, cost={}, cost_samples={}, left_after={})
        for window in usage.WINDOWS:
            logged = samples.get((provider, window), [])
            cost = estimated_cost(logged, args.min_samples)
            left = readings[provider, window]["left_percent"]
            option["cost"][window] = cost
            option["cost_samples"][window] = len(logged)
            option["left_after"][window] = left - cost if left is not None and cost is not None else None
        options.append(option)
    return picks.get(args.pick), options


def missing_cost(count, min_samples):
    return f"cost unavailable ({count} of {min_samples} tasks logged)"


def auto_reason(option, five_hour, min_samples):
    if option is None:
        return "picked provider has no build option for a critical task"
    if option["cost"]["5h"] is None:
        return f"5-hour {missing_cost(option['cost_samples']['5h'], min_samples)}"
    if not five_hour["current"]:
        return f"5-hour reading unavailable ({five_hour['unavailable']})"
    left = option["left_after"]["5h"]
    if left <= THRESHOLD:
        return f"5-hour after the task: {left}% left ({THRESHOLD}% or less)"
    return None


def weekly_warning(option, weekly, min_samples):
    if option is None:
        return None
    if not weekly["current"]:
        return f"weekly reading unavailable ({weekly['unavailable']})"
    if option["cost"]["weekly"] is None:
        return f"weekly cost unavailable ({option['cost_samples']['weekly']} of {min_samples} tasks logged)"
    left = option["left_after"]["weekly"]
    if left <= THRESHOLD:
        return f"weekly after the task: {left}% left ({THRESHOLD}% or less)"
    return None


def option_label(option):
    effort = f" {option['effort']}" if option["effort"] is not None else ""
    return f"{option['provider']} {option['model']}{effort}"


def window_label(reading):
    return f"{PROVIDERS[reading['tool']]} {WINDOW_LABELS[reading['window']]}"


def reading_text(reading, now):
    if reading["current"]:
        status = f"{reading['left_percent']}% left now"
    else:
        status = f"reading unavailable ({reading['unavailable']})"
    age = "age unavailable"
    if reading["captured_at"] is not None and reading["captured_at"] <= now:
        age = f"{int((now - reading['captured_at']) / 60)} min ago"
    return f"{window_label(reading)}: {status}, source: {reading['source']}, {age}"


def print_card(result, min_samples, now):
    print("DECISION CARD")
    print(f"Reason: {result['reason']}")
    for warning in result["warnings"]:
        print(f"WARNING: {warning}")
    log = result["log"]
    if log["unavailable"]:
        print(f"Log: unavailable ({log['unavailable']})")
    else:
        print(f"Log: {log['path']}, {log['rows']} rows for this tier")
    for option in result["options"]:
        approval = (f" (needs your approval if either window has {THRESHOLD}% or less left)"
                    if option["premium"] else "")
        print(f"- {option_label(option)}{approval}")
        for window in usage.WINDOWS:
            cost, count = option["cost"][window], option["cost_samples"][window]
            estimate = (missing_cost(count, min_samples) if cost is None
                        else f"est. cost {cost}% (median of {count})")
            print(f"  {WINDOW_LABELS[window]}: {estimate}")
        for reading in result["readings"]:
            line = reading_text(reading, now)
            if reading["tool"] == option["provider"]:
                left = option["left_after"][reading["window"]]
                if left is not None:
                    line += f", {left}% left after the task"
            print(f"  {line}")
    print("Copilot month: reading unavailable (check /usage in the copilot CLI)")
    print("- Wait for reset")
    for reading in result["readings"]:
        reset = reading["resets_at"]
        when = usage.local_time(reset) if reset is not None else "unavailable"
        print(f"  {window_label(reading)}: {when}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tier", "--t", type=int, choices=range(4), required=True)
    parser.add_argument("--pick", choices=PROVIDERS, required=True)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--claude-5h-left", type=percent)
    parser.add_argument("--claude-weekly-left", type=percent)
    parser.add_argument("--claude-source", choices=("typed", "app"), default="typed")
    parser.add_argument("--claude-5h-resets", type=reset_time)
    parser.add_argument("--claude-weekly-resets", type=reset_time)
    parser.add_argument("--max-age", type=nonnegative_number, default=15, help="maximum age in minutes")
    parser.add_argument("--min-samples", type=positive_integer, default=3)
    parser.add_argument("--log", type=pathlib.Path,
                        help="task log (default: .workflow/log.csv of the git project you run it from)")
    parser.add_argument("--critical", action="store_true")
    parser.add_argument("--role", choices=("lead", "builder", "reviewer", "researcher"),
                        help="Full Self-Coding role (default: builder)")
    parser.add_argument("--builder-provider", choices=PROVIDERS, help="provider of the build under review")
    parser.add_argument("--text", action="store_true", help="route a small text edit")
    parser.add_argument("--retry", action="store_true", help="retry a documented failed build")
    parser.add_argument("--unavailable", action="append", default=[],
                        choices=("opus", "sonnet", "haiku", "astra", "sol"),
                        help="exclude an unavailable model (repeatable)")
    args = parser.parse_args()
    for window, reset, left in (("5h", args.claude_5h_resets, args.claude_5h_left),
                                ("weekly", args.claude_weekly_resets, args.claude_weekly_left)):
        if reset is not None and left is None:
            parser.error(f"--claude-{window}-resets requires --claude-{window}-left")

    root = project_root()
    try:
        enabled = root is not None and mode_enabled(root)
    except ModeError as exc:
        parser.error(str(exc))
    if not enabled and any((args.role, args.builder_provider, args.text, args.retry, args.unavailable)):
        parser.error("Full Self-Coding mode is off. Enable it to use the role routing options.")
    if args.role == "reviewer" and args.builder_provider is None:
        parser.error("--role reviewer requires --builder-provider")
    args.role = args.role or "builder"
    if args.log is None and root is not None:
        args.log = root / ".workflow" / "log.csv"
    now = time.time()
    readings = route_readings(args, now)
    by_window = {(reading["tool"], reading["window"]): reading for reading in readings}
    if enabled:
        result = mode_result(args, by_window)
        pick = result["pick"]
        if args.json:
            print(json.dumps(result))
        elif pick is None:
            print(f"WAIT: {result['reason']}")
        else:
            default = " (default effort)" if pick["effort"] is None else ""
            print(f"AUTO: {option_label(pick)}{default}. {result['reason']}")
        return 3 if pick is None else 0
    pick, options = build_options(args, by_window)
    picked = next((option for option in options if option["provider"] == args.pick), None)
    five_hour = by_window[args.pick, "5h"]
    reason = auto_reason(picked, five_hour, args.min_samples)
    warning = weekly_warning(picked, by_window[args.pick, "weekly"], args.min_samples)
    if reason is None and warning and picked["premium"]:
        reason, warning = f"{option_label(picked)} needs your approval: {warning}", None
    result = {"result": "auto" if reason is None else "card", "reason": reason,
              "pick": pick, "options": options, "readings": readings,
              "warnings": [warning] if warning else [],
              "log": log_info(args.log, max(args.tier, 2) if args.critical else args.tier)}
    if args.json:
        print(json.dumps(result))
    elif reason is not None:
        print_card(result, args.min_samples, now)
    else:
        provider = PROVIDERS[args.pick]
        line = (f"AUTO: {option_label(picked)}, est. cost 5h {picked['cost']['5h']}% "
                f"(median of {picked['cost_samples']['5h']}), {provider} 5h "
                f"{five_hour['left_percent']}% -> {picked['left_after']['5h']}% left")
        if warning:
            line += f" WARNING: {warning}"
        print(line)


if __name__ == "__main__":
    sys.exit(main())
