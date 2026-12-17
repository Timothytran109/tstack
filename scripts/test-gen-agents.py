#!/usr/bin/env python3
"""Check that the generated agents match their role sources."""

from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().with_name("gen-agents.py")
ROOT = SCRIPT.parent.parent


class GeneratorTests(unittest.TestCase):
    def run_generator(self, script, *args):
        return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True)

    def test_role_outputs_match_checkout(self):
        result = self.run_generator(SCRIPT, "--check")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_reports_changed_and_missing_outputs_without_writing(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = root / "scripts" / SCRIPT.name
            script.parent.mkdir()
            shutil.copyfile(SCRIPT, script)
            shutil.copytree(ROOT / "roles", root / "roles")
            result = self.run_generator(script)
            self.assertEqual(result.returncode, 0, result.stderr)

            changed = Path("agents/claude/builder.md")
            missing = Path("agents/codex/reviewer.toml")
            (root / changed).write_bytes(b"changed\n")
            (root / missing).unlink()
            result = self.run_generator(script, "--check")
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertCountEqual(result.stderr.splitlines(), [
                f"out of date: {changed.as_posix()}", f"out of date: {missing.as_posix()}",
            ])
            self.assertEqual((root / changed).read_bytes(), b"changed\n")
            self.assertFalse((root / missing).exists())

    def test_researcher_permissions(self):
        claude = (ROOT / "agents/claude/researcher.md").read_text(encoding="utf-8")
        metadata = dict(line.split(": ", 1) for line in claude.split("---\n", 2)[1].splitlines())
        self.assertEqual(metadata["tools"], "Read, Grep, Glob, Write, WebSearch, WebFetch")
        self.assertEqual(metadata["disallowedTools"], "Bash, Edit, NotebookEdit")
        self.assertEqual(metadata["model"], "sonnet")
        self.assertEqual(metadata["effort"], "medium")

        codex = (ROOT / "agents/codex/researcher.toml").read_text(encoding="utf-8")
        self.assertIn('model_reasoning_effort = "medium"', codex.splitlines())
        for agent in (claude, codex):
            self.assertIn("Write only under `docs/research/`.", agent)
            self.assertIn("Never edit code or run commands.", agent)


if __name__ == "__main__":
    unittest.main()
