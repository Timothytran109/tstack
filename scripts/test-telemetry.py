#!/usr/bin/env python3
"""Exercise telemetry with synthetic provider results and run logs."""
import csv
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
import telemetry

SCRIPT = pathlib.Path(telemetry.__file__).resolve()
HEADER = (
    "date,task_id,role,agent,attempt,minutes,tokens,result,started_at,ended_at,seconds,"
    "provider,model,effort,session_id,input_tokens,cached_input_tokens,cache_write_tokens,"
    "output_tokens,reasoning_tokens,token_source"
)
TOKEN_COLUMNS = HEADER.split(",")[-6:-1]
UNAVAILABLE = "unavailable"
START = "2026-12-10T03:30:00Z"
END = "2026-12-10T03:31:00Z"


# Run in a child process as if on Windows: no fcntl, a fake msvcrt that reports "busy" twice.
WINDOWS_PROBE = """
import argparse, csv, datetime, errno, importlib.util, io, json, os, pathlib, re
import subprocess, sys, tempfile, types
sys.dont_write_bytecode = True
calls = []
busy = [2]
fake = types.ModuleType("msvcrt")
fake.LK_UNLCK, fake.LK_LOCK, fake.LK_NBLCK = 0, 1, 2
def locking(fd, mode, nbytes):
    calls.append([mode, os.lseek(fd, 0, os.SEEK_CUR), nbytes])
    if mode == fake.LK_LOCK and busy[0]:
        busy[0] -= 1
        raise OSError(getattr(errno, "EDEADLOCK", errno.EDEADLK), "locked")
fake.locking = locking
sys.modules["msvcrt"] = fake
sys.modules["fcntl"] = None
sys.platform = "win32"
scripts = pathlib.Path(sys.argv[1])
sys.path.insert(0, str(scripts))
import telemetry
telemetry.append_run(pathlib.Path(sys.argv[2]), {"task_id": "T-1"})
spec = importlib.util.spec_from_file_location("agent_run", scripts / "agent-run.py")
spec.loader.exec_module(importlib.util.module_from_spec(spec))
print(json.dumps(calls))
"""

# Run in a child process: append many rows at once.
APPEND_PROBE = """
import pathlib, sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import telemetry
for number in range(int(sys.argv[4])):
    telemetry.append_run(pathlib.Path(sys.argv[2]), {"task_id": sys.argv[3] + "-" + str(number), "session_id": "x" * 400})
"""


class Telemetry(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.home = self.root / "home"
        self.sessions = self.home / ".codex" / "sessions"
        self.runs = self.root / "runs.csv"
        self.runs.write_text(HEADER + "\n", encoding="utf-8")

    def event(self, kind, **payload):
        return {"type": kind, "timestamp": START, "payload": payload}

    def meta(self, session):
        return self.event("session_meta", id=session, cwd="/fixture/project", cli_version="1.2.3",
                          timestamp="2026-12-09T19:29:00.457-08:00")

    def token_event(self, **counts):
        return self.event("event_msg", type="token_count", info={"total_token_usage": counts})

    def rollout(self, name, *events):
        path = self.sessions / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\n".join(
            event if isinstance(event, bytes) else json.dumps(event).encode("utf-8")
            for event in events
        ) + b"\n")
        return path

    def run_script(self, *args, status=0, sessions_dir=None):
        env = dict(os.environ, HOME=str(self.home))
        env.pop("CODEX_SESSIONS_DIR", None)
        if sessions_dir is not None:
            env["CODEX_SESSIONS_DIR"] = str(sessions_dir)
        result = subprocess.run([sys.executable, str(SCRIPT), *args], env=env,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        if status == 0:
            self.assertEqual(result.stderr, "")
        return result

    def record(self, provider, *args, started="2026-12-09T19:30:00.8-08:00",
               ended="2026-12-10T03:31:01.2Z", status=0, role="builder"):
        return self.run_script(
            "record-run", "--runs", str(self.runs), "--task", "T-16", "--role", role,
            "--provider", provider, "--model", "requested-model", "--effort", "medium",
            "--attempt", "2", "--started", started, "--ended", ended, "--result", "done",
            *args, status=status,
        )

    def read_runs(self):
        with self.runs.open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, HEADER.split(","))
            return list(reader)

    def test_codex_uses_requested_metadata_and_last_cumulative_event(self):
        self.rollout("requested.jsonl", self.meta("different"),
                     self.token_event(input_tokens=999))
        path = self.rollout(
            "2026/12/other-name.jsonl", b"{broken", b"\xff", self.meta("requested"),
            self.token_event(input_tokens=2, cache_write_input_tokens=8, total_tokens=4),
            self.event("turn_context", model="first-model"),
            self.event("turn_context", model="last-turn-model"),
            self.event("token_usage_record", model="later-record-model"),
            self.token_event(input_tokens=10, cached_input_tokens=3, output_tokens=5,
                             reasoning_output_tokens=0, total_tokens=15),
            self.event("event_msg", type="token_count"),
            self.event("event_msg", type="token_count", info={"total_token_usage": []}),
            self.event("other", type="token_count", info={"total_token_usage": {"total_tokens": 99}}),
            b'{"type":',
        )
        before = path.read_bytes()
        result = telemetry.codex_session(self.sessions, "requested")
        self.assertEqual(result, {
            "session_id": "requested", "cwd": "/fixture/project", "model": "last-turn-model",
            "cli_version": "1.2.3", "started_at": "2026-12-10T03:29:00Z",
            "input_tokens": 10, "cached_input_tokens": 3, "cache_write_tokens": UNAVAILABLE,
            "output_tokens": 5, "reasoning_tokens": 0, "tokens": 15, "token_source": "codex-rollout",
        })
        for args, directory in (
            ((), None),
            ((), self.sessions),
            (("--sessions-dir", str(self.sessions)), self.root / "missing"),
        ):
            output = self.run_script("codex-session", "--session", "requested", *args,
                                     sessions_dir=directory)
            self.assertEqual(json.loads(output.stdout), result)
        self.assertEqual(path.read_bytes(), before)

    def test_codex_missing_session_or_usable_token_events(self):
        self.rollout(
            "present.jsonl", self.event("session_meta", id="present"),
            self.event("token_usage_record", model="old-record"),
            self.event("token_usage_record", model="fallback-model"),
            self.event("event_msg", type="token_count"),
            self.token_event(input_tokens=True, cached_input_tokens=-1, output_tokens="9"),
        )
        for directory, session in ((self.sessions, "present"), (self.sessions, "absent"),
                                   (self.root / "missing", "present")):
            with self.subTest(directory=directory.name, session=session):
                result = telemetry.codex_session(directory, session)
                self.assertEqual(result["session_id"], session)
                self.assertTrue(result["reason"])
                self.assertTrue(all(result[key] == UNAVAILABLE for key in TOKEN_COLUMNS))
                self.assertEqual((result["tokens"], result["token_source"]), (UNAVAILABLE,) * 2)
        present = telemetry.codex_session(self.sessions, "present")
        self.assertEqual(present["model"], "fallback-model")
        self.assertEqual(present["started_at"], START)

    def test_codex_checks_only_first_session_meta_for_skipping(self):
        path = self.rollout("mixed.jsonl", self.meta("different"), self.meta("requested"),
                            self.token_event(total_tokens=999))
        missing = telemetry.codex_session(self.sessions, "requested")
        self.assertEqual(missing["reason"], "Codex session not found")

        for initial_events in ((), (self.event("session_meta"), self.meta("different"))):
            with self.subTest(initial_events=initial_events):
                self.rollout(path.name, *initial_events, self.meta("requested"),
                             self.token_event(total_tokens=12), self.meta("different"),
                             self.token_event(total_tokens=18))
                result = telemetry.codex_session(self.sessions, "requested")
                self.assertEqual(result["tokens"], 18)

    def test_claude_counts_and_model(self):
        full = {
            "session_id": "claude-session", "modelUsage": {"one-model": {}},
            "usage": {"input_tokens": 10, "cache_read_input_tokens": 0,
                      "cache_creation_input_tokens": 3, "output_tokens": 5},
        }
        self.assertEqual(telemetry.claude_result(full), {
            "session_id": "claude-session", "model": "one-model", "input_tokens": 10,
            "cached_input_tokens": 0, "cache_write_tokens": 3, "output_tokens": 5,
            "reasoning_tokens": UNAVAILABLE, "tokens": 18, "token_source": "claude-json",
        })
        partial = telemetry.claude_result({
            "usage": {"input_tokens": 10, "output_tokens": 5},
            "modelUsage": {"one-model": {}, "another-model": {}},
        })
        for key in ("session_id", "model", "cached_input_tokens", "cache_write_tokens",
                    "reasoning_tokens", "tokens"):
            self.assertEqual(partial[key], UNAVAILABLE)
        self.assertEqual((partial["input_tokens"], partial["output_tokens"]), (10, 5))
        self.assertEqual(partial["token_source"], "claude-json")
        self.assertTrue(all(value == UNAVAILABLE for value in telemetry.claude_result({}).values()))
        thinking = dict(full, usage=dict(full["usage"], output_tokens_details={"thinking_tokens": 62}))
        self.assertEqual(telemetry.claude_result(thinking)["reasoning_tokens"], 62)
        self.assertEqual(telemetry.claude_result(thinking)["tokens"], 18)

    def test_record_run_maps_providers(self):
        self.rollout("codex.jsonl", self.meta("codex-session"),
                     self.token_event(input_tokens=20, cached_input_tokens=10, total_tokens=22))
        claude = self.root / "claude.json"
        claude.write_text(json.dumps({
            "session_id": "claude-session", "modelUsage": {"observed-model": {}},
            "usage": {"input_tokens": 2, "cache_read_input_tokens": 3,
                      "cache_creation_input_tokens": 4, "output_tokens": 5},
        }), encoding="utf-8")
        self.record("codex", "--session", "codex-session", "--codex-sessions-dir", str(self.sessions))
        self.record("claude", "--claude-json", str(claude))
        self.record("copilot", started=UNAVAILABLE)

        codex, claude_row, copilot = self.read_runs()
        self.assertEqual(codex, dict(zip(HEADER.split(","), (
            "2026-12-10", "T-16", "builder", "codex", "2", "1", "22", "done",
            START, "2026-12-10T03:31:01Z", "61", "codex", "requested-model", "medium",
            "codex-session", "20", "10", UNAVAILABLE, UNAVAILABLE, UNAVAILABLE, "codex-rollout",
        ))))
        self.assertEqual((claude_row["session_id"], claude_row["model"], claude_row["tokens"],
                          claude_row["token_source"]),
                         ("claude-session", "requested-model", "14", "claude-json"))
        for key in ("date", "started_at", "seconds", "minutes", "session_id", "tokens",
                    "token_source", *TOKEN_COLUMNS):
            self.assertEqual(copilot[key], UNAVAILABLE)

    def test_record_run_accepts_researcher_and_verifier(self):
        for role in ("researcher", "verifier"):
            self.record("codex", role=role)
        self.assertEqual([row["role"] for row in self.read_runs()], ["researcher", "verifier"])

    def test_record_run_total_only_tokens(self):
        self.record("claude", "--total-tokens", "74224", "--token-source", "claude-agent-total")
        row, = self.read_runs()
        self.assertEqual((row["tokens"], row["token_source"]), ("74224", "claude-agent-total"))
        for key in TOKEN_COLUMNS:
            self.assertEqual(row[key], UNAVAILABLE)

    def test_record_run_total_only_tokens_refusals(self):
        claude = self.root / "claude.json"
        claude.write_text("{}", encoding="utf-8")
        before = self.runs.read_bytes()
        for args in (("--total-tokens", "5"), ("--token-source", "claude-agent-total"),
                     ("--total-tokens", "5", "--token-source", "x", "--claude-json", str(claude)),
                     ("--total-tokens", "-1", "--token-source", "x"),
                     ("--total-tokens", "1.5", "--token-source", "x"),
                     ("--total-tokens", "5", "--token-source="),
                     ("--total-tokens", "5", "--token-source", "x", "--claude-json=")):
            with self.subTest(args=args):
                self.record("claude", *args, status=2)
        self.record("codex", "--session", "s", "--total-tokens", "5", "--token-source", "x", status=2)
        self.assertEqual(self.runs.read_bytes(), before)

    def test_record_run_uses_written_timestamps_for_duration(self):
        self.record("copilot", ended="2026-12-10T03:31:00.2Z")
        row, = self.read_runs()
        self.assertEqual((row["started_at"], row["ended_at"]), (START, END))
        self.assertEqual((row["seconds"], row["minutes"]), ("60", "1"))

    def test_record_run_leaves_reversed_duration_unavailable(self):
        self.record("copilot", ended="2026-12-10T03:30:00.2Z")
        self.record("copilot", ended="2026-12-10T03:29:59Z")
        same_second, earlier_second = self.read_runs()
        for row, ended in ((same_second, START), (earlier_second, "2026-12-10T03:29:59Z")):
            with self.subTest(ended=ended):
                self.assertEqual((row["started_at"], row["ended_at"]), (START, ended))
                self.assertEqual((row["seconds"], row["minutes"]), (UNAVAILABLE, UNAVAILABLE))

    def test_append_refuses_wrong_header_and_delimiters(self):
        original = self.runs.read_bytes()
        for value in ("has,comma", "has\nnewline", "has\rreturn"):
            with self.subTest(value=value):
                with self.assertRaisesRegex(ValueError, "commas or newlines"):
                    telemetry.append_run(self.runs, {"task_id": value})
                self.assertEqual(self.runs.read_bytes(), original)

        for header in ("", ",".join(HEADER.split(",")[:8]) + "\n"):
            self.runs.write_text(header, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"install\.sh update"):
                telemetry.append_run(self.runs, {"task_id": "T-16"})
            self.assertEqual(self.runs.read_text(encoding="utf-8"), header)
        result = self.record("copilot", status=2)
        self.assertIn("install.sh update", result.stderr)
        missing = self.root / "absent.csv"
        with self.assertRaisesRegex(ValueError, r"install\.sh update"):
            telemetry.append_run(missing, {"task_id": "T-16"})
        self.assertFalse(missing.exists())

    def test_append_preserves_values_and_adds_missing_line_break(self):
        self.runs.write_text(HEADER, encoding="utf-8")
        telemetry.append_run(self.runs, {"result": 'review "done"', "effort": "", "tokens": 0})
        row, = self.read_runs()
        self.assertEqual(row["result"], 'review "done"')
        self.assertEqual(row["tokens"], "0")
        self.assertEqual((row["seconds"], row["effort"]), (UNAVAILABLE, UNAVAILABLE))

    def test_summary_sums_agent_seconds_and_preserves_missing_data(self):
        lead = {"task_id": "T-16", "role": "lead", "started_at": START, "ended_at": END,
                "seconds": 60}
        telemetry.append_run(self.runs, lead)
        for seconds in (40, 45):
            telemetry.append_run(self.runs, {**lead, "role": "builder", "seconds": seconds})
        telemetry.append_run(self.runs, {"task_id": "T-other", "role": "builder", "seconds": 7})
        result = {"started_at": START, "ended_at": END, "elapsed_seconds": 60, "agent_seconds": 85}
        self.assertEqual(telemetry.task_summary(self.runs, "T-16"), result)
        output = self.run_script("task-summary", "--runs", str(self.runs), "--task", "T-16")
        self.assertEqual(json.loads(output.stdout), result)
        unavailable = dict.fromkeys(result, UNAVAILABLE)
        self.assertEqual(telemetry.task_summary(self.runs, "absent"), unavailable)
        self.assertEqual(telemetry.task_summary(self.root / "absent.csv", "T-16"), unavailable)
        self.assertEqual(telemetry.task_summary(self.runs, "T-other"),
                         {**unavailable, "agent_seconds": 7})

        # A column migration can leave old measurements blank.
        with self.runs.open("a", encoding="utf-8", newline="") as stream:
            csv.DictWriter(stream, fieldnames=HEADER.split(",")).writerow({
                "task_id": "T-16", "role": "reviewer",
            })
        self.assertEqual(telemetry.task_summary(self.runs, "T-16"),
                         {**result, "agent_seconds": UNAVAILABLE})

    def test_summary_leaves_agent_seconds_unavailable_for_lead_only_task(self):
        telemetry.append_run(self.runs, {
            "task_id": "T-16", "role": "lead", "started_at": START, "ended_at": END, "seconds": 60,
        })
        telemetry.append_run(self.runs, {"task_id": "T-other", "role": "builder", "seconds": 7})
        self.assertEqual(telemetry.task_summary(self.runs, "T-16"), {
            "started_at": START, "ended_at": END, "elapsed_seconds": 60, "agent_seconds": UNAVAILABLE,
        })

    def test_windows_uses_msvcrt_without_fcntl(self):
        self.runs.write_text(HEADER, encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-I", "-c", WINDOWS_PROBE, str(SCRIPT.parent), str(self.runs)],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        lock, unlock = 1, 0
        offset = telemetry.LOCK_OFFSET
        self.assertEqual(json.loads(result.stdout), [[lock, offset, 1]] * 3 + [[unlock, offset, 1]])
        row, = self.read_runs()
        self.assertEqual(row["task_id"], "T-1")

    def test_simultaneous_appends_keep_every_row_whole(self):
        self.runs.write_text(HEADER, encoding="utf-8")
        writers = [
            subprocess.Popen(
                [sys.executable, "-I", "-c", APPEND_PROBE, str(SCRIPT.parent), str(self.runs), name, "25"],
                stderr=subprocess.PIPE, text=True,
            )
            for name in ("a", "b", "c", "d")
        ]
        for writer in writers:
            _, error = writer.communicate()
            self.assertEqual(writer.returncode, 0, error)
        rows = self.read_runs()
        self.assertEqual(len(rows), 100)
        self.assertEqual(len({row["task_id"] for row in rows}), 100)
        self.assertTrue(all(row["session_id"] == "x" * 400 for row in rows))

    def test_loading_test_suite_does_not_write_bytecode(self):
        test_script = pathlib.Path(__file__)
        for source in (test_script, SCRIPT):
            (self.root / source.name).write_bytes(source.read_bytes())
        result = subprocess.run(
            [sys.executable, "-E", "-c", "import runpy, sys; sys.dont_write_bytecode = False; "
             "runpy.run_path('test-telemetry.py')"],
            cwd=self.root, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((self.root / "__pycache__").exists())


if __name__ == "__main__":
    unittest.main()
