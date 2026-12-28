#!/usr/bin/env python3
"""Check that the generated agents match their role sources."""

from pathlib import Path
import re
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

    def test_codex_output_is_valid_toml_for_backslashes_and_triple_quotes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = root / "scripts" / SCRIPT.name
            script.parent.mkdir()
            shutil.copyfile(SCRIPT, script)
            shutil.copytree(ROOT / "roles", root / "roles")
            role = root / "roles" / "builder.md"
            role.write_text(
                role.read_text(encoding="utf-8")
                + 'Match paths like src\\data with the pattern \\d+ and quote """text""".\n',
                encoding="utf-8",
            )
            result = self.run_generator(script)
            self.assertEqual(result.returncode, 0, result.stderr)
            toml = (root / "agents/codex/builder.toml").read_text(encoding="utf-8")
            start = toml.index("developer_instructions = ") + len("developer_instructions = ")
            delimiter = toml[start:start + 3]
            self.assertIn(delimiter, ('"""', "'''"))
            body = toml[start + 3:toml.rindex(delimiter + "\n")]
            if delimiter == '"""':
                # TOML basic strings allow only these escapes; drop them, then nothing may remain
                # that is a bare backslash or an early end of the string.
                body = re.sub(r'\\(?:[btnfr"\\]|u[0-9A-Fa-f]{4}|U[0-9A-Fa-f]{8})', "", body)
                self.assertNotIn("\\", body)
            self.assertNotIn(delimiter, body)

    def test_rejects_triple_single_quotes_in_role_body(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            script = root / "scripts" / SCRIPT.name
            script.parent.mkdir()
            shutil.copyfile(SCRIPT, script)
            shutil.copytree(ROOT / "roles", root / "roles")
            role = root / "roles" / "reviewer.md"
            role.write_text(
                role.read_text(encoding="utf-8") + "Quote '''text'''.\n",
                encoding="utf-8",
            )
            for args in ((), ("--check",)):
                with self.subTest(args=args):
                    result = self.run_generator(script, *args)
                    self.assertEqual(result.returncode, 1, result.stderr)
                    self.assertIn("roles/reviewer.md", result.stderr)
                    self.assertIn("contains triple single quotes (''')", result.stderr)
                    self.assertFalse((root / "agents").exists())

    def test_researcher_permissions(self):
        claude = (ROOT / "agents/claude/researcher.md").read_text(encoding="utf-8")
        metadata = dict(line.split(": ", 1) for line in claude.split("---\n", 2)[1].splitlines())
        self.assertEqual(metadata["tools"], "Read, Grep, Glob, Write, WebSearch, WebFetch")
        self.assertEqual(metadata["disallowedTools"], "Bash, Edit, NotebookEdit")
        self.assertEqual(metadata["model"], "sonnet")
        self.assertEqual(metadata["effort"], "low")

        codex = (ROOT / "agents/codex/researcher.toml").read_text(encoding="utf-8")
        self.assertIn('model_reasoning_effort = "low"', codex.splitlines())
        for agent in (claude, codex):
            self.assertIn("Write only under `docs/research/`.", agent)
            self.assertIn("Never edit code or run commands.", agent)

    def test_claude_builder_runs_the_guard_before_edits_and_commands(self):
        claude = (ROOT / "agents/claude/builder.md").read_text(encoding="utf-8")
        front_matter = claude.split("---\n", 2)[1]
        self.assertIn('- matcher: "Edit|Write|NotebookEdit|Bash"', front_matter)
        self.assertIn('command: "python3 ~/Projects/tstack/scripts/builder-guard.py"', front_matter)
        self.assertIn("onFailure: block", front_matter)
        self.assertTrue((ROOT / "scripts/builder-guard.py").is_file())

    def test_builder_checkpoint_rules_match_across_providers(self):
        claude = (ROOT / "agents/claude/builder.md").read_text(encoding="utf-8")
        codex = (ROOT / "agents/codex/builder.toml").read_text(encoding="utf-8")
        claude_rules = claude[claude.index("\n- Edit the files"):].strip()
        codex_rules = codex[codex.index("\n- Edit the files"):codex.rindex("'''")].strip()
        self.assertEqual(claude_rules, codex_rules)
        for rule in ("Work on `feat/<task-id>`", "Commit the checkpoint only when they pass",
                     "Keep the pre-commit hook enabled", "Never amend", "push, or commit on another branch",
                     'under "Outside claim" with why and leave it unstaged'):
            self.assertIn(rule, claude_rules)


if __name__ == "__main__":
    unittest.main()
