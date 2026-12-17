#!/usr/bin/env python3
"""Read agent telemetry and record run timing."""
import argparse
import contextlib
import csv
import datetime
import errno
import io
import json
import os
import pathlib
import re
import sys

if sys.platform == "win32":
    import msvcrt
else:
    import fcntl

# Windows locks a byte range, and a locked range cannot be read by other programs. Lock one byte
# far past the end of the file: it does not exist, so nothing that reads the file is blocked.
LOCK_OFFSET = 2**30


@contextlib.contextmanager
def exclusive_lock(stream):
    """Hold an exclusive lock on an open file until the block ends. Waits for other holders."""
    if sys.platform != "win32":
        fcntl.flock(stream, fcntl.LOCK_EX)  # released when the file closes
        yield
        return
    fd = stream.fileno()
    position = os.lseek(fd, 0, os.SEEK_CUR)
    os.lseek(fd, LOCK_OFFSET, os.SEEK_SET)
    try:
        while True:
            try:
                msvcrt.locking(fd, msvcrt.LK_LOCK, 1)  # tries for about 10 seconds, then raises
                break
            except OSError as error:
                if error.errno != getattr(errno, "EDEADLOCK", errno.EDEADLK):
                    raise
    finally:
        os.lseek(fd, position, os.SEEK_SET)
    try:
        yield
    finally:
        stream.flush()
        position = os.lseek(fd, 0, os.SEEK_CUR)
        os.lseek(fd, LOCK_OFFSET, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        finally:
            os.lseek(fd, position, os.SEEK_SET)

UNAVAILABLE = "unavailable"
RUN_COLUMNS = (
    "date", "task_id", "role", "agent", "attempt", "minutes", "tokens", "result",
    "started_at", "ended_at", "seconds", "provider", "model", "effort", "session_id",
    "input_tokens", "cached_input_tokens", "cache_write_tokens", "output_tokens",
    "reasoning_tokens", "token_source",
)
RUN_HEADER = ",".join(RUN_COLUMNS).encode("ascii")
HEADER_ERROR = "runs.csv header does not match; run install.sh update"
CODEX_TOKENS = {
    "input_tokens": "input_tokens",
    "cached_input_tokens": "cached_input_tokens",
    "cache_write_tokens": "cache_write_input_tokens",
    "output_tokens": "output_tokens",
    "reasoning_tokens": "reasoning_output_tokens",
    "tokens": "total_tokens",
}
CLAUDE_TOKENS = {
    "input_tokens": "input_tokens",
    "cached_input_tokens": "cache_read_input_tokens",
    "cache_write_tokens": "cache_creation_input_tokens",
    "output_tokens": "output_tokens",
}


def fields(value):
    return value if isinstance(value, dict) else {}


def text_value(value):
    return value if isinstance(value, str) and value else UNAVAILABLE


def token_counts(usage, mapping):
    result = {}
    for column, key in mapping.items():
        value = usage.get(key)
        result[column] = value if type(value) is int and value >= 0 else UNAVAILABLE
    return result


def parse_time(value):
    if not isinstance(value, str):
        return None
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    try:
        try:
            timestamp = datetime.datetime.fromisoformat(value)
        except ValueError:
            # Python 3.9 accepts only three or six fractional digits in fromisoformat.
            timestamp = datetime.datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f%z")
        if timestamp.tzinfo is not None:
            return timestamp.astimezone(datetime.timezone.utc)
    except (ValueError, OverflowError):
        return None


def format_time(timestamp):
    if timestamp is None:
        return UNAVAILABLE
    return timestamp.isoformat(timespec="seconds").replace("+00:00", "Z")


def codex_session(sessions_dir, session_id):
    """Return telemetry from the rollout with the requested session metadata."""
    result = {
        "session_id": session_id, "cwd": UNAVAILABLE, "model": UNAVAILABLE,
        "cli_version": UNAVAILABLE, "started_at": UNAVAILABLE,
        **token_counts({}, CODEX_TOKENS), "token_source": UNAVAILABLE,
        "reason": "Codex session not found",
    }
    try:
        for path in pathlib.Path(sessions_dir).rglob("*.jsonl"):
            metadata = None
            first_meta = True
            turn_model = record_model = UNAVAILABLE
            usage = {}
            try:
                with path.open("rb") as stream:
                    for line in stream:
                        try:
                            event = fields(json.loads(line))
                        except (ValueError, RecursionError):
                            continue
                        payload = fields(event.get("payload"))
                        event_type = event.get("type")
                        if event_type == "session_meta":
                            event_session_id = payload.get("id")
                            if event_session_id == session_id:
                                started = (parse_time(payload.get("timestamp"))
                                           or parse_time(event.get("timestamp")))
                                metadata = {
                                    "cwd": text_value(payload.get("cwd")),
                                    "cli_version": text_value(payload.get("cli_version")),
                                    "started_at": format_time(started),
                                }
                            elif first_meta and isinstance(event_session_id, str):
                                break
                            first_meta = False
                        elif event_type in ("turn_context", "token_usage_record"):
                            model = text_value(payload.get("model"))
                            if model != UNAVAILABLE:
                                if event_type == "turn_context":
                                    turn_model = model
                                else:
                                    record_model = model
                        elif event_type == "event_msg" and payload.get("type") == "token_count":
                            total = fields(payload.get("info")).get("total_token_usage")
                            if isinstance(total, dict):
                                usage = total
            except OSError:
                continue
            if metadata is not None:
                counts = token_counts(usage, CODEX_TOKENS)
                result.update(metadata, **counts)
                result["model"] = turn_model if turn_model != UNAVAILABLE else record_model
                if any(value != UNAVAILABLE for value in counts.values()):
                    result["token_source"] = "codex-rollout"
                    del result["reason"]
                else:
                    result["reason"] = "no usable Codex token event"
                return result
    except OSError:
        pass
    return result


def claude_result(obj):
    """Map a Claude JSON result to the runs.csv token fields."""
    obj = fields(obj)
    counts = token_counts(fields(obj.get("usage")), CLAUDE_TOKENS)
    models = fields(obj.get("modelUsage"))
    source = "claude-json" if any(value != UNAVAILABLE for value in counts.values()) else UNAVAILABLE
    total = sum(counts.values()) if all(value != UNAVAILABLE for value in counts.values()) else UNAVAILABLE
    # Claude Code reports thinking tokens as usage.output_tokens_details.thinking_tokens (seen in 2.1.x).
    thinking = token_counts(fields(fields(obj.get("usage")).get("output_tokens_details")),
                            {"reasoning_tokens": "thinking_tokens"})["reasoning_tokens"]
    return {
        "session_id": text_value(obj.get("session_id")),
        "model": text_value(next(iter(models))) if len(models) == 1 else UNAVAILABLE,
        **counts, "reasoning_tokens": thinking, "tokens": total, "token_source": source,
    }


def append_run(path, row):
    """Append a row to a runs.csv file with the current header."""
    values = []
    for column in RUN_COLUMNS:
        value = row.get(column)
        values.append(UNAVAILABLE if value in (None, "") else str(value))
    if any("," in value or "\n" in value or "\r" in value for value in values):
        raise ValueError("runs.csv values cannot contain commas or newlines")
    line = io.StringIO()
    csv.writer(line, lineterminator="\n").writerow(values)
    data = line.getvalue().encode("utf-8")
    try:
        with open(path, "r+b") as stream, exclusive_lock(stream):
            if stream.readline().rstrip(b"\r\n") != RUN_HEADER:
                raise ValueError(HEADER_ERROR)
            stream.seek(-1, os.SEEK_END)
            if stream.read(1) not in (b"\n", b"\r"):
                data = b"\n" + data
            stream.write(data)
    except FileNotFoundError:
        raise ValueError(HEADER_ERROR) from None


def recorded_seconds(row):
    try:
        return int(row.get("seconds"))
    except (TypeError, ValueError):
        return UNAVAILABLE


def task_summary(runs_path, task_id):
    """Return lead timing and the sum of the task's non-lead runs."""
    summary = dict.fromkeys(("started_at", "ended_at", "elapsed_seconds", "agent_seconds"), UNAVAILABLE)
    found_agent = False
    agent_seconds = 0
    try:
        with open(runs_path, encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                if row.get("task_id") != task_id:
                    continue
                seconds = recorded_seconds(row)
                if row.get("role") == "lead":
                    summary.update(started_at=text_value(row.get("started_at")),
                                   ended_at=text_value(row.get("ended_at")),
                                   elapsed_seconds=seconds)
                    continue
                found_agent = True
                if seconds == UNAVAILABLE:
                    agent_seconds = UNAVAILABLE
                elif agent_seconds != UNAVAILABLE:
                    agent_seconds += seconds
    except FileNotFoundError:
        return summary
    if found_agent:
        summary["agent_seconds"] = agent_seconds
    return summary


def default_sessions_dir():
    return os.environ.get("CODEX_SESSIONS_DIR") or pathlib.Path.home() / ".codex" / "sessions"


def record_run(args):
    started = parse_time(args.started)
    ended = parse_time(args.ended)
    for value, timestamp in ((args.started, started), (args.ended, ended)):
        if value != UNAVAILABLE and timestamp is None:
            raise ValueError("run times must be ISO 8601 with a UTC offset, or unavailable")
    seconds = minutes = UNAVAILABLE
    if started is not None and ended is not None and ended >= started:
        whole_started = started.replace(microsecond=0)
        whole_ended = ended.replace(microsecond=0)
        seconds = (whole_ended - whole_started) // datetime.timedelta(seconds=1)
        minutes = seconds // 60

    telemetry = {}
    if (args.total_tokens is None) != (args.token_source is None):
        raise ValueError("--total-tokens and --token-source go together")
    if args.total_tokens is not None:
        if not args.token_source.strip():
            raise ValueError("--token-source must name where the total came from")
        if (args.claude_json is not None or args.codex_sessions_dir is not None
                or (args.provider == "codex" and args.session)):
            raise ValueError("--total-tokens cannot be combined with a Codex session or Claude result lookup")
        if not re.fullmatch(r"[0-9]+", args.total_tokens):
            raise ValueError("--total-tokens must be a whole number of at least 0")
        telemetry = {**dict.fromkeys(("input_tokens", "cached_input_tokens", "cache_write_tokens",
                                      "output_tokens", "reasoning_tokens"), UNAVAILABLE),
                     "tokens": int(args.total_tokens), "token_source": args.token_source}
    elif args.provider == "codex" and args.session:
        telemetry = codex_session(args.codex_sessions_dir or default_sessions_dir(), args.session)
    elif args.provider == "claude" and args.claude_json:
        try:
            with open(args.claude_json, "rb") as stream:
                telemetry = claude_result(json.load(stream))
        except (ValueError, RecursionError):
            raise ValueError("Claude result file contains invalid JSON") from None

    row = {
        **telemetry, "date": started.date().isoformat() if started is not None else UNAVAILABLE,
        "task_id": args.task, "role": args.role, "agent": args.provider, "attempt": args.attempt,
        "minutes": minutes, "result": args.result, "started_at": format_time(started),
        "ended_at": format_time(ended), "seconds": seconds, "provider": args.provider,
        "model": args.model, "effort": args.effort,
        "session_id": args.session or telemetry.get("session_id", UNAVAILABLE),
    }
    append_run(args.runs, row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    codex = commands.add_parser("codex-session")
    codex.add_argument("--session", required=True)
    codex.add_argument("--sessions-dir")

    record = commands.add_parser("record-run")
    for option in ("runs", "task", "model", "effort", "started", "ended", "result"):
        record.add_argument("--" + option, required=True)
    record.add_argument("--role", required=True,
                        choices=("lead", "builder", "reviewer", "rescuer", "estimator", "explainer",
                                 "researcher", "verifier"))
    record.add_argument("--provider", required=True, choices=("codex", "claude", "copilot"))
    record.add_argument("--attempt", required=True, type=int)
    record.add_argument("--session")
    source = record.add_mutually_exclusive_group()
    source.add_argument("--codex-sessions-dir")
    source.add_argument("--claude-json")
    record.add_argument("--total-tokens", help="a tool's single reported token total (no categories)")
    record.add_argument("--token-source", help="with --total-tokens: where the total came from, e.g. claude-agent-total")

    summary = commands.add_parser("task-summary")
    summary.add_argument("--runs", required=True)
    summary.add_argument("--task", required=True)

    args = parser.parse_args()
    try:
        if args.command == "codex-session":
            result = codex_session(args.sessions_dir or default_sessions_dir(), args.session)
        elif args.command == "record-run":
            record_run(args)
            return
        else:
            result = task_summary(args.runs, args.task)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
