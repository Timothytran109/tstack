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

    def git_env(self):
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        return dict(env, HOME=str(self.home), USERPROFILE=str(self.home),
                    XDG_CONFIG_HOME=str(self.home), GIT_CONFIG_NOSYSTEM="1",
                    GIT_CEILING_DIRECTORIES=str(self.root))

    def git(self, *args, cwd=None):
        subprocess.run(["git", *args], cwd=cwd or self.root, env=self.git_env(), check=True)

    def commit_agents(self, project, *files):
        self.git("add", "AGENTS.md", *files, cwd=project)
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
                 "commit", "-qm", "Set project switch", cwd=project)

    def run_script(self, *args, tier=1, pick="codex", status=0, cwd=None, log=True):
        env = dict(self.git_env(), USAGE_DIR=str(self.usage), CODEX_SESSIONS_DIR=str(self.sessions))
        log_args = ["--log", str(self.log)] if log else []
        result = subprocess.run([sys.executable, str(SCRIPT), "--tier", str(tier), "--pick", pick,
                                 *log_args, *args], env=env, capture_output=True, text=True, cwd=cwd)
        self.assertEqual(result.returncode, status, result.stderr)
        if status in (0, 3):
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
        self.git("init", "-q", str(project))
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

    def test_committed_switch_survives_cloning(self):
        project = self.project()
        self.claude(left=80, weekly=80)
        self.codex(left=30, weekly=80)
        sub = project / "sub"
        sub.mkdir()
        (sub / "AGENTS.md").write_text("Full Self-Coding: off\n", encoding="utf-8")
        for value, expected in (("on", "auto"), ("off", "card")):
            with self.subTest(value=value):
                (project / "AGENTS.md").write_text(f"Full Self-Coding: {value}\n", encoding="utf-8")
                self.commit_agents(project, "sub/AGENTS.md")
                clone = self.root / f"clone-{value}"
                self.git("clone", "-q", str(project), str(clone))
                results = [json.loads(self.run_script("--json", tier=2, log=False, cwd=folder).stdout)
                           for folder in (sub, clone / "sub")]
                for result in results:
                    self.assertEqual(result["result"], expected)
                    if value == "on":
                        self.assertEqual(result["pick"], {"provider": "claude", "model": "Sonnet",
                                                          "effort": "medium"})
                        self.assertIn("Sol", result["reason"])
                        self.assertIn("Sonnet", result["reason"])
                if value == "on":
                    self.assertEqual(results[0], results[1])

    def test_root_declaration_ignores_prose_fences_and_nested_files(self):
        project = self.project()
        nested = project / "sub"
        nested.mkdir()
        (nested / "AGENTS.md").write_text("Full Self-Coding: on\n", encoding="utf-8")
        off = self.run_script(cwd=nested).stdout
        self.assertTrue(off.startswith("DECISION CARD\n"))
        instructions = project / "AGENTS.md"
        examples = ("To enable Full Self-Coding: on must appear on its own line.\r\n"
                    "````markdown\r\n```\r\nFull Self-Coding: on\r\n````\r\n"
                    "~~~text\r\nFull Self-Coding: invalid\r\n~~~~\r\n")
        instructions.write_bytes(examples.encode("utf-8"))
        self.assertEqual(self.run_script(cwd=nested).stdout, off)
        instructions.write_bytes((examples + "```text\r\nFull Self-Coding: on\r\n").encode("utf-8"))
        self.assertEqual(self.run_script(cwd=nested).stdout, off)
        instructions.write_bytes((examples + "Full Self-Coding: on\r\n").encode("utf-8"))
        self.claude()
        self.codex()
        self.assertTrue(self.run_script(cwd=nested).stdout.startswith("AUTO: codex Sol medium"))

    def test_root_declaration_accepts_utf8_bom(self):
        project = self.enabled_project()
        (project / "AGENTS.md").write_text("Full Self-Coding: on\n", encoding="utf-8-sig")
        self.mode_decision(cwd=project, expected=("codex", "Sol", "medium"))

    def test_non_utf8_instructions_without_declaration_leave_mode_off(self):
        project = self.project()
        off = self.run_script(cwd=project).stdout
        (project / "AGENTS.md").write_bytes(b"Project instructions\nCaf\xe9\n")
        self.assertEqual(self.run_script(cwd=project).stdout, off)

    def test_malformed_or_duplicate_switch_exits_with_correction(self):
        project = self.project()
        for declaration in ("Full Self-Coding: maybe", "Full Self-Coding:",
                            "- Full Self-Coding: on", "* Full Self-Coding: off",
                            "+ Full Self-Coding: on", "1. Full Self-Coding: on",
                            "Full Self-Coding: on\nFull Self-Coding: on",
                            "Full Self-Coding: off\nFull Self-Coding: on"):
            with self.subTest(declaration=declaration):
                (project / "AGENTS.md").write_text(declaration + "\n", encoding="utf-8")
                result = self.run_script(cwd=project, status=2)
                self.assertEqual(result.stdout, "")
                for detail in (str(project.resolve() / "AGENTS.md"), "exactly one line",
                               "Full Self-Coding: on", "Full Self-Coding: off"):
                    self.assertIn(detail, result.stderr)

    def test_linked_worktree_and_unrelated_project_use_their_own_switch(self):
        project = self.project()
        self.claude()
        self.codex()
        (project / "AGENTS.md").write_text("Full Self-Coding: on\n", encoding="utf-8")
        self.commit_agents(project)
        linked = self.root / "linked"
        self.git("worktree", "add", "-qb", "fixture-linked", str(linked), cwd=project)
        (linked / "AGENTS.md").write_text("Full Self-Coding: off\n", encoding="utf-8")
        self.commit_agents(linked)
        unrelated = self.root / "unrelated"
        self.git("init", "-q", str(unrelated))
        self.assertTrue(self.run_script(cwd=project, tier=3).stdout.startswith("AUTO: codex Sol medium"))
        for root in (linked, unrelated):
            # --log can point at a different project without selecting its mode.
            self.assertEqual(self.decision(cwd=root, tier=3)["result"], "card")

    def enabled_project(self):
        project = self.project()
        self.log.unlink()
        (project / "AGENTS.md").write_text("Full Self-Coding: on\n", encoding="utf-8")
        self.claude()
        self.codex()
        return project

    def mode_decision(self, *args, expected, **kwargs):
        status = 3 if expected is None else 0
        result = json.loads(self.run_script("--json", *args, status=status, **kwargs).stdout)
        self.assertEqual(result["result"], "wait" if status == 3 else "auto")
        pick = None if expected is None else dict(zip(("provider", "model", "effort"), expected))
        self.assertEqual(result["pick"], pick)
        self.assertTrue(result["reason"])
        return result["reason"]

    def test_mode_flags_require_opt_in_and_reviewer_requires_builder_provider(self):
        project = self.project()
        (project / "AGENTS.md").write_text("Full Self-Coding: off\n", encoding="utf-8")
        for args in (("--role", "builder"), ("--builder-provider", "codex"),
                     ("--text",), ("--retry",), ("--unavailable", "opus")):
            with self.subTest(args=args):
                result = self.run_script(*args, cwd=project, status=2)
                self.assertIn("mode is off", result.stderr)
        (project / "AGENTS.md").write_text("Full Self-Coding: on\n", encoding="utf-8")
        result = self.run_script("--role", "reviewer", cwd=project, status=2)
        self.assertIn("--builder-provider", result.stderr)

    def test_mode_lead_uses_the_current_provider_then_switches(self):
        project = self.enabled_project()
        lead = ("--role", "lead")
        # Builder cost history should not affect leads.
        self.log_rows(*[(1, "codex sol", "", "", 90, 90), (1, "claude sonnet", 90, 90)] * 3)
        for provider, model in (("claude", "Opus"), ("codex", "Astra")):
            self.mode_decision(*lead, cwd=project, pick=provider, expected=(provider, model, "medium"))
        self.claude(weekly=30)
        reason = self.mode_decision(*lead, cwd=project, pick="claude", expected=("codex", "Astra", "medium"))
        self.assertIn("Switch from Opus to Astra", reason)
        self.claude()
        self.codex(left=30)
        reason = self.mode_decision(*lead, cwd=project, expected=("claude", "Opus", "medium"))
        self.assertIn("Switch from Astra to Opus", reason)
        self.claude(weekly=30)
        self.mode_decision(*lead, cwd=project, expected=None)

    def test_mode_review_stays_on_the_other_provider(self):
        project = self.enabled_project()
        review_codex = ("--role", "reviewer", "--builder-provider", "codex")
        review_claude = ("--role", "reviewer", "--builder-provider", "claude")
        self.mode_decision(*review_codex, cwd=project, expected=("claude", "Sonnet", "high"))
        reason = self.mode_decision(*review_codex, "--unavailable", "sonnet", cwd=project,
                                    expected=("claude", "Opus", "medium"))
        self.assertIn("Switch from Sonnet to Opus", reason)
        self.mode_decision(*review_codex, "--critical", cwd=project, expected=("claude", "Opus", "medium"))
        self.mode_decision(*review_codex, "--unavailable", "opus", "--critical", cwd=project, expected=None)
        self.mode_decision(*review_claude, cwd=project, expected=("codex", "Astra", "medium"))
        self.mode_decision(*review_claude, "--unavailable", "astra", cwd=project,
                           expected=("codex", "Sol", "medium"))
        self.mode_decision(*review_claude, "--unavailable", "astra", "--unavailable", "sol", cwd=project,
                           expected=None)
        self.claude(left=30)
        self.mode_decision(*review_codex, cwd=project, expected=None)
        self.claude()
        self.codex(weekly=30)
        self.mode_decision(*review_claude, cwd=project, expected=None)

    def test_mode_build_effort_depends_on_work_and_retry(self):
        project = self.enabled_project()
        for tier in range(4):
            self.mode_decision(cwd=project, tier=tier, pick="claude", expected=("codex", "Sol", "medium"))
        self.mode_decision("--critical", "--text", cwd=project, expected=("codex", "Sol", "medium"))
        self.mode_decision("--text", cwd=project, tier=3, expected=("codex", "Sol", "low"))
        self.mode_decision("--critical", "--retry", cwd=project, expected=("codex", "Sol", "high"))
        self.mode_decision("--retry", "--unavailable", "sol", cwd=project, expected=("claude", "Sonnet", "high"))
        self.mode_decision("--text", "--unavailable", "sol", cwd=project, expected=("claude", "Haiku", None))
        self.mode_decision("--text", "--retry", "--unavailable", "sol", cwd=project,
                           expected=("claude", "Haiku", None))

    def test_mode_research_uses_low_effort_and_ignores_builder_costs(self):
        project = self.enabled_project()
        self.log_rows(*[(1, "codex sol", "", "", 90, 90)] * 3)
        research = ("--role", "researcher")
        self.mode_decision(*research, cwd=project, expected=("codex", "Sol", "low"))
        self.codex(left=30)
        self.mode_decision(*research, cwd=project, expected=("claude", "Haiku", None))
        self.mode_decision(*research, "--critical", cwd=project, expected=None)

    def test_mode_builder_projects_cost_in_either_window(self):
        project = self.enabled_project()
        reason = self.mode_decision(cwd=project, expected=("codex", "Sol", "medium"))
        self.assertIn("cost unknown", reason)
        self.codex_cost()
        for left, weekly, label in ((34, 99, "5-hour"), (94, 31, "weekly")):
            with self.subTest(window=label):
                self.codex(left=left, weekly=weekly)
                reason = self.mode_decision(cwd=project, expected=("claude", "Sonnet", "medium"))
                self.assertIn(f"Codex {label} after the task has 30% left", reason)
        self.codex(left=35, weekly=32)
        reason = self.mode_decision(cwd=project, expected=("codex", "Sol", "medium"))
        self.assertNotIn("cost unknown", reason)

    def test_mode_missing_or_stale_readings_and_reset_recovery(self):
        project = self.enabled_project()
        self.codex(weekly=None)
        reason = self.mode_decision(cwd=project, expected=("claude", "Sonnet", "medium"))
        self.assertIn("Codex weekly reading unknown", reason)
        self.codex(age=95)
        self.claude(weekly=30)
        reason = self.mode_decision(cwd=project, expected=None)
        self.assertIn("stale", reason)
        self.assertIn("Claude weekly has 30% left", reason)
        self.reset = self.now - 1
        self.codex()
        self.claude()
        reason = self.mode_decision(cwd=project, expected=None)
        self.assertIn("reset time has passed", reason)
        self.reset = self.now + 3600
        self.codex()
        self.claude()
        self.mode_decision(cwd=project, expected=("codex", "Sol", "medium"))

    def test_mode_critical_build_uses_at_least_tier_two_cost_history(self):
        project = self.enabled_project()
        self.codex(left=34)
        self.codex_cost(tier=2)
        for tier in (0, 1, 2):
            with self.subTest(tier=tier):
                reason = self.mode_decision("--critical", cwd=project, tier=tier, expected=None)
                self.assertIn("Codex 5-hour after the task has 30% left", reason)

    def test_mode_critical_build_waits_for_both_builder_and_reviewer(self):
        project = self.enabled_project()
        self.codex(left=30, weekly=80)
        self.claude(left=80, weekly=80)
        ordinary = self.run_script(cwd=project, tier=2).stdout
        self.assertTrue(ordinary.startswith("AUTO: claude Sonnet medium"))
        self.assertIn("Switch from Sol to Sonnet", ordinary)
        critical = self.run_script("--critical", cwd=project, tier=2, status=3).stdout
        self.assertTrue(critical.startswith("WAIT:"))
        self.assertIn("Codex 5-hour has 30% left", critical)
        self.mode_decision("--critical", cwd=project, tier=2, expected=None)
        self.codex()
        self.claude(weekly=30)
        reason = self.mode_decision("--critical", cwd=project, expected=None)
        self.assertIn("Claude weekly has 30% left", reason)
        (self.usage / "claude-limits.json").unlink()
        reason = self.mode_decision("--critical", cwd=project, expected=None)
        self.assertIn("Claude 5-hour reading unknown", reason)
        self.claude()
        reason = self.mode_decision("--critical", "--unavailable", "opus", cwd=project, expected=None)
        self.assertIn("Opus", reason)
        self.mode_decision("--critical", cwd=project, expected=("codex", "Sol", "medium"))

    def probe_switch(self, content):
        """Run a mode-only option against a root AGENTS.md written as raw bytes."""
        project = self.root / "project"
        if not project.exists():
            self.enabled_project()
        (project / "AGENTS.md").write_bytes(content)
        env = dict(self.git_env(), USAGE_DIR=str(self.usage), CODEX_SESSIONS_DIR=str(self.sessions))
        return subprocess.run([sys.executable, str(SCRIPT), "--tier", "1", "--pick", "codex",
                               "--role", "lead"], env=env, capture_output=True, text=True, cwd=project)

    def test_probe_indented_example_is_not_a_declaration(self):
        # Spec: "one standalone line". A Markdown indented code block shows an example; it must not
        # opt the project in by accident (threat model: accidental project opt-in).
        for indent in ("    ", "\t"):
            with self.subTest(indent=repr(indent)):
                result = self.probe_switch(f"To turn it on, write:\n\n{indent}Full Self-Coding: on\n".encode())
                self.assertIn("mode is off", result.stderr)

    def test_probe_commented_out_declaration_is_not_a_declaration(self):
        # A line inside a multi-line HTML comment is not an active instruction.
        for opener in ("<!--", "Example <!--", "<!-- previous --> <!--"):
            with self.subTest(opener=opener):
                result = self.probe_switch(f"{opener}\nFull Self-Coding: on\n-->\n".encode())
                self.assertIn("mode is off", result.stderr)

    def test_an_indented_marker_does_not_close_a_fence(self):
        result = self.probe_switch(b"~~~text\n    ~~~\nFull Self-Coding: on\n~~~\n")
        self.assertIn("mode is off", result.stderr)

    def test_a_declaration_after_a_comment_or_quoted_marker_is_read(self):
        for before in ("<!-- note -->", "<!--\nnote\n-->", "    ```\n    x\n    ```", "Use `<!--`.", "Use ``<!--``.",
                       "Use `` ` <!-- ``.", "<!--\n--> Use `<!--`.", "<!-- ` --> Use `<!--`."):
            with self.subTest(before=before):
                result = self.probe_switch(f"{before}\nFull Self-Coding: on\n".encode())
                self.assertEqual((result.returncode, result.stderr), (0, ""))

    def test_a_mode_line_after_other_text_is_not_a_declaration(self):
        for before in ("`Example`", "- `Example`", "<!-- note -->", "<!--\nnote -->"):
            with self.subTest(before=before):
                result = self.probe_switch(f"{before} Full Self-Coding: on\n".encode())
                self.assertIn("mode is off", result.stderr)

    def test_a_comment_on_the_declaration_line_is_rejected(self):
        result = self.probe_switch(b"Full Self-Coding: on <!-- note -->\n")
        self.assertEqual(result.returncode, 2)
        self.assertIn("use exactly one line", result.stderr)

    def test_probe_utf16_declaration_is_not_silently_ignored(self):
        # Windows PowerShell 5 writes `>` redirects as UTF-16 with a BOM. The declared line must turn
        # the mode on, not leave it off without a word.
        result = self.probe_switch("Full Self-Coding: on\r\n".encode("utf-16"))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("AUTO: codex Astra medium", result.stdout)


if __name__ == "__main__":
    unittest.main()
