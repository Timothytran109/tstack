#!/usr/bin/env python3
"""Exercise route.py only against temporary, made-up readings and task logs."""
import csv
import datetime
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import unittest


SCRIPT = pathlib.Path(__file__).resolve().with_name("route.py")
READINGS = (("claude", "5h"), ("claude", "weekly"), ("codex", "5h"), ("codex", "weekly"))
LOG_FIELDS = ("tier", "builder", "claude_5h_pct", "claude_weekly_pct", "codex_5h_pct", "codex_weekly_pct")


class DecisionCard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = self.root = pathlib.Path(temp.name)
        self.home = root / "home"
        self.usage = root / "usage"
        self.sessions = root / "sessions"
        for folder in (self.home, self.usage, self.sessions):
            folder.mkdir()
        self.log = root / "log.csv"
        self.now = int(time.time())
        self.reset = self.now + 3600

    def run_script(self, *args, tier=1, pick="codex", status=0, cwd=None, log=True):
        env = dict(os.environ, HOME=str(self.home), USAGE_DIR=str(self.usage),
                   CODEX_SESSIONS_DIR=str(self.sessions), GIT_CEILING_DIRECTORIES=str(self.root))
        log_args = ["--log", str(self.log)] if log else []
        result = subprocess.run([sys.executable, str(SCRIPT), "--tier", str(tier), "--pick", pick,
                                 *log_args, *args], env=env, capture_output=True, text=True, cwd=cwd)
        self.assertEqual(result.returncode, status, result.stderr)
        if status == 0:
            self.assertEqual(result.stderr, "")
        return result

    def decision(self, *args, **kwargs):
        result = json.loads(self.run_script("--json", *args, **kwargs).stdout)
        self.assertEqual(set(result), {"result", "reason", "pick", "options", "readings", "warnings",
                                       "log"})
        self.assertEqual([(r["tool"], r["window"]) for r in result["readings"]], list(READINGS))
        return result

    def claude(self, *, left=90, weekly=80, age=0, reset=None):
        if reset is None:
            reset = self.reset
        readings = {
            name: {"used_percentage": 100 - value, "captured_at": self.now - age * 60, "resets_at": reset}
            for name, value in (("five_hour", left), ("seven_day", weekly))
        }
        (self.usage / "claude-limits.json").write_text(json.dumps(readings), encoding="utf-8")

    def codex(self, *, left=94, weekly=99, age=0):
        timestamp = datetime.datetime.fromtimestamp(self.now - age * 60, datetime.timezone.utc)
        windows = {"primary": {"window_minutes": 300, "used_percent": 100 - left, "resets_at": self.reset}}
        if weekly is not None:
            windows["secondary"] = {"window_minutes": 10080, "used_percent": 100 - weekly,
                                    "resets_at": self.reset}
        event = {"timestamp": timestamp.isoformat(), "payload": {
            "type": "token_count", "rate_limits": {"limit_id": "codex", **windows},
        }}
        (self.sessions / "session.jsonl").write_text(json.dumps(event) + "\n", encoding="utf-8")

    def log_rows(self, *rows):
        with self.log.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(LOG_FIELDS)
            writer.writerows(rows)

    def codex_cost(self, *, tier=1):
        self.log_rows(*[(tier, "codex sol medium", "", "", cost, 1) for cost in (5, 2, 4)])

    def test_auto(self):
        self.codex()
        self.codex_cost()
        result = self.decision()
        self.assertEqual(result["result"], "auto")
        self.assertIsNone(result["reason"])
        self.assertEqual(result["warnings"], [])
        self.assertEqual(result["pick"], {"provider": "codex", "model": "Sol", "effort": "medium",
                                          "premium": False})
        self.assertEqual(result["options"][1], dict(result["pick"], cost={"5h": 4, "weekly": 1},
                                                    cost_samples={"5h": 3, "weekly": 3},
                                                    left_after={"5h": 90, "weekly": 98}))
        self.assertEqual(self.run_script().stdout.splitlines(), [
            "AUTO: codex Sol medium, est. cost 5h 4% (median of 3), Codex 5h 94% -> 90% left",
        ])

    def test_cost_unavailable_and_samples_are_isolated(self):
        self.codex()
        self.claude()
        self.log_rows((1, "codex sol", "", "", 2, 0), (1, "codex", "", "", 3, "unavailable"),
                      (1, "codex", "", "", "4.0", 1), (1, "codex", "", "", -2, 2),
                      (1, "claude sonnet", 5, 5, 0, 0), (2, "codex", "", "", 0, 0))
        result = self.decision()
        self.assertEqual(result["result"], "card")
        self.assertEqual(result["options"][0]["cost_samples"], {"5h": 1, "weekly": 1})
        self.assertEqual(result["options"][1]["cost"], {"5h": None, "weekly": 1})
        self.assertEqual(result["options"][1]["cost_samples"], {"5h": 2, "weekly": 3})
        lines = self.run_script().stdout.splitlines()
        self.assertEqual(lines[0], "DECISION CARD")
        self.assertIn("cost unavailable (2 of 3 tasks logged)", lines[1])
        for label in ("Claude 5-hour", "Claude weekly", "Codex 5-hour", "Codex weekly"):
            self.assertEqual(sum(line.startswith(f"  {label}: ") for line in lines), 3)
        reset = datetime.datetime.fromtimestamp(self.reset, datetime.timezone.utc).astimezone()
        self.assertEqual(lines[-6:-4], [
            "Copilot month: reading unavailable (check /usage in the copilot CLI)", "- Wait for reset",
        ])
        self.assertTrue(all(line.endswith(reset.isoformat()) for line in lines[-4:]))
        rounded = self.decision("--min-samples", "2")
        self.assertEqual(rounded["result"], "auto")
        self.assertEqual(rounded["options"][1]["cost"]["5h"], 3)

    def test_threshold_is_strict(self):
        self.codex_cost()
        for left, expected in ((33, "card"), (34, "card"), (35, "auto")):
            with self.subTest(left=left):
                self.codex(left=left)
                result = self.decision()
                self.assertEqual(result["result"], expected)
                self.assertEqual(result["options"][1]["left_after"]["5h"], left - 4)
                if expected == "card":
                    self.assertIn(f"{left - 4}% left", result["reason"])

    def test_stale_readings_and_max_age(self):
        self.codex(age=95)
        self.codex_cost()
        result = self.decision()
        reading = result["readings"][2]
        self.assertEqual(result["result"], "card")
        self.assertFalse(reading["current"])
        self.assertEqual(reading["source"], "usage.py")
        self.assertIsNone(reading["left_percent"])
        self.assertEqual(reading["resets_at"], self.reset)
        self.assertIsNone(result["options"][1]["left_after"]["5h"])
        self.assertRegex(self.run_script().stdout,
                         r"reading unavailable \(stale: taken \d\d:\d\d, 95 min ago\)")
        self.assertEqual(self.decision("--max-age", "100")["result"], "auto")

    def test_typed_reading_replaces_stale_file_reading(self):
        self.claude(age=95)
        self.log_rows(*[(1, "claude sonnet", 3, 1)] * 3)
        result = self.decision("--claude-5h-left", "50.5", "--claude-weekly-left", "0", pick="claude")
        claude, weekly = result["readings"][:2]
        self.assertEqual(result["result"], "auto")
        self.assertTrue(claude["current"])
        self.assertEqual(claude["source"], "typed by user")
        self.assertEqual(claude["left_percent"], 50.5)
        self.assertGreaterEqual(claude["captured_at"], self.now)
        self.assertEqual(claude["resets_at"], self.reset)
        self.assertEqual(weekly["left_percent"], 0)
        self.assertEqual(weekly["source"], "typed by user")
        self.assertEqual(result["options"][0]["left_after"], {"5h": 47.5, "weekly": -1})

    def test_passed_reset_and_typed_reading_without_future_reset(self):
        self.claude(reset=self.now - 1)
        self.log_rows(*[(1, "claude sonnet", 3, 1)] * 3)
        result = self.decision(pick="claude")
        reading = result["readings"][0]
        self.assertEqual(result["result"], "card")
        self.assertEqual(reading["source"], "usage.py")
        self.assertFalse(reading["current"])
        self.assertIn("reset time has passed", reading["unavailable"])
        self.assertIsNone(reading["left_percent"])
        self.assertIsNone(reading["resets_at"])
        self.assertIsNone(result["options"][0]["left_after"]["5h"])

        result = self.decision("--claude-5h-left", "80", pick="claude")
        reading = result["readings"][0]
        self.assertEqual(result["result"], "auto")
        self.assertEqual(reading["source"], "typed by user")
        self.assertTrue(reading["current"])
        self.assertIsNone(reading["unavailable"])
        self.assertEqual(reading["left_percent"], 80)
        self.assertIsNone(reading["resets_at"])
        self.assertEqual(result["options"][0]["left_after"]["5h"], 77)

    def test_typed_reading_without_usage_file(self):
        self.log_rows(*[(1, "claude sonnet", 3, 1)] * 3)
        result = self.decision("--claude-5h-left", "40", pick="claude")
        claude, weekly = result["readings"][:2]
        self.assertEqual(result["result"], "auto")
        self.assertTrue(claude["current"])
        self.assertIsNone(claude["resets_at"])
        self.assertFalse(weekly["current"])
        self.assertEqual(result["warnings"], [
            "weekly reading unavailable (Claude usage file missing)"])

    def test_app_readings_override_reset_times_on_card_and_in_json(self):
        self.claude()
        five_hour = self.reset + 3600
        weekly = self.reset + 7 * 86400
        utc = datetime.datetime.fromtimestamp(five_hour, datetime.timezone.utc)
        offset = datetime.timezone(datetime.timedelta(hours=-8))
        for timestamp in (utc.isoformat().replace("+00:00", "Z"), utc.astimezone(offset).isoformat()):
            with self.subTest(timestamp=timestamp):
                args = ("--claude-source", "app", "--claude-5h-left", "65", "--claude-5h-resets", timestamp,
                        "--claude-weekly-left", "80", "--claude-weekly-resets", str(weekly))
                readings = self.decision(*args)["readings"]
                for reading, left, reset in zip(readings[:2], (65, 80), (five_hour, weekly)):
                    self.assertTrue(reading["current"])
                    self.assertEqual(reading["source"], "desktop app usage tool")
                    self.assertEqual(reading["left_percent"], left)
                    self.assertEqual(reading["resets_at"], reset)
                lines = self.run_script(*args).stdout.splitlines()
                self.assertIn("source: desktop app usage tool", "\n".join(lines))
                weekly_local = datetime.datetime.fromtimestamp(weekly, datetime.timezone.utc).astimezone()
                self.assertEqual(lines[-4:-2], [
                    f"  Claude 5-hour: {utc.astimezone().isoformat()}",
                    f"  Claude weekly: {weekly_local.isoformat()}",
                ])

    def test_passed_given_reset_makes_only_its_window_unavailable(self):
        self.claude()
        self.log_rows(*[(1, "claude sonnet", 3, 1)] * 3)
        for window, index, expected in (("5h", 0, "card"), ("weekly", 1, "auto")):
            with self.subTest(window=window):
                args = ("--claude-source", "typed", f"--claude-{window}-left", "80",
                        f"--claude-{window}-resets", "0")
                result = self.decision(*args, pick="claude")
                reading = result["readings"][index]
                self.assertEqual(result["result"], expected)
                self.assertEqual(reading["source"], "typed by user")
                self.assertFalse(reading["current"])
                self.assertEqual(reading["unavailable"], "reset time has passed")
                self.assertIsNone(reading["left_percent"])
                self.assertEqual(reading["resets_at"], 0)
                self.assertIsNone(result["options"][0]["left_after"][window])
                other = result["readings"][1 - index]
                self.assertTrue(other["current"])
                self.assertEqual(other["source"], "usage.py")
                self.assertIn("reading unavailable (reset time has passed)",
                              self.run_script(*args, pick="claude").stdout)

    def test_critical_raises_tier_and_limits_the_options(self):
        self.codex()
        self.codex_cost(tier=2)
        result = self.decision("--critical")
        self.assertEqual(result["result"], "auto")
        self.assertEqual(result["pick"], {"provider": "codex", "model": "Sol", "effort": "high",
                                          "premium": False})
        self.assertEqual(len(result["options"]), 1)
        self.assertEqual(result["options"][0]["cost"]["5h"], 4)
        rejected = self.decision("--critical", pick="claude")
        self.assertEqual(rejected["result"], "card")
        self.assertIsNone(rejected["pick"])
        self.assertEqual(rejected["options"], result["options"])
        self.assertIn("no build option", rejected["reason"])

    def test_tier_three_is_automatic_when_both_windows_keep_room(self):
        self.codex()
        self.codex_cost(tier=3)
        result = self.decision(tier=3)
        self.assertEqual(result["result"], "auto")
        self.assertEqual(result["warnings"], [])
        self.assertEqual([(o["model"], o["effort"], o["premium"]) for o in result["options"]],
                         [("Opus", "medium", True), ("Astra", None, True)])
        self.assertTrue(self.run_script(tier=3).stdout.startswith("AUTO: codex Astra"))

    def test_tier_three_needs_approval_when_weekly_is_low_or_unknown(self):
        self.codex_cost(tier=3)
        cases = ((31, "weekly after the task: 30% left"), (None, "weekly reading unavailable"))
        for weekly, message in cases:
            with self.subTest(weekly=weekly):
                self.codex(weekly=weekly)
                result = self.decision(tier=3)
                self.assertEqual(result["result"], "card")
                self.assertIn("codex Astra needs your approval: " + message, result["reason"])
                self.assertEqual(result["warnings"], [])
                self.assertEqual(self.run_script(tier=3).stdout.count("(needs your approval if"), 2)

    def test_weekly_warnings_do_not_block_auto(self):
        self.codex_cost()
        cases = ((None, "weekly reading unavailable"), (31, "weekly after the task: 30% left"))
        for weekly, message in cases:
            with self.subTest(weekly=weekly):
                self.codex(weekly=weekly)
                result = self.decision()
                self.assertEqual(result["result"], "auto")
                self.assertTrue(result["warnings"][0].startswith(message))
                lines = self.run_script().stdout.splitlines()
                self.assertEqual(len(lines), 1)
                self.assertIn(f" WARNING: {message}", lines[0])

    def test_weekly_cost_unavailable_warns_and_large_costs_are_ignored(self):
        self.codex()
        self.log_rows(*[(1, "codex sol medium", "", "", cost, weekly)
                        for cost, weekly in ((5, ""), (2, 999), (4, ""))])
        result = self.decision()
        self.assertEqual(result["result"], "auto")
        self.assertEqual(result["options"][1]["cost"], {"5h": 4, "weekly": None})
        self.assertEqual(result["warnings"], ["weekly cost unavailable (0 of 3 tasks logged)"])

    def test_missing_log(self):
        self.codex()
        result = self.decision(tier=0)
        self.assertEqual(result["result"], "card")
        self.assertIn("cost unavailable (0 of 3 tasks logged)", result["reason"])
        self.assertEqual([(o["model"], o["effort"]) for o in result["options"]],
                         [("Haiku", None), ("Sol", "low")])
        for option in result["options"]:
            self.assertEqual(option["cost"], {"5h": None, "weekly": None})
            self.assertEqual(option["cost_samples"], {"5h": 0, "weekly": 0})

    def project(self):
        """A fixture git project with three tier-1 Codex rows in its own log."""
        project = self.root / "project"
        (project / ".workflow").mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        self.log = project / ".workflow" / "log.csv"
        self.codex_cost()
        return project

    def test_default_log_is_the_current_projects(self):
        self.codex()
        project = self.project()
        (project / "sub").mkdir()
        result = json.loads(self.run_script("--json", cwd=project / "sub", log=False).stdout)
        self.assertEqual(result["result"], "auto")
        self.assertEqual(result["log"], {"path": str(self.log.resolve()), "rows": 3, "unavailable": None})
        self.assertNotEqual(result["log"]["path"], str(SCRIPT.parents[1] / ".workflow" / "log.csv"))

    def test_outside_a_project_costs_are_unavailable(self):
        self.codex()
        outside = self.root / "outside"
        outside.mkdir()
        result = json.loads(self.run_script("--json", cwd=outside, log=False).stdout)
        self.assertEqual(result["result"], "card")
        self.assertIn("cost unavailable (0 of 3 tasks logged)", result["reason"])
        self.assertEqual(result["log"]["unavailable"], "not in a git project, pass --log")
        lines = self.run_script(cwd=outside, log=False).stdout.splitlines()
        self.assertIn("Log: unavailable (not in a git project, pass --log)", lines)

    def test_project_without_a_log(self):
        self.codex()
        project = self.project()
        self.log.unlink()
        result = json.loads(self.run_script("--json", cwd=project, log=False).stdout)
        self.assertEqual(result["result"], "card")
        self.assertTrue(result["log"]["unavailable"].startswith("no project log at "))

    def test_explicit_log_wins_and_card_names_it(self):
        self.codex()
        project = self.project()
        other = self.root / "other.csv"
        self.log, kept = other, self.log
        self.log_rows((1, "codex sol medium", "", "", 5, 1))
        result = json.loads(self.run_script("--json", cwd=project).stdout)
        self.assertEqual(result["log"]["path"], str(other))
        self.assertEqual(result["log"]["rows"], 1)
        self.assertIn(f"Log: {other}, 1 rows for this tier", self.run_script(cwd=project).stdout.splitlines())
        self.assertTrue(kept.exists())

    def test_log_with_phase_three_columns_routes_the_same(self):
        self.codex()
        self.codex_cost()
        before = self.decision()
        rows = self.log.read_text(encoding="utf-8").splitlines()
        self.log.write_text("\n".join([rows[0] + ",path,path_reason,tests"] +
                                      [row + ",single,tier 2; the only delegated task,pass 12" for row in rows[1:]])
                            + "\n", encoding="utf-8")
        after = self.decision()
        for key in ("result", "reason", "pick", "options", "warnings"):
            self.assertEqual(before[key], after[key])

    def test_bad_arguments_exit_with_status_two(self):
        for args in (("--claude-5h-left", "101"), ("--claude-weekly-left", "nan"),
                     ("--claude-source", "other"), ("--claude-5h-resets", str(self.reset)),
                     ("--claude-weekly-resets", str(self.reset), "--claude-5h-left", "80"),
                     ("--claude-5h-left", "80", "--claude-5h-resets", "not-a-time"),
                     ("--claude-weekly-left", "80", "--claude-weekly-resets", "2026-12-09T04:39:59"),
                     ("--claude-5h-left", "80", "--claude-5h-resets", "nan"),
                     ("--claude-5h-left", "80", "--claude-5h-resets", "1e20"),
                     ("--max-age", "-1"), ("--min-samples", "0"), ("--tier", "4"), ("--pick", "copilot")):
            with self.subTest(args=args):
                result = self.run_script(*args, status=2)
                self.assertEqual(result.stdout, "")
                self.assertIn("error:", result.stderr)


if __name__ == "__main__":
    unittest.main()
