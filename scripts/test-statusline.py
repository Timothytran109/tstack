#!/usr/bin/env python3
"""Tests claude-statusline.py with made-up input. Usage: python3 scripts/test-statusline.py"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parent / "claude-statusline.py"
FIVE = {"used_percentage": 23.5, "resets_at": 1800000000}
WEEK = {"used_percentage": 41, "resets_at": 1800500000}


class StatusLine(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = pathlib.Path(self.tmp.name) / "claude-limits.json"

    def tearDown(self):
        self.tmp.cleanup()

    def run_script(self, stdin):
        env = dict(os.environ, USAGE_DIR=self.tmp.name)
        done = subprocess.run([sys.executable, str(SCRIPT)], input=stdin, env=env,
                              capture_output=True, text=True, check=True)
        return done.stdout.strip()

    def send(self, **limits):
        return self.run_script(json.dumps({"rate_limits": limits, "cwd": "/private/path"}))

    def test_saves_both_windows_and_nothing_else(self):
        self.assertEqual(self.send(five_hour=FIVE, seven_day=WEEK), "5h 76% left  7d 59% left")
        saved = json.loads(self.file.read_text())
        self.assertEqual(set(saved), {"five_hour", "seven_day"})
        self.assertEqual(set(saved["five_hour"]), {"used_percentage", "resets_at", "captured_at"})
        self.assertNotIn("private", self.file.read_text())

    def test_missing_window_keeps_older_entry(self):
        self.send(five_hour=FIVE, seven_day=WEEK)
        self.send(five_hour=dict(FIVE, used_percentage=50))
        saved = json.loads(self.file.read_text())
        self.assertEqual(saved["five_hour"]["used_percentage"], 50)
        self.assertEqual(saved["seven_day"]["used_percentage"], 41)

    def test_no_limits_writes_nothing(self):
        for stdin in ("{}", "not json", "[]", '{"rate_limits": null}'):
            self.assertEqual(self.run_script(stdin), "usage: no reading")
        self.assertFalse(self.file.exists())

    def test_bad_values_are_ignored(self):
        out = self.send(five_hour={"used_percentage": "9", "resets_at": 1}, seven_day={})
        self.assertEqual(out, "usage: no reading")

    def test_damaged_file_is_replaced(self):
        self.file.write_text("{half")
        self.send(five_hour=FIVE)
        self.assertIn("five_hour", json.loads(self.file.read_text()))


if __name__ == "__main__":
    unittest.main()
