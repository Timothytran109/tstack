#!/usr/bin/env python3
"""Exercise usage.py only against temporary, made-up usage data."""
import datetime
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = pathlib.Path(__file__).resolve().with_name("usage.py")
READINGS = (("claude", "5h"), ("claude", "weekly"), ("codex", "5h"), ("codex", "weekly"))
OLDER = "2026-01-01T23:59:59Z"
NEWER = "2026-01-01T23:00:00.125-02:00"


class UsageReader(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = pathlib.Path(temp.name)
        self.home = root / "home"
        self.home.mkdir()
        self.usage = root / "usage"
        self.usage.mkdir()
        self.claude_file = self.usage / "claude-limits.json"
        self.sessions = root / "sessions"
        self.now = int(time.time())
        self.reset = self.now + 3600

    def run_script(self, *args):
        env = dict(os.environ, HOME=str(self.home), USAGE_DIR=str(self.usage),
                   CODEX_SESSIONS_DIR=str(self.sessions))
        result = subprocess.run([sys.executable, str(SCRIPT), *args], env=env,
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stderr, "")
        return result.stdout

    def readings(self):
        result = json.loads(self.run_script("--json"))
        self.assertEqual([(entry["tool"], entry["window"]) for entry in result], list(READINGS))
        for entry in result:
            self.assertEqual(set(entry), {
                "tool", "window", "left_percent", "resets_at", "captured_at", "unavailable",
            })
            if entry["unavailable"] is not None:
                self.assertTrue(entry["unavailable"])
                for key in ("left_percent", "resets_at", "captured_at"):
                    self.assertIsNone(entry[key])
        return result

    def claude_window(self, used=22, reset=None):
        return {"used_percentage": used, "resets_at": self.reset if reset is None else reset,
                "captured_at": self.now}

    def codex_window(self, minutes, used, reset=None):
        return {"window_minutes": minutes, "used_percent": used,
                "resets_at": self.reset if reset is None else reset}

    def event(self, timestamp=OLDER, limit_id="codex", **windows):
        return {"timestamp": timestamp, "payload": {
            "type": "token_count", "rate_limits": {"limit_id": limit_id, **windows},
            "unrelated": "synthetic-private-prompt /made-up/project/secret.py",
        }}

    def session(self, name, *lines):
        path = self.sessions / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"\n".join(
            line if isinstance(line, bytes) else json.dumps(line).encode("utf-8") for line in lines
        ) + b"\n")
        return path

    def test_good_data_and_local_text(self):
        self.claude_file.write_text(json.dumps({
            "five_hour": self.claude_window(), "seven_day": self.claude_window(30.6),
        }), encoding="utf-8")
        path = self.session("2026/01/session.jsonl", self.event(
            primary=self.codex_window(10080, 96), secondary=self.codex_window(300, 10),
        ))
        before = path.read_bytes()
        codex_capture = datetime.datetime.fromisoformat("2026-01-01T23:59:59+00:00").timestamp()
        readings = self.readings()
        self.assertEqual([entry["left_percent"] for entry in readings], [78, 69, 90, 4])
        self.assertEqual([entry["captured_at"] for entry in readings],
                         [self.now, self.now, codex_capture, codex_capture])
        self.assertTrue(all(entry["unavailable"] is None for entry in readings))
        self.assertTrue(all(entry["resets_at"] == self.reset for entry in readings))

        def local(epoch):
            return datetime.datetime.fromtimestamp(epoch, datetime.timezone.utc).astimezone().isoformat(
                timespec="seconds")

        labels = ("Claude 5-hour", "Claude weekly", "Codex 5-hour", "Codex weekly")
        expected = [
            f"{label}: {entry['left_percent']}% left, resets {local(self.reset)}, "
            f"read {local(entry['captured_at'])}" for label, entry in zip(labels, readings)
        ]
        self.assertEqual(self.run_script().splitlines(),
                         expected + ["Copilot: check /usage in the copilot CLI"])
        self.assertEqual(path.read_bytes(), before)

    def test_missing_sources(self):
        readings = self.readings()
        self.assertEqual([entry["unavailable"] for entry in readings],
                         ["Claude usage file missing"] * 2 + ["no valid Codex rate limit event"] * 2)
        self.assertEqual(self.run_script().count("reading unavailable"), 4)

    def test_damaged_file_and_lines(self):
        self.claude_file.write_bytes(b"{broken synthetic-private-prompt")
        self.session("broken.jsonl", b"{broken", b"\xff", [], self.event("bad timestamp"))
        self.session("good.jsonl", b"{partial", self.event(primary=self.codex_window(300, 5)))
        readings = self.readings()
        self.assertTrue(all("damaged" in entry["unavailable"] for entry in readings[:2]))
        self.assertEqual(readings[2]["left_percent"], 95)
        self.assertTrue(readings[3]["unavailable"])
        self.assertNotIn("synthetic-private-prompt", self.run_script())

    def test_missing_windows_do_not_fall_back_and_event_time_wins(self):
        self.claude_file.write_text(json.dumps({"five_hour": self.claude_window()}), encoding="utf-8")
        newer_event = self.session("older-file.jsonl", self.event(
            NEWER, secondary=self.codex_window(300, 40),
        ))
        newer_file = self.session("newer-file.jsonl",
                                  self.event(primary=self.codex_window(300, 2),
                                             secondary=self.codex_window(10080, 3)),
                                  self.event("2026-01-03T01:00:00Z", "other",
                                             primary=self.codex_window(300, 99)))
        os.utime(newer_event, (self.now - 60, self.now - 60))
        os.utime(newer_file, (self.now, self.now))
        claude, claude_weekly, codex, codex_weekly = self.readings()
        self.assertEqual(claude["left_percent"], 78)
        self.assertTrue(claude_weekly["unavailable"])
        self.assertEqual(codex["left_percent"], 60)
        self.assertEqual(codex["captured_at"], 1767315600.125)
        self.assertTrue(codex_weekly["unavailable"])

    def test_non_token_count_events_are_ignored(self):
        newer = self.event(NEWER, primary=self.codex_window(300, 20),
                           secondary=self.codex_window(10080, 30))
        untyped = json.loads(json.dumps(newer))
        newer["payload"]["type"] = "event_msg"
        del untyped["payload"]["type"]
        self.session("session.jsonl", self.event(primary=self.codex_window(300, 80),
                                                 secondary=self.codex_window(10080, 70)),
                     newer, untyped)
        codex, codex_weekly = self.readings()[2:]
        self.assertEqual((codex["left_percent"], codex_weekly["left_percent"]), (20, 30))
        self.assertEqual(codex["captured_at"],
                         datetime.datetime.fromisoformat("2026-01-01T23:59:59+00:00").timestamp())

    def test_only_non_token_count_events(self):
        other = self.event(primary=self.codex_window(300, 5))
        other["payload"]["type"] = "event_msg"
        self.session("session.jsonl", other)
        self.assertEqual([entry["unavailable"] for entry in self.readings()[2:]],
                         ["no valid Codex rate limit event"] * 2)

    def test_passed_resets_and_invalid_values(self):
        past = self.now - 1
        self.claude_file.write_text(json.dumps({
            "five_hour": self.claude_window(reset=past), "seven_day": self.claude_window(True),
        }), encoding="utf-8")
        self.session("session.jsonl", self.event(
            primary=self.codex_window(300, 0, past), secondary=self.codex_window(10080, 50, 10**40),
        ))
        self.assertEqual([entry["unavailable"] for entry in self.readings()], [
            "reset time has passed", "window data missing or invalid",
            "reset time has passed", "window timestamp invalid",
        ])



class Compare(unittest.TestCase):
    """--compare: same-window rule for start and end readings (Phase 5, T-17)."""
    RESET = 1796861234
    START = RESET - 3 * 3600

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)

    def reading(self, tool, window, left, reset, captured):
        return {"tool": tool, "window": window, "left_percent": left, "resets_at": reset,
                "captured_at": captured, "unavailable": None}

    def missing(self, tool, window):
        return {"tool": tool, "window": window, "left_percent": None, "resets_at": None,
                "captured_at": None, "unavailable": "no valid Codex rate limit event"}

    def compare(self, start, end, *extra):
        paths = []
        for name, data in (("start.json", start), ("end.json", end)):
            path = self.root / name
            if data is not None:
                path.write_text(json.dumps(data), encoding="utf-8")
            paths.append(str(path))
        result = subprocess.run([sys.executable, str(SCRIPT), "--compare", *paths, *extra],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stderr, "")
        out = json.loads(result.stdout)
        self.assertEqual([(e["tool"], e["window"]) for e in out], list(READINGS))
        return {(e["tool"], e["window"]): e for e in out}

    def codex5(self, start_left, end_left, end_reset, end_captured=None, start_captured=None):
        start = [self.reading("codex", "5h", start_left, self.RESET,
                              self.START if start_captured is None else start_captured)]
        end = [self.reading("codex", "5h", end_left, end_reset,
                            self.START + 600 if end_captured is None else end_captured)]
        return self.compare(start, end)[("codex", "5h")]

    def assertDelta(self, entry, delta):
        self.assertIsNone(entry["unavailable"])
        self.assertEqual(entry["used_percent_delta"], delta)

    def assertUnavailable(self, entry, text):
        self.assertIsNone(entry["used_percent_delta"])
        self.assertIn(text, entry["unavailable"])

    def test_equal_reset_gives_delta(self):
        self.assertDelta(self.codex5(34, 32, self.RESET), 2)

    def test_one_and_two_second_jitter_is_the_same_window(self):
        self.assertDelta(self.codex5(34, 32, self.RESET + 1), 2)
        self.assertDelta(self.codex5(34, 32, self.RESET - 1), 2)
        self.assertDelta(self.codex5(34, 31, self.RESET + 2), 3)

    def test_zero_delta_is_a_measurement(self):
        self.assertDelta(self.codex5(80, 80, self.RESET), 0)

    def test_reset_beyond_tolerance_is_rejected(self):
        self.assertUnavailable(self.codex5(34, 32, self.RESET + 61), "reset time changed")

    def test_genuine_reset_is_rejected(self):
        new_reset = self.RESET + 26035
        entry = self.codex5(30, 99, new_reset, end_captured=self.RESET + 60)
        self.assertUnavailable(entry, "reset time changed")

    def test_end_after_start_window_reset_is_rejected(self):
        entry = self.codex5(30, 29, self.RESET, end_captured=self.RESET + 5)
        self.assertUnavailable(entry, "after the start window reset")

    def test_rising_percent_left_is_rejected(self):
        self.assertUnavailable(self.codex5(30, 31, self.RESET), "percent left rose")

    def test_end_not_newer_is_rejected(self):
        entry = self.codex5(30, 29, self.RESET, end_captured=self.START)
        self.assertUnavailable(entry, "not newer")

    def test_missing_readings(self):
        start = [self.missing("codex", "5h")]
        end = [self.reading("codex", "5h", 30, self.RESET, self.START + 60)]
        result = self.compare(start, end)
        self.assertUnavailable(result[("codex", "5h")], "start reading unavailable")
        self.assertUnavailable(result[("claude", "weekly")], "start reading unavailable")
        start = [self.reading("codex", "5h", 30, self.RESET, self.START)]
        self.assertUnavailable(self.compare(start, [self.missing("codex", "5h")])[("codex", "5h")],
                               "end reading unavailable")

    def test_missing_or_damaged_file(self):
        result = self.compare(None, [])
        self.assertTrue(all(e["unavailable"] for e in result.values()))
        (self.root / "bad.json").write_text("{", encoding="utf-8")
        out = subprocess.run([sys.executable, str(SCRIPT), "--compare", str(self.root / "bad.json"),
                              str(self.root / "bad.json")], capture_output=True, text=True, check=True)
        self.assertTrue(all(e["unavailable"] for e in json.loads(out.stdout)))

    def test_bad_entries_are_ignored(self):
        start = [{"tool": [], "window": "5h"}, self.reading("codex", "5h", 34, self.RESET, self.START)]
        end = [self.reading("codex", "5h", 32, self.RESET, self.START + 60)]
        self.assertDelta(self.compare(start, end)[("codex", "5h")], 2)

    def test_non_finite_options_are_refused(self):
        for option in ("--started", "--max-age"):
            result = subprocess.run([sys.executable, str(SCRIPT), "--compare", "a", "b", option, "nan"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)

    def test_stale_start_reading(self):
        start = [self.reading("codex", "5h", 34, self.RESET, self.START)]
        end = [self.reading("codex", "5h", 32, self.RESET, self.START + 7000)]
        stale = self.compare(start, end, "--started", str(self.START + 601))[("codex", "5h")]
        self.assertUnavailable(stale, "stale")
        fresh = self.compare(start, end, "--started", str(self.START + 600))[("codex", "5h")]
        self.assertDelta(fresh, 2)
        custom = self.compare(start, end, "--started", str(self.START + 900), "--max-age", "1000")
        self.assertDelta(custom[("codex", "5h")], 2)


if __name__ == "__main__":
    unittest.main()
