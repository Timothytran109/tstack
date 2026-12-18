#!/usr/bin/env python3
"""Check the lead rule inventory and the installed lead template."""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class LeadRules(unittest.TestCase):
    def test_rule_references_exist(self):
        lines = (ROOT / "docs/lead-rules.md").read_text(encoding="utf-8").splitlines()
        header = lines.index("| Rule | Where | Name |")
        rows = [line for line in lines[header + 2:] if line.startswith("|")]
        self.assertTrue(rows, "docs/lead-rules.md has no rule rows")
        for row in rows:
            rule, where, name = (cell.strip() for cell in re.split(r"(?<!\\)\|", row[1:-1]))
            name = name.strip("`")
            with self.subTest(rule=rule):
                self.assertIn(where, ("check", "procedure", "judgment"))
                if where == "procedure":
                    self.assertTrue(name.startswith("procedures/") and (ROOT / name).is_file(), name)
                if where != "check":
                    continue

                script, test = name.split(maxsplit=1)
                source = ROOT / script
                self.assertTrue(script.startswith("scripts/") and source.is_file(), f"Missing script: {script}")
                if source.suffix == ".sh":
                    test_file = source
                    pattern = rf"""(?m)^[ \t]*(?:check|staged)[ \t]+(['"]){re.escape(test)}\1"""
                else:
                    test_file = source.with_name(f"test-{source.name}")
                    pattern = rf"(?m)^[ \t]*def[ \t]+{re.escape(test)}\("
                self.assertTrue(test_file.is_file(), f"Missing test file: {test_file.relative_to(ROOT)}")
                self.assertIsNotNone(re.search(pattern, test_file.read_text(encoding="utf-8")),
                                     f"Missing test {test!r} in {test_file.relative_to(ROOT)}")

    def test_lead_template_matches_except_for_workflow_paths(self):
        lead = (ROOT / ".workflow/LEAD.md").read_bytes().decode("utf-8")
        template = (ROOT / "templates/project/.workflow/LEAD.md").read_bytes().decode("utf-8")
        template = re.sub(r"(?<=[\s`(])~/Projects/tstack/(?=(?:scripts|procedures)/)", "", template)
        self.assertEqual(lead, template)

    def test_lead_links_point_to_existing_headings(self):
        for lead_file in (".workflow/LEAD.md", "templates/project/.workflow/LEAD.md"):
            lead = (ROOT / lead_file).read_text(encoding="utf-8")
            for path, anchor in re.findall(r"\(([^()\s]+\.md)#([^()\s]*)\)", lead):
                with self.subTest(lead=lead_file, link=f"{path}#{anchor}"):
                    target = ROOT / path.removeprefix("~/Projects/tstack/")
                    self.assertTrue(target.is_file(), f"Missing link target: {path}")
                    headings = re.findall(r"(?m)^#{1,6}[ \t]+(.+)$", target.read_text(encoding="utf-8"))
                    slugs = [re.sub(r"[^\w -]", "", heading.lower()).strip().replace(" ", "-")
                             for heading in headings]
                    self.assertIn(anchor, slugs, f"Missing heading #{anchor} in {path}")


if __name__ == "__main__":
    unittest.main()
