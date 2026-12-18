#!/usr/bin/env python3
"""Exercise check-upstream.py with a fake fetch; no network."""
import contextlib
import importlib.util
import io
import json
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().with_name("check-upstream.py")
spec = importlib.util.spec_from_file_location("check_upstream", SCRIPT)
check_upstream = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_upstream)

RAW = "https://example.test/SKILL.md"
NPM = "https://registry.npmjs.org/@scope%2Ftool/latest"


class CheckUpstream(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.responses = {}
        original = check_upstream.fetch
        self.addCleanup(setattr, check_upstream, "fetch", original)
        check_upstream.fetch = self.fake_fetch

    def fake_fetch(self, url):
        if url not in self.responses:
            raise OSError(f"no network in tests: {url}")
        return self.responses[url]

    def skill(self, name, check, files=None):
        folder = self.root / "skills" / name
        folder.mkdir(parents=True)
        (folder / "UPSTREAM.md").write_text(f"# Upstream\n- Source: x\n{check}\n", encoding="utf-8")
        for file, data in (files or {}).items():
            (folder / file).write_bytes(data)

    def run_check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = check_upstream.main(["--root", str(self.root)])
        return code, out.getvalue().splitlines()

    def test_all_current(self):
        self.skill("a", f"- Check: file SKILL.md {RAW}", {"SKILL.md": b"same\r\n"})
        self.skill("b", "- Check: npm @scope/tool 1.0.0")
        self.responses = {RAW: b"same\n", NPM: json.dumps({"version": "1.0.0"}).encode()}
        code, lines = self.run_check()
        self.assertEqual(code, 0)
        self.assertEqual(lines, ["a: current: SKILL.md matches upstream",
                                 "b: current: @scope/tool 1.0.0 is the latest"])

    def test_updates_are_reported(self):
        self.skill("a", f"- Check: file SKILL.md {RAW}", {"SKILL.md": b"old\n"})
        self.skill("b", "- Check: npm @scope/tool 1.0.0")
        self.responses = {RAW: b"new\n", NPM: json.dumps({"version": "1.1.0"}).encode()}
        code, lines = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(lines, [f"a: update: SKILL.md changed upstream: {RAW}",
                                 "b: update: @scope/tool 1.0.0 -> 1.1.0"])

    def test_errors_do_not_stop_other_checks(self):
        self.skill("a", "- Source only, no check line")
        self.skill("b", f"- Check: file SKILL.md {RAW}", {"SKILL.md": b"x"})
        self.skill("c", "- Check: npm @scope/tool 1.0.0")
        self.responses = {NPM: json.dumps({"version": "1.0.0"}).encode()}
        code, lines = self.run_check()
        self.assertEqual(code, 2)
        self.assertEqual(lines[0], "a: error: no '- Check:' line in UPSTREAM.md")
        self.assertTrue(lines[1].startswith("b: error: check failed: no network in tests"))
        self.assertEqual(lines[2], "c: current: @scope/tool 1.0.0 is the latest")

    def test_files_are_left_unchanged(self):
        self.skill("a", f"- Check: file SKILL.md {RAW}", {"SKILL.md": b"old\n"})
        self.responses = {RAW: b"new\n"}
        self.run_check()
        self.assertEqual((self.root / "skills" / "a" / "SKILL.md").read_bytes(), b"old\n")

    def test_this_repository_has_a_check_line_for_every_copied_skill(self):
        root = SCRIPT.parents[1]
        for upstream in sorted((root / "skills").glob("*/UPSTREAM.md")):
            match = check_upstream.CHECK.search(upstream.read_text(encoding="utf-8"))
            self.assertIsNotNone(match, upstream)
            if match.group(1) == "file":
                self.assertTrue((upstream.parent / match.group(2)).is_file(), upstream)


if __name__ == "__main__":
    unittest.main()
