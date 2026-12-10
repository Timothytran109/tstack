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
                                 "--claims", str(self.claims), "--root", str(self.root), *args],
                                capture_output=True, text=True)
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

    def test_overlap_constraints_do_not_create_a_cycle(self):
        self.write([("T-1", "T-3", 2, "no"), ("T-2", "", 2, "no"), ("T-3", "", 2, "no")],
                   {"T-1": "x.py", "T-2": "x.py, y.py", "T-3": "y.py"})
        tasks, waves = self.plan()
        self.assertEqual(waves, [["T-3"], ["T-1"], ["T-2"]])
        self.assertEqual(tasks["T-2"]["shares_files_with"], ["T-1", "T-3"])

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

    def test_fresh_template_has_an_empty_plan(self):
        template = SCRIPT.parents[1] / "templates" / "project" / ".workflow"
        self.tasks.write_bytes((template / "TASKS.md").read_bytes())
        self.claims.write_bytes((template / "claims.md").read_bytes())
        self.assertEqual(json.loads(self.run_plan("--json").stdout), {"tasks": [], "waves": []})

    def project(self):
        """A git project with AGENTS.md, a spec, and a built dependency branch feat/T-1."""
        root = self.root / "project"
        (root / "docs" / "specs").mkdir(parents=True)
        git = ["git", "-C", str(root), "-c", "user.email=t@example.com", "-c", "user.name=t",
               "-c", "core.hooksPath=/dev/null"]
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        (root / "AGENTS.md").write_text("# Rules\n\nCommands: test `make test` · lint none\n", encoding="utf-8")
        (root / "docs" / "specs" / "cart.md").write_text(
            "# Spec: cart\n\n## Acceptance criteria\n1. Totals add up.\n\n## Relevant files\nsrc/money.py\n\n"
            "## Tests\ntests/test_cart.py\n", encoding="utf-8")
        subprocess.run([*git, "add", "-A"], check=True)
        subprocess.run([*git, "commit", "-qm", "init"], check=True)
        subprocess.run([*git, "branch", "feat/T-1"], check=True)
        commit = subprocess.run([*git, "rev-parse", "--short", "feat/T-1"], capture_output=True,
                                text=True, check=True).stdout.strip()
        return root, commit

    def test_brief_has_every_field(self):
        root, commit = self.project()
        self.tasks.write_text("# Tasks\n\n" + HEADER +
                              "| T-1 | money | | 2 | no | | | | |\n"
                              "| T-2 | cart, see docs/specs/cart.md | T-1 | 2 | no | | | | |\n", encoding="utf-8")
        self.claims.write_text("ALWAYS | project-log/\nT-1 | src/money.py, x.py, y.py\nT-2 | src/cart/**\n",
                               encoding="utf-8")
        text = self.run_plan("--root", str(root), "--brief", "T-2").stdout
        self.assertEqual(text.splitlines(), [
            "Task: T-2 (Dependency-aware builders, wave 2)",
            "Spec: docs/specs/cart.md",
            "Claimed files: src/cart/**",
            "Always allowed: project-log/",
            "Relevant files (read these first): src/money.py",
            f"Depends on: T-1 (feat/T-1 at {commit})",
            "Acceptance criteria:",
            "1. Totals add up.",
            "Tests: run `make test` before you report.",
            "Spec tests: tests/test_cart.py",
            "Retries: If the same failure happens twice, or the task takes about 2x its estimate, stop and "
            "report with the Task Report. The lead then calls the rescuer once.",
        ])

    def test_brief_says_missing_instead_of_guessing(self):
        root, _ = self.project()
        self.write([("T-1", "", 2, "no"), ("T-3", "T-1", 2, "no")], {"T-1": "a/**", "T-3": "b/**"})
        lines = self.run_plan("--root", str(root), "--brief", "T-3").stdout.splitlines()
        self.assertIn("Spec: missing (put the spec path in the What column)", lines)
        self.assertIn("Relevant files (read these first): missing", lines)
        self.assertIn("Spec tests: missing", lines)
        self.assertEqual(lines[lines.index("Acceptance criteria:") + 1], "missing")
        (root / "AGENTS.md").unlink()
        self.assertIn("Tests: run `missing (no AGENTS.md)` before you report.",
                      self.run_plan("--root", str(root), "--brief", "T-3").stdout.splitlines())
        self.assertIn("T-9: not in TASKS.md", self.run_plan("--root", str(root), "--brief", "T-9", status=2).stderr)

    def test_brief_names_an_unbuilt_dependency(self):
        root, _ = self.project()
        self.write([("T-5", "", 2, "no"), ("T-6", "T-5", 2, "no")], {"T-5": "a/**", "T-6": "b/**"})
        self.assertIn("Depends on: T-5 (feat/T-5: branch not found)",
                      self.run_plan("--root", str(root), "--brief", "T-6").stdout.splitlines())

    def test_archived_dependency_does_not_block_the_next_wave(self):
        root, commit = self.project()
        log = root / "project-log" / "tasks.md"
        log.parent.mkdir()
        log.write_text("# Finished tasks\n\n| ID | What |\n|----|------|\n| T-1 | money |\n", encoding="utf-8")
        self.write([("T-2", "T-1", 2, "no")], {"T-2": "src/cart.py"})

        plan = json.loads(self.run_plan("--root", str(root), "--json").stdout)
        self.assertEqual(plan["waves"], [["T-2"]])
        self.assertEqual(plan["tasks"][0]["depends"], ["T-1"])
        brief = self.run_plan("--root", str(root), "--brief", "T-2").stdout
        self.assertIn(f"Depends on: T-1 (completed on feat/T-1 at {commit})", brief.splitlines())

        subprocess.run(["git", "-C", str(root), "branch", "-d", "feat/T-1"], check=True, capture_output=True)
        brief = self.run_plan("--root", str(root), "--brief", "T-2").stdout
        self.assertIn("Depends on: T-1 (completed, see project-log/tasks.md)", brief.splitlines())

        self.write([("T-2", "T-9", 2, "no")], {"T-2": "src/cart.py"})
        self.assertIn("unknown dependency: T-2 -> T-9", self.run_plan("--root", str(root), status=2).stderr)


class Templates(unittest.TestCase):
    ROOT = SCRIPT.parents[1] / "templates" / "project"

    def test_lead_names_the_new_steps_and_keeps_retry_rules(self):
        lead = (self.ROOT / ".workflow" / "LEAD.md").read_text(encoding="utf-8")
        for needle in ("scripts/plan.py", "plan.py --brief", "--check-range", "runs.csv",
                       "project-log/handoffs.md", "`tests`", "`verdict` is the AI review only",
                       "After two failures or about 2x the estimate, call the rescuer",
                       "once, on Sonnet high or Sol high", "Only after a yes, run one more rescue"):
            with self.subTest(needle=needle):
                self.assertIn(needle, lead)

    def test_log_and_runs_headers(self):
        log = (self.ROOT / ".workflow" / "log.csv").read_text(encoding="utf-8").splitlines()[0].split(",")
        self.assertEqual(log[-7:], ["path", "path_reason", "tests",
                                    "started_at", "ended_at", "elapsed_seconds", "agent_seconds"])
        self.assertIn("verdict", log)
        runs = (self.ROOT / ".workflow" / "runs.csv").read_text(encoding="utf-8").splitlines()[0]
        self.assertEqual(runs, "date,task_id,role,agent,attempt,minutes,tokens,result,"
                               "started_at,ended_at,seconds,provider,model,effort,session_id,"
                               "input_tokens,cached_input_tokens,cache_write_tokens,output_tokens,"
                               "reasoning_tokens,token_source")
        self.assertTrue((self.ROOT / "project-log" / "handoffs.md").is_file())

    def test_spec_template_has_brief_sections(self):
        spec = (self.ROOT / "docs" / "specs" / "SPEC-TEMPLATE.md").read_text(encoding="utf-8")
        for heading in ("## Acceptance criteria", "## Relevant files", "## Depends on", "## Tests"):
            self.assertIn(heading, spec)


if __name__ == "__main__":
    unittest.main()
