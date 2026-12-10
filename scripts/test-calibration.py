#!/usr/bin/env python3
"""Run the Phase 4 analysis from a temporary copy of the records, with no home-directory inputs."""
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
ANALYZE = ROOT / "project-log" / "calibration" / "analyze.py"


class Analysis(unittest.TestCase):
    def run_copy(self):
        with tempfile.TemporaryDirectory() as temp:
            temp = pathlib.Path(temp)
            records = temp / "checkout" / "project-log"
            shutil.copytree(ROOT / "project-log", records)
            (temp / "home").mkdir()
            env = dict(os.environ, HOME=str(temp / "home"))
            result = subprocess.run([sys.executable, str(records / "calibration" / "analyze.py")],
                                    cwd=temp, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_headline_figures_match_the_report(self):
        out = self.run_copy()
        for line in ("n = 12 | influenced != no: 0",
                     "spearman size vs secs: (0.67, 12)",
                     "spearman human vs secs: (0.66, 12)",
                     "spearman tier vs secs: (0.58, 12)",
                     "spearman human vs size: (0.46, 12)",
                     "spearman tier vs retries: (0.4, 12)",
                     "spearman size vs codex5: (0.91, 7)",
                     "spearman ctx vs codex5: (0.75, 7)",
                     "spearman tier vs resolved: (0.12, 9)",
                     "spearman size vs secs, pytest tasks only: (0.41, 8)",
                     "spearman size vs secs, voluptuous only: (0.77, 4)",
                     "annotator subset n = 6 human vs secs (0.48, 6) est size vs secs (0.39, 6)",
                     "likely files precision 0.83 recall 0.96",
                     "usable codex 5h deltas: 7 of 12",
                     "size agreement est vs human: 4 of 12 | est smaller: 7 | est larger: 1"):
            with self.subTest(line=line):
                self.assertIn(line, out.splitlines())

    def test_no_home_paths_in_the_script(self):
        text = ANALYZE.read_text(encoding="utf-8")
        for needle in ("expanduser", "~/", "/Users/", "log_ref"):
            self.assertNotIn(needle, text)

    def test_records_option(self):
        result = subprocess.run([sys.executable, str(ANALYZE), "--records", str(ROOT / "project-log")],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("n = 12 | influenced != no: 0", result.stdout.splitlines())


if __name__ == "__main__":
    unittest.main()
