#!/usr/bin/env python3
"""Exercise plan.py against made-up TASKS.md and claims.md files."""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().with_name("plan.py")
HEADER = ("| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |\n"
          "|----|------|---------|------|----------|-------------------------------|---------|------|-----------|\n")


class Plan(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.tasks = self.root / "TASKS.md"
        self.claims = self.root / "claims.md"

    def write(self, rows, claims):
        """rows: (id, depends, tier, critical); claims: {id: "glob, glob"}."""
        table = "".join(f"| {i} | work | {d} | {t} | {c} |  |  |  |  |\n" for i, d, t, c in rows)
        self.tasks.write_text("# Tasks\n\n" + HEADER + table, encoding="utf-8")
        lines = ["# Claims", "ALWAYS | .workflow/HANDOFF.md, project-log/"]
        lines += [f"{task} | {globs}" for task, globs in claims.items()]
        self.claims.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def run_plan(self, *args, status=0):
        result = subprocess.run([sys.executable, str(SCRIPT), "--tasks", str(self.tasks),
                                 "--claims", str(self.claims), *args], capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def plan(self):
        result = json.loads(self.run_plan("--json").stdout)
        return {task["id"]: task for task in result["tasks"]}, result["waves"]

    def test_direct(self):
        self.write([("T-1", "", 1, "no")], {"T-1": "src/a.py, tests/test_a.py"})
        tasks, waves = self.plan()
        self.assertEqual(tasks["T-1"]["path"], "direct")
        self.assertIn("the lead does it", tasks["T-1"]["reason"])
        self.assertEqual(waves, [["T-1"]])

    def test_single_builder(self):
        self.write([("T-1", "", 1, "no"), ("T-2", "", 2, "no")],
                   {"T-1": "README.md", "T-2": "src/a.py"})
        tasks, _ = self.plan()
        self.assertEqual(tasks["T-1"]["path"], "direct")
        self.assertEqual(tasks["T-2"]["path"], "single")
        self.assertEqual(tasks["T-2"]["reason"], "tier 2; the only delegated task")
        self.assertEqual(tasks["T-2"]["review"], "required (tier 2 or 3)")

    def test_parallel_builders(self):
        self.write([("T-1", "", 1, "no"), ("T-2", "", 1, "no")], {"T-1": "src/a/**", "T-2": "src/b/**"})
        tasks, waves = self.plan()
        self.assertEqual([tasks[t]["path"] for t in ("T-1", "T-2")], ["parallel", "parallel"])
        self.assertIn("claim has a pattern (src/a/**)", tasks["T-1"]["reason"])
        self.assertEqual(waves, [["T-1", "T-2"]])

    def test_dependency_chain_and_independent_task(self):
        self.write([("A", "", 2, "no"), ("B", "A", 2, "no"), ("C", "B", 2, "no"), ("D", "", 2, "no")],
                   {"A": "src/a/**", "B": "src/b/**", "C": "src/c/**", "D": "src/d/**"})
        tasks, waves = self.plan()
        self.assertEqual(waves, [["A", "D"], ["B"], ["C"]])
        self.assertEqual([tasks[t]["path"] for t in "ABC"], ["dependency"] * 3)
        self.assertEqual(tasks["D"]["path"], "parallel")
        self.assertEqual(tasks["C"]["reason"], "tier 2; wave 3 (after B)")

    def test_small_critical_task_is_never_direct(self):
        self.write([("T-1", "", 0, "yes")], {"T-1": "src/pay.py"})
        tasks, _ = self.plan()
        self.assertEqual(tasks["T-1"]["path"], "single")
        self.assertTrue(tasks["T-1"]["reason"].startswith("critical;"))
        self.assertIn("Claude reviews", tasks["T-1"]["review"])

    def test_three_named_files_are_not_direct(self):
        self.write([("T-1", "", 1, "no")], {"T-1": "a.py, b.py, c.py"})
        tasks, _ = self.plan()
        self.assertEqual(tasks["T-1"]["reason"], "claim lists 3 files; the only delegated task")

    def test_overlapping_claims_go_to_different_waves(self):
        self.write([("T-1", "", 2, "no"), ("T-2", "", 2, "no")], {"T-1": "src/**", "T-2": "src/shop/cart.py"})
        tasks, waves = self.plan()
        self.assertEqual(waves, [["T-1"], ["T-2"]])
        self.assertEqual(tasks["T-2"]["shares_files_with"], ["T-1"])
        self.assertIn("shares files with T-1", tasks["T-2"]["reason"])

    def test_overlap_follows_a_stated_dependency(self):
        self.write([("T-1", "T-2", 2, "no"), ("T-2", "", 2, "no")], {"T-1": "src/**", "T-2": "src/x.py"})
        _, waves = self.plan()
        self.assertEqual(waves, [["T-2"], ["T-1"]])

    def test_always_line_does_not_count_as_overlap(self):
        self.write([("T-1", "", 2, "no"), ("T-2", "", 2, "no")], {"T-1": "a/**", "T-2": "b/**"})
        _, waves = self.plan()
        self.assertEqual(waves, [["T-1", "T-2"]])

    def test_cycle_and_unknown_dependency_exit_two(self):
        self.write([("T-1", "T-2", 2, "no"), ("T-2", "T-1", 2, "no")], {"T-1": "a/**", "T-2": "b/**"})
        self.assertIn("dependency cycle among: T-1, T-2", self.run_plan(status=2).stderr)
        self.write([("T-1", "T-9", 2, "no")], {"T-1": "a/**"})
        self.assertIn("unknown dependency: T-1 -> T-9", self.run_plan(status=2).stderr)

    def test_bad_rows_exit_two(self):
        for rows, claims, message in (
                ([("T-1", "", "", "no")], {"T-1": "a.py"}, "T-1: Tier must be 0 to 3"),
                ([("T-1", "", 1, "maybe")], {"T-1": "a.py"}, "T-1: Critical must be yes or no"),
                ([("T-1", "", 1, "no")], {}, "T-1: no claim"),
                ([("T-1", "", 1, "no"), ("T-1", "", 1, "no")], {"T-1": "a.py"}, "duplicate task IDs: T-1")):
            with self.subTest(message=message):
                self.write(rows, claims)
                self.assertIn(message, self.run_plan(status=2).stderr)

    def test_old_tasks_table_asks_for_an_update(self):
        self.tasks.write_text("| ID | What | Owner | Folders | Zone | Done when |\n|--|--|--|--|--|--|\n"
                              "| T-1 | x | | | | |\n", encoding="utf-8")
        self.claims.write_text("T-1 | a.py\n", encoding="utf-8")
        self.assertIn("no Depends column", self.run_plan(status=2).stderr)

    def test_same_input_same_output(self):
        self.write([("A", "", 2, "no"), ("B", "A", 1, "no"), ("C", "", 1, "no")],
                   {"A": "src/**", "B": "docs/x.md", "C": "src/y.py"})
        first, second = self.run_plan().stdout, self.run_plan().stdout
        self.assertEqual(first, second)
        self.assertTrue(first.endswith("Waves:\n  1: A\n  2: B, C\n"), first)

    def test_template_tasks_file_parses(self):
        template = SCRIPT.parents[1] / "templates" / "project" / ".workflow" / "TASKS.md"
        self.claims.write_text("T-1 | a.py\n", encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), "--tasks", str(template),
                                 "--claims", str(self.claims)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("T-1: Tier must be 0 to 3", result.stderr)


if __name__ == "__main__":
    unittest.main()
