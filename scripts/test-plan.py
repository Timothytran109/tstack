#!/usr/bin/env python3
"""Exercise plan.py against made-up TASKS.md and claims.md files."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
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

    def test_mode_delegates_code_and_keeps_dependency_waves(self):
        self.write([("T-1", "", 0, "no"), ("T-2", "T-1", 1, "no"), ("T-3", "", 0, "no"),
                    ("T-4", "", 3, "yes"), ("T-5", "", 0, "no"), ("T-6", "", 0, "no"),
                    ("T-7", "", 0, "no")],
                   {"T-1": "a.py", "T-2": "a.py, b.md", "T-3": "guide.md", "T-4": "c.py",
                    "T-5": "docs/*.md", "T-6": "", "T-7": "folder.md"})
        (self.root / "folder.md").mkdir()
        ordinary, waves = self.plan()
        (self.root / "AGENTS.md").write_bytes(b"Full Self-Coding: on\r\n")
        tasks, enabled_waves = self.plan()
        self.assertEqual(enabled_waves, waves)
        self.assertEqual(tasks["T-2"]["shares_files_with"], ["T-1"])
        self.assertEqual(tasks["T-3"], ordinary["T-3"])
        for task_id in ("T-1", "T-2", "T-4", "T-5", "T-6", "T-7"):
            with self.subTest(task=task_id):
                self.assertEqual(tasks[task_id]["path"],
                                 "dependency" if task_id in ("T-1", "T-2") else "parallel")
                self.assertIn("other provider than the builder", tasks[task_id]["review"])
        self.assertIn(tasks["T-1"]["review"], self.run_plan().stdout)
        brief = self.run_plan("--brief", "T-1").stdout
        self.assertIn("Dependency-aware builders", brief)
        self.assertIn(tasks["T-1"]["review"], brief)

    def test_mode_preserves_probe_plan_and_brief(self):
        self.write([("T-1", "", 1, "no"), ("T-2", "", 1, "yes"), ("T-3", "", 1, "no")],
                   {"T-1": "src/a.py", "T-2": "src/b.py", "T-3": "src/c.py"})
        self.tasks.write_bytes(self.tasks.read_bytes().replace(b"| work |", b"| Probe docs/specs/a.md |", 2))
        agents = self.root / "AGENTS.md"
        commands = "Commands: test `make test`\n"
        agents.write_text(commands, encoding="utf-8")
        ordinary_plan = self.run_plan().stdout.splitlines()[:4]
        calls = (("--brief", "T-1"), ("--brief", "T-2"))
        ordinary = [self.run_plan(*args).stdout for args in calls]
        agents.write_text(commands + "Full Self-Coding: on\n", encoding="utf-8")
        self.assertEqual(self.run_plan().stdout.splitlines()[:4], ordinary_plan)
        for args, output in zip(calls, ordinary):
            with self.subTest(args=args):
                self.assertEqual(self.run_plan(*args).stdout, output)

    def test_planner_and_router_agree_on_the_committed_project_switch(self):
        project = self.root / "project"
        home = self.root / "home"
        home.mkdir()
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        env.update(HOME=str(home), USERPROFILE=str(home), XDG_CONFIG_HOME=str(home),
                   GIT_CONFIG_NOSYSTEM="1", GIT_CEILING_DIRECTORIES=str(self.root),
                   USAGE_DIR=str(home), CODEX_SESSIONS_DIR=str(home / "sessions"))
        now = int(time.time())
        (home / "claude-limits.json").write_text(json.dumps({
            window: {"used_percentage": 20, "captured_at": now, "resets_at": now + 3600}
            for window in ("five_hour", "seven_day")
        }), encoding="utf-8")

        def run(*args, cwd=self.root):
            return subprocess.run(args, cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout

        run("git", "init", "-qb", "feature/test", str(project))
        (project / "sub").mkdir()
        (project / "sub" / "AGENTS.md").write_text("Full Self-Coding: on\n", encoding="utf-8")
        (project / ".workflow").mkdir()
        self.write([("T-1", "", 1, "no")], {"T-1": "a.py"})
        for path in (self.tasks, self.claims):
            (project / ".workflow" / path.name).write_bytes(path.read_bytes())
        for value, expected in (("on", ("single", "auto")), ("off", ("direct", "card"))):
            with self.subTest(value=value):
                (project / "AGENTS.md").write_text(f"Full Self-Coding: {value}\n", encoding="utf-8")
                run("git", "add", ".", cwd=project)
                run("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
                    "commit", "-qm", value, cwd=project)
                clone = self.root / f"clone-{value}"
                run("git", "clone", "-q", str(project), str(clone))
                for folder in (project / "sub", clone / "sub"):
                    plan = json.loads(run(sys.executable, str(SCRIPT), "--json", cwd=folder))
                    route = json.loads(run(sys.executable, str(SCRIPT.with_name("route.py")), "--json",
                                           "--tier", "1", "--pick", "codex", cwd=folder))
                    self.assertEqual((plan["tasks"][0]["path"], route["result"]), expected)
        linked = self.root / "linked"
        run("git", "worktree", "add", "-qb", "feature/linked", str(linked), "HEAD~1", cwd=project)
        plan = json.loads(run(sys.executable, str(SCRIPT), "--json", cwd=linked / "sub"))
        self.assertEqual(plan["tasks"][0]["path"], "single")
        unrelated = self.root / "unrelated"
        run("git", "init", "-qb", "feature/unrelated", str(unrelated))
        plan = json.loads(run(sys.executable, str(SCRIPT), "--json", "--tasks", str(self.tasks),
                              "--claims", str(self.claims), cwd=unrelated))
        self.assertEqual(plan["tasks"][0]["path"], "direct")

    def test_review_line_names_the_leads_own_code(self):
        self.write([("T-1", "", 0, "no"), ("T-2", "", 1, "no"), ("T-3", "", 1, "no"), ("T-4", "", 0, "no"),
                    ("T-5", "", 1, "no"), ("T-6", "", 2, "no"), ("T-7", "", 0, "yes")],
                   {"T-1": "a.py", "T-2": "b.py", "T-3": "c.md, D.MD", "T-4": "src/**",
                    "T-5": "docs/**", "T-6": "e.md", "T-7": "f.md"})
        tasks, _ = self.plan()
        own = "required (the lead's own code)"
        other = "as LEAD.md says for tier 0 and 1"
        mine = other + "; required if you do it yourself"
        self.assertEqual({task: tasks[task]["review"] for task in tasks}, {
            "T-1": own + ", unless logged as small: <reason>", "T-2": own,
            "T-3": "not required (documentation only)", "T-4": mine, "T-5": mine,
            "T-6": "required (tier 2 or 3)", "T-7": "required (critical: Sol high builds, Claude reviews)"})
        self.write([("T-1", "", 1, "no")], {"T-1": "a.md, b.md, c.md"})
        self.assertEqual(self.plan()[0]["T-1"]["review"], other)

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
        self.assertEqual(json.loads(self.run_plan("--json").stdout), {"tasks": [], "waves": [], "uncovered_criteria": {}})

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
                              "| T-2 | cart, see docs/specs/cart.md | T-1 | 2 | no | | | | criterion 1 |\n", encoding="utf-8")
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

    def brief_check_project(self):
        root, _ = self.project()
        self.tasks.write_text(HEADER + "| T-1 | docs/specs/cart.md | | 2 | no | | | | criterion 1 |\n",
                              encoding="utf-8")
        self.claims.write_text("T-1 | src/cart.py\n", encoding="utf-8")
        return root

    def test_brief_check_is_silent_for_a_complete_brief(self):
        root = self.brief_check_project()
        result = self.run_plan("--root", str(root), "--brief", "T-1", "--check")
        self.assertEqual((result.stdout, result.stderr), ("", ""))

    def test_brief_check_lists_missing_sections_and_test_command(self):
        root = self.brief_check_project()
        (root / "docs/specs/cart.md").write_text(
            "## Relevant files\n\n## Acceptance criteria\n\n## Tests\n", encoding="utf-8")
        agents = root / "AGENTS.md"
        for content in ("# Rules\n", "Commands: test `   `\n", "Commands: test `<TEST_CMD>`\n"):
            with self.subTest(content=content):
                agents.write_text(content, encoding="utf-8")
                result = self.run_plan("--root", str(root), "--brief", "T-1", "--check", status=1)
                self.assertEqual(result.stdout.splitlines(), [
                    "Relevant files (read these first): missing",
                    "missing",
                    "Tests: run `missing` before you report.",
                    "Spec tests: missing",
                ])
                self.assertEqual(result.stderr, "")

    def test_brief_check_lists_missing_spec_and_agents(self):
        root = self.brief_check_project()
        (root / "docs/specs/cart.md").unlink()
        (root / "AGENTS.md").unlink()
        for spec in ("docs/specs/cart.md", ""):
            with self.subTest(spec=spec):
                self.tasks.write_text(HEADER + f"| T-1 | cart {spec} | | 2 | no | | | | |\n", encoding="utf-8")
                result = self.run_plan("--root", str(root), "--brief", "T-1", "--check", status=1)
                spec_line = ("Spec: docs/specs/cart.md (missing: file not found)" if spec else
                             "Spec: missing (put the spec path in the What column)")
                self.assertEqual(result.stdout.splitlines(), [
                    spec_line,
                    "Relevant files (read these first): missing",
                    "missing",
                    "Tests: run `missing (no AGENTS.md)` before you report.",
                    "Spec tests: missing",
                ])

    def test_brief_check_lists_uncovered_criteria(self):
        root = self.brief_check_project()
        spec = root / "docs/specs/cart.md"
        spec.write_text(spec.read_text(encoding="utf-8").replace(
            "1. Totals add up.", "1. Totals add up.\n2. Taxes are included."), encoding="utf-8")
        result = self.run_plan("--root", str(root), "--brief", "T-1", "--check", status=1)
        self.assertEqual(result.stdout, "Criteria coverage: missing: docs/specs/cart.md criteria 2 are in no task's "
                         "Done when column; add them to a task\n")

    def test_brief_check_accepts_missing_as_spec_prose(self):
        root = self.brief_check_project()
        (root / "docs/specs/cart.md").write_text(
            "## Relevant files\nmissing\n\n## Acceptance criteria\n1. Totals add up.\nmissing\n\n"
            "## Tests\nmissing: values are rejected\n", encoding="utf-8")
        result = self.run_plan("--root", str(root), "--brief", "T-1", "--check")
        self.assertEqual((result.stdout, result.stderr), ("", ""))

    def test_brief_check_reports_plan_errors(self):
        root = self.brief_check_project()
        result = self.run_plan("--root", str(root), "--brief", "T-9", "--check", status=2)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "plan.py: T-9: not in TASKS.md\n")

    def test_refuses_to_plan_or_brief_from_a_task_branch(self):
        root, _ = self.project()
        self.write([("T-1", "", 2, "no")], {"T-1": "a/**"})
        subprocess.run(["git", "-C", str(root), "checkout", "-q", "feat/T-1"], check=True)
        for args in ((), ("--json",), ("--brief", "T-1")):
            error = self.run_plan("--root", str(root), *args, status=2).stderr
            self.assertIn("branch feat/T-1 is a task branch; plan and brief from a feature/<name> branch", error)
        subprocess.run(["git", "-C", str(root), "checkout", "-q", "-b", "feature/cart"], check=True)
        self.assertIn("Waves:", self.run_plan("--root", str(root)).stdout)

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

    def test_a_task_id_already_archived_is_refused(self):
        root, _ = self.project()
        log = root / "project-log" / "tasks.md"
        log.parent.mkdir()
        log.write_text("# Finished tasks\n\n| ID | What |\n|----|------|\n| T-1 | money |\n", encoding="utf-8")
        self.write([("T-1", "", 1, "no"), ("T-2", "", 1, "no")], {"T-1": "a/**", "T-2": "b/**"})
        for args in ((), ("--brief", "T-2")):
            with self.subTest(args=args):
                error = self.run_plan("--root", str(root), *args, status=2).stderr
                self.assertIn("task ID already used in project-log/tasks.md: T-1", error)


class Archive(unittest.TestCase):
    """plan.py --archive moves merged tasks and releases their claims (Phase 5, T-20)."""
    FINISHED = ("# Finished tasks\n\n| ID | What | Owner (provider/model/effort) | Folders | Zone | Done when |\n"
                "|----|------|-------------------------------|---------|------|-----------|\n"
                "| T-1 | old | lead | src/ | none | done |\n\nNotes stay here.\n")
    LOG = "date,task_id,tokens_claude,verdict\n"
    RUNS = "date,task_id,role,tokens\n"
    CLAIMS = "# Claims\nALWAYS | .workflow/HANDOFF.md, project-log/\nT-2 | src/a.py\nT-3 | src/b.py\n# T-2 | comment kept\n"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        (self.root / ".workflow").mkdir()
        (self.root / "project-log").mkdir()
        self.tasks = self.root / ".workflow" / "TASKS.md"
        self.claims = self.root / ".workflow" / "claims.md"
        self.finished = self.root / "project-log" / "tasks.md"
        self.tasks.write_text("# Tasks\n\n" + HEADER
                              + "| T-2 | build a | T-1 | 1 | no | codex | src/ | none | tests pass |\n"
                              + "| T-3 | build b | T-2 | 1 | no | claude | src/ | none | tests pass |\n", encoding="utf-8")
        self.claims.write_text(self.CLAIMS, encoding="utf-8")
        self.finished.write_text(self.FINISHED, encoding="utf-8")
        self.log = self.root / ".workflow" / "log.csv"
        self.runs = self.root / ".workflow" / "runs.csv"
        self.log.write_text(self.LOG + "2026-12-20,T-2,unavailable,PASS\n2026-12-20,T-3,unavailable,PASS\n", encoding="utf-8")
        self.runs.write_text(self.RUNS + "2026-12-20,T-2,lead,unavailable\n2026-12-20,T-3,lead,unavailable\n",
                             encoding="utf-8")
        self.git("init", "-q", "-b", "feature/x")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "base")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                       cwd=self.root, check=True, capture_output=True)

    def archive(self, task, *extra, status=0):
        result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--archive", task, *extra],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stderr)
        return result

    def snapshot(self):
        return [p.read_bytes() for p in (self.tasks, self.claims, self.finished, self.log, self.runs)]

    def merged_branch(self, task):
        self.git("checkout", "-q", "-b", f"feat/{task}")
        (self.root / "src").mkdir(exist_ok=True)
        (self.root / "src" / f"{task}.py").write_text("x = 1\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", task)
        self.git("checkout", "-q", "feature/x")
        self.git("merge", "-q", "--no-ff", "-m", "merge", f"feat/{task}")

    def test_builder_task_without_run_or_override_is_refused(self):
        self.merged_branch("T-2")
        self.claims.write_text(self.CLAIMS.replace("src/a.py", "a, b, c"), encoding="utf-8")
        self.log.write_text("task_id,path,path_reason\nT-2,direct,no override: tiny\n"
                            "T-3,single,override: tiny\n", encoding="utf-8")
        with self.runs.open("a", encoding="utf-8") as runs:
            runs.write("2026-12-20,T-2,reviewer,10\n2026-12-20,T-3,builder,10\n")
        before = self.snapshot()
        error = self.archive("T-2", status=2).stderr
        self.assertIn("delegate", error)
        self.assertIn("override: <reason>", error)
        self.assertIn("path_reason", error)
        self.assertEqual(self.snapshot(), before)

    def test_high_tier_needs_a_run_or_override_even_without_a_branch(self):
        self.tasks.write_bytes(self.tasks.read_bytes().replace(b"T-1 | 1 |", b"T-1 | 2 |"))
        before = self.snapshot()
        self.assertIn("override:", self.archive("T-2", "--no-branch", status=2).stderr)
        self.assertEqual(self.snapshot(), before)

    def test_logged_override_allows_builder_task(self):
        self.claims.write_text(self.CLAIMS.replace("src/a.py", "src/**"), encoding="utf-8")
        self.log.write_text("task_id,path_reason,verdict\nT-2,override: small edit,PASS\n", encoding="utf-8")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_builder_and_rescuer_runs_allow_archive_without_override(self):
        self.tasks.write_bytes(self.tasks.read_bytes().replace(b"| no |", b"| yes |"))
        with self.runs.open("a", encoding="utf-8") as runs:
            runs.write("2026-12-20,T-2,builder,10\n2026-12-20,T-3,rescuer,10\n")
        for task in ("T-2", "T-3"):
            self.assertIn("claim released", self.archive(task, "--no-branch").stdout)

    def test_merged_task_is_archived_and_claim_released(self):
        self.merged_branch("T-2")
        self.assertIn("claim released", self.archive("T-2").stdout)
        tasks = self.tasks.read_text(encoding="utf-8")
        self.assertNotIn("| T-2 | build a", tasks)
        self.assertIn("| T-3 |", tasks)
        self.assertEqual(self.claims.read_text(encoding="utf-8"),
                         "# Claims\nALWAYS | .workflow/HANDOFF.md, project-log/\nT-3 | src/b.py\n# T-2 | comment kept\n")
        finished = self.finished.read_text(encoding="utf-8")
        self.assertIn("| T-1 | old | lead | src/ | none | done |\n| T-2 | build a | codex | src/ | none | tests pass |\n\nNotes stay here.", finished)

    def test_unmerged_task_is_refused_without_changes(self):
        self.git("checkout", "-q", "-b", "feat/T-2")
        (self.root / "a.txt").write_text("a\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "work")
        self.git("checkout", "-q", "feature/x")
        before = self.snapshot()
        self.assertIn("not merged", self.archive("T-2", status=2).stderr)
        self.assertEqual(self.snapshot(), before)

    def test_missing_branch_needs_no_branch_flag(self):
        before = self.snapshot()
        self.assertIn("--no-branch", self.archive("T-2", status=2).stderr)
        self.assertEqual(self.snapshot(), before)
        self.archive("T-2", "--no-branch")
        self.assertNotIn("| T-2 | build a", self.tasks.read_text(encoding="utf-8"))

    def test_repeat_is_a_no_op(self):
        self.merged_branch("T-2")
        self.archive("T-2")
        before = self.snapshot()
        self.assertIn("already archived", self.archive("T-2").stdout)
        self.assertEqual(self.snapshot(), before)

    def test_stale_claim_of_an_archived_task_is_released(self):
        self.claims.write_text(self.CLAIMS + "T-1 | src/old.py\n", encoding="utf-8")
        self.assertIn("claim released", self.archive("T-1").stdout)
        self.assertNotIn("T-1 |", self.claims.read_text(encoding="utf-8"))
        self.assertEqual(self.finished.read_text(encoding="utf-8"), self.FINISHED)

    def test_no_branch_flag_does_not_skip_an_existing_unmerged_branch(self):
        self.git("checkout", "-q", "-b", "feat/T-2")
        (self.root / "a.txt").write_text("a\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "work")
        self.git("checkout", "-q", "feature/x")
        before = self.snapshot()
        self.assertIn("not merged", self.archive("T-2", "--no-branch", status=2).stderr)
        self.assertEqual(self.snapshot(), before)

    def test_crlf_lines_are_kept(self):
        self.claims.write_bytes(self.CLAIMS.replace("\n", "\r\n").encode())
        self.tasks.write_bytes(self.tasks.read_bytes().replace(b"\n", b"\r\n"))
        self.archive("T-2", "--no-branch")
        self.assertEqual(self.claims.read_bytes(),
                         b"# Claims\r\nALWAYS | .workflow/HANDOFF.md, project-log/\r\nT-3 | src/b.py\r\n# T-2 | comment kept\r\n")
        self.assertNotIn(b"\n", self.tasks.read_bytes().replace(b"\r\n", b""))

    def test_id_column_found_by_header(self):
        self.tasks.write_text("# Tasks\n\n| What | ID | Depends | Tier | Critical |\n|---|---|---|---|---|\n"
                              "| build a | T-2 |  | 1 | no |\n", encoding="utf-8")
        self.archive("T-2", "--no-branch")
        self.assertNotIn("T-2", self.tasks.read_text(encoding="utf-8"))
        self.assertIn("| T-2 | build a |", self.finished.read_text(encoding="utf-8"))
        self.assertIn("already archived", self.archive("T-2").stdout)

    def test_escaped_pipe_survives_archival(self):
        self.tasks.write_text("# Tasks\n\n" + HEADER
                              + "| T-2 | build a | | 1 | no | codex | src/ | none | accept A \\| B |\n", encoding="utf-8")
        self.archive("T-2", "--no-branch")
        self.assertIn("| T-2 | build a | codex | src/ | none | accept A \\| B |", self.finished.read_text(encoding="utf-8"))

    def test_no_branch_refused_when_git_cannot_run(self):
        import shutil
        shutil.rmtree(self.root / ".git")
        before = self.snapshot()
        self.assertIn("cannot run git", self.archive("T-2", "--no-branch", status=2).stderr)
        self.assertEqual(self.snapshot(), before)

    def test_task_without_a_log_row_is_refused(self):
        self.merged_branch("T-2")
        self.log.write_text(self.LOG + "2026-12-20,T-3,unavailable,PASS\n", encoding="utf-8")
        before = self.snapshot()
        error = self.archive("T-2", status=2).stderr
        self.assertIn(".workflow/log.csv", error)
        self.assertIn("procedures/logging.md", error)
        self.assertEqual(self.snapshot(), before)
        self.log.unlink()
        self.assertIn(".workflow/log.csv", self.archive("T-2", status=2).stderr)
        self.assertEqual([p.read_bytes() for p in (self.tasks, self.claims, self.finished)], before[:3])

    def test_task_without_a_lead_run_row_is_refused(self):
        self.merged_branch("T-2")
        self.runs.write_text(self.RUNS + "2026-12-20,T-2,builder,100\n2026-12-20,T-3,lead,unavailable\n",
                             encoding="utf-8")
        before = self.snapshot()
        error = self.archive("T-2", status=2).stderr
        self.assertIn(".workflow/runs.csv", error)
        self.assertIn("telemetry.py record-run --role lead", error)
        self.assertEqual(self.snapshot(), before)

    def test_rows_of_unavailable_figures_count_as_logged(self):
        self.merged_branch("T-2")
        self.assertIn("claim released", self.archive("T-2").stdout)

    def test_already_archived_task_without_rows_is_a_no_op(self):
        self.merged_branch("T-2")
        self.archive("T-2")
        self.log.write_text(self.LOG, encoding="utf-8")
        self.runs.write_text(self.RUNS, encoding="utf-8")
        before = self.snapshot()
        self.assertIn("already archived", self.archive("T-2").stdout)
        self.assertEqual(self.snapshot(), before)

    def lead_task(self, globs="src/a.py", tier=1, critical="no", reason="", verdict="none"):
        """Set up T-2 as a task the lead did itself."""
        self.tasks.write_text("# Tasks\n\n" + HEADER
                              + f"| T-2 | build a |  | {tier} | {critical} |  |  |  |  |\n", encoding="utf-8")
        self.claims.write_text(self.CLAIMS.replace("src/a.py", globs), encoding="utf-8")
        self.log.write_text(f"task_id,path_reason,verdict\nT-2,{reason},{verdict}\n", encoding="utf-8")
        self.finished.write_text(self.FINISHED, encoding="utf-8")

    def refused(self, task="T-2"):
        before = self.snapshot()
        error = self.archive(task, "--no-branch", status=2).stderr
        self.assertIn("nothing changed", error)
        self.assertEqual(self.snapshot(), before)
        return error

    def mode_runs(self, *runs, lead="lead,codex,1,done"):
        (self.root / "AGENTS.md").write_text("Full Self-Coding: on\n", encoding="utf-8")
        self.runs.write_text("task_id,role,provider,attempt,result,started_at,ended_at\n"
                             + "".join(f"T-2,{run}\n" for run in runs)
                             + f"T-2,{lead}\n", encoding="utf-8")

    def test_mode_requires_a_successful_review_after_the_latest_build(self):
        build = "builder,codex,1,done"
        review = "reviewer,claude,1,done"
        cases = (
            ((), "builder or rescuer"),
            ((build, review, "builder,codex,2,failed"), "builder or rescuer"),
            ((review, build), "reviewer"),
            ((build, review, "rescuer,codex,2,done"), "reviewer"),
            ((build, "reviewer,claude,1,rejected: worktree changed"), "reviewer"),
            ((build + ",2026-12-20T15:00:00Z,2026-12-20T15:10:00Z",
              review + ",2026-12-20T15:05:00Z,2026-12-20T15:12:00Z"), "reviewer"),
            ((build, "reviewer,codex,1,done"), "other provider"),
            ((build, "reviewer,unknown,1,done"), "other provider"),
        )
        self.lead_task(verdict="PASS")
        for runs, missing in cases:
            with self.subTest(runs=runs):
                self.mode_runs(*runs)
                self.assertIn(missing, self.refused())
        self.mode_runs(build, review)
        self.lead_task(verdict="PASS")
        with self.log.open("a", encoding="utf-8") as log:
            log.write("T-2,,FAIL\n")
        self.assertIn("verdict", self.refused())
        self.mode_runs(build, review, "rescuer,claude,2,done", "reviewer,codex,1,done")
        self.lead_task(critical="yes", globs="a.py, b.md", verdict="PASS-WITH-NOTES")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_mode_critical_markdown_requires_a_review(self):
        self.lead_task(globs="guide.md", critical="yes")
        self.mode_runs("builder,codex,1,done")
        self.assertIn("reviewer", self.refused())
        self.lead_task(globs="guide.md", critical="yes", verdict="PASS")
        self.mode_runs("builder,codex,1,done", "reviewer,claude,1,done")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_mode_verification_skill_override(self):
        override = "override: must run the app"
        self.mode_runs("reviewer,claude,1,done")
        for globs, reason in (("docs/verify-app/SKILL.md", override),
                              ("skills/verify-app/SKILL.md, outside.py", override),
                              ("skills/verify-app/SKILL.md, skills/verify-other/check.py", override),
                              ("skills/verify-app/../outside.py", override),
                              ("skills/verify-*/check.py", override),
                              ("skills/verify-app/check.py", "override: tiny")):
            with self.subTest(globs=globs, reason=reason):
                self.lead_task(globs=globs, reason=reason, verdict="PASS")
                self.assertIn("override", self.refused())
        self.lead_task(globs="skills/verify-app/SKILL.md, skills/verify-app/tools/check.py",
                       reason=override, verdict="PASS")
        self.mode_runs()
        self.assertIn("reviewer", self.refused())
        self.mode_runs("reviewer,codex,1,done")
        self.assertIn("other provider", self.refused())
        self.mode_runs("reviewer,claude,1,done")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)
        self.lead_task(globs="skills/verify-app/SKILL.md", critical="yes", reason=override)
        self.mode_runs()
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_mode_verification_skill_review_cannot_predate_lead_run(self):
        self.lead_task(globs="skills/verify-app/check.py", reason="override: must run the app", verdict="PASS")
        lead = "lead,codex,1,done,2026-12-20T15:10:00Z,2026-12-20T15:30:00Z"
        self.mode_runs("reviewer,claude,1,done,2026-12-20T15:05:00Z,2026-12-20T15:15:00Z", lead=lead)
        self.assertIn("after the lead run starts", self.refused())
        self.mode_runs("reviewer,claude,1,done,2026-12-20T15:15:00Z,2026-12-20T15:20:00Z", lead=lead)
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_mode_preserves_small_text_and_probe_archival(self):
        self.mode_runs()
        self.lead_task(globs="guide.md", tier=0, reason="small: wording")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)
        self.lead_task(tier=0, reason="small: implementation", verdict="PASS")
        self.assertIn("small:", self.refused())
        self.lead_task()
        self.tasks.write_bytes(self.tasks.read_bytes().replace(b"build a", b"Probe docs/specs/a.md"))
        self.mode_runs("builder,codex,1,done")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_invalid_mode_refuses_every_command_without_changes(self):
        before = self.snapshot()
        for declaration in ("Full Self-Coding: maybe\n", "Full Self-Coding: on\nFull Self-Coding: off\n"):
            (self.root / "AGENTS.md").write_text(declaration, encoding="utf-8")
            for args in ((), ("--json",), ("--brief", "T-2"), ("--archive", "T-2", "--no-branch")):
                with self.subTest(declaration=declaration, args=args):
                    result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), *args],
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 2)
                    self.assertIn("AGENTS.md: use exactly one line", result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertEqual(self.snapshot(), before)

    def test_lead_code_without_a_review_is_refused(self):
        for verdict in ("", "none", "unavailable", "rejected: wrong diff"):
            with self.subTest(verdict=verdict):
                self.lead_task(verdict=verdict)
                error = self.refused()
                self.assertIn("review", error)
                self.assertIn("verdict", error)
        self.lead_task()
        self.log.write_text("task_id,path_reason\nT-2,\n", encoding="utf-8")
        self.assertIn("review", self.refused())
        self.lead_task(globs="src/**", tier=2, reason="override: tiny")
        self.assertIn("review", self.refused())
        for verdict in ("PASS (same provider: sonnet)", "FAIL"):
            with self.subTest(verdict=verdict):
                self.lead_task(verdict=verdict)
                self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)
        # A builder failed and the lead finished the task: an override in any row makes it the lead's.
        with self.runs.open("a", encoding="utf-8") as runs:
            runs.write("2026-12-20,T-2,builder,10\n")
        for verdict in ("none", "PASS"):
            with self.subTest(override_after_builder=verdict):
                self.lead_task(tier=2, reason="override: builder failed", verdict="none")
                with self.log.open("a", encoding="utf-8") as log:
                    log.write(f"T-2,finished,{verdict}\n")
                if verdict == "PASS":
                    self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)
                else:
                    self.assertIn("review", self.refused())

    def test_lead_documentation_needs_no_review(self):
        for globs in ("docs/**", "docs/", "a.md, b.py"):
            with self.subTest(globs=globs):
                self.lead_task(globs=globs, reason="override: tiny")
                self.assertIn("review", self.refused())
        self.lead_task(globs="")
        self.assertIn("review", self.refused())
        self.lead_task(globs="a.md, docs/B.MD")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_small_change_needs_no_review(self):
        self.lead_task(globs="src/a.py, VERSION", tier=0, reason="small: version")
        with self.log.open("a", encoding="utf-8") as log:
            log.write("T-2,grew,none\n")
        self.assertIn("review", self.refused())
        with self.log.open("a", encoding="utf-8") as log:
            log.write("T-2,small: version,none\n")
        self.assertIn("claim released", self.archive("T-2", "--no-branch").stdout)

    def test_small_mark_outside_its_limits_is_refused(self):
        cases = {"tier 1": {"tier": 1}, "critical": {"tier": 0, "critical": "yes"},
                 "3 files": {"tier": 0, "globs": "a.py, b.py, c.py"},
                 "pattern": {"tier": 0, "globs": "src/*.py"},
                 "no file": {"tier": 0, "globs": ""}, "folder": {"tier": 0, "globs": "src"}}
        (self.root / "src").mkdir()
        for builder in (False, True):
            if builder:
                with self.runs.open("a", encoding="utf-8") as runs:
                    runs.write("2026-12-20,T-2,builder,10\n")
            for why, case in cases.items():
                with self.subTest(why=why, builder=builder):
                    self.lead_task(reason="small: version", verdict="PASS", **case)
                    error = self.refused()
                    self.assertIn("small: <reason>", error)
                    self.assertIn(why, error)

    def test_builder_task_needs_no_claim_or_review(self):
        self.lead_task()
        self.claims.write_text("# Claims\n", encoding="utf-8")
        with self.runs.open("a", encoding="utf-8") as runs:
            runs.write("2026-12-20,T-2,builder,10\n")
        self.assertIn("row removed", self.archive("T-2", "--no-branch").stdout)

    def test_probe_waits_for_defect_counts(self):
        spec = "docs/specs/f.md"

        def row(task, what):
            return f"| {task} | {what} |  | 1 | no |  |  |  |  |\n"

        self.finished.write_text("# Finished tasks\n\n" + HEADER + row("T-1", f"part, {spec}")
                                 + row("T-4", f"probe {spec}") + row("T-7", "part, docs/specs/other.md")
                                 + row("T-8", f"never logged, {spec}"), encoding="utf-8")
        self.tasks.write_text("# Tasks\n\n" + HEADER + row("T-9", f"Probe: {spec}") + row("T-3", f"part, {spec}")
                              + row("T-10", f"fix, {spec}"), encoding="utf-8")
        with self.runs.open("a", encoding="utf-8") as runs:
            runs.write("2026-12-20,T-9,lead,1\n2026-12-20,T-9,builder,1\n")
        header = "task_id,defects_later\n"
        others = "T-4,\nT-7,\nT-9,\nT-10,\n"
        for first, second in (("", ""), ("-1", "some")):
            with self.subTest(first=first, second=second):
                self.log.write_text(header + others + f"T-1,{first}\nT-3,{second}\n", encoding="utf-8")
                error = self.refused("T-9")
                self.assertIn("defects_later", error)
                self.assertIn("for T-1, T-3 ", error)
        self.log.write_text(header + others + "T-1,0\nT-3,0\nT-3,\n", encoding="utf-8")
        self.assertIn("for T-3 ", self.refused("T-9"))
        self.log.write_text(header + others + "T-1,0\nT-3,\n", encoding="utf-8")
        tasks = self.tasks.read_text(encoding="utf-8")
        for what in ("probe pass", "PROBE"):
            with self.subTest(what=what):
                self.tasks.write_text(tasks.replace("Probe:", what), encoding="utf-8")
                self.assertIn("for T-3 ", self.refused("T-9"))
        claims = self.claims.read_text(encoding="utf-8")
        finished = self.finished.read_text(encoding="utf-8")
        self.tasks.write_text(tasks.replace("Probe:", "Probing"), encoding="utf-8")
        self.assertIn("row removed", self.archive("T-9", "--no-branch").stdout)
        self.tasks.write_text(tasks, encoding="utf-8")
        self.claims.write_text(claims, encoding="utf-8")
        self.finished.write_text(finished, encoding="utf-8")
        self.log.write_text(header + others + "T-1,\nT-1,0\nT-3,2\n", encoding="utf-8")
        self.assertIn("row removed", self.archive("T-9", "--no-branch").stdout)
        self.assertNotIn("| T-9 |", self.tasks.read_text(encoding="utf-8"))

    def test_unknown_task(self):
        self.assertIn("not in", self.archive("T-9", status=2).stderr)

    def test_dependent_task_still_plans_after_archival(self):
        self.merged_branch("T-2")
        self.archive("T-2")
        result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--json"],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["waves"], [["T-3"]])
        brief = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), "--brief", "T-3"],
                               capture_output=True, text=True).stdout
        self.assertIn("Depends on: T-2 (completed", brief)

    def test_missing_finished_file_is_created(self):
        self.finished.unlink()
        self.merged_branch("T-2")
        self.archive("T-2")
        finished = self.finished.read_text(encoding="utf-8")
        self.assertTrue(finished.startswith("# Finished tasks\n\n| ID | What | Owner"))
        self.assertIn("| T-2 | build a | codex | src/ | none | tests pass |", finished)
        self.assertNotIn("Tier", finished)


class Templates(unittest.TestCase):
    ROOT = SCRIPT.parents[1] / "templates" / "project"

    def test_lead_names_the_new_steps_and_keeps_retry_rules(self):
        lead = (self.ROOT / ".workflow" / "LEAD.md").read_text(encoding="utf-8")
        procedures = SCRIPT.parents[1] / "procedures"
        steps = lead + "".join(path.read_text(encoding="utf-8") for path in sorted(procedures.rglob("*.md")))
        for needle in ("scripts/plan.py", "plan.py --brief", "--check-range", "runs.csv",
                       "project-log/handoffs.md", "`tests`", "`verdict` is the AI review only",
                       "After two failures or about 2x the estimate, follow `rescue.md`",
                       "once, on Sonnet high or Sol high", "you may run one more rescue on that model",
                       "Ask the user first only if under 30%", '"Inconclusive" is not a pass',
                       '"Outside claim"'):
            with self.subTest(needle=needle):
                self.assertIn(needle, steps)
        for needle in ("estimator", "explainer"):
            with self.subTest(absent=needle):
                self.assertNotIn(needle, steps)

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

    def test_spec_templates_match_and_have_every_section(self):
        spec = (self.ROOT / "docs" / "specs" / "SPEC-TEMPLATE.md").read_bytes()
        self.assertEqual(spec, (SCRIPT.parents[1] / "docs" / "specs" / "SPEC-TEMPLATE.md").read_bytes())
        text = spec.decode("utf-8")
        self.assertIn("belong to the user", text)
        self.assertIn("are the lead's", text)
        self.assertEqual([line[3:] for line in text.splitlines() if line.startswith("## ")], [
            "Goal", "Acceptance criteria", "Real-result check", "Bug", "Out of scope", "Constraints", "Maturity",
            "Run settings", "Assumptions", "Open questions",
            "Relevant files", "Depends on", "Interfaces and contracts", "Tasks and claims", "Tests",
            "Threat model (critical only)"])
        for setting in ("Check-in level", "Pace", "Learning", "Team", "Models"):
            self.assertIn(setting, text)
        run_settings = text.split("## Run settings\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("Web (cached or off): cached", run_settings.splitlines())

    def test_brief_finds_the_template_sections(self):
        with tempfile.TemporaryDirectory() as temp:
            root = pathlib.Path(temp)
            (root / "docs" / "specs").mkdir(parents=True)
            (root / ".workflow").mkdir()
            (root / "docs" / "specs" / "new.md").write_bytes(
                (self.ROOT / "docs" / "specs" / "SPEC-TEMPLATE.md").read_bytes())
            (root / "AGENTS.md").write_text("Commands: test `make test`\n", encoding="utf-8")
            (root / ".workflow" / "TASKS.md").write_text(
                HEADER + "| T-1 | docs/specs/new.md |  | 2 | no |  |  |  | criteria 1-2 |\n", encoding="utf-8")
            (root / ".workflow" / "claims.md").write_text("T-1 | a.py\n", encoding="utf-8")
            result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(root), "--brief", "T-1"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("missing", result.stdout)
            self.assertNotIn("Bug:", result.stdout)


class CriteriaCoverage(unittest.TestCase):
    SPEC = ("# Spec\n\n## Goal\nx\n\n## Acceptance criteria\n1. One.\n2. Two.\n   - not a criterion\n"
            "3. Three.\n4. Four.\n5. Five.\n\n## Real-result check\n1. Not a criterion.\n")

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        (self.root / "docs" / "specs").mkdir(parents=True)
        (self.root / ".workflow").mkdir()
        (self.root / "docs" / "specs" / "f.md").write_text(self.SPEC, encoding="utf-8")
        (self.root / "AGENTS.md").write_text("Commands: test `make test`\n", encoding="utf-8")

    def run_plan(self, done_when, *args, finished=None):
        rows = "".join(f"| T-{n} | part, docs/specs/f.md |  | 2 | no |  |  |  | {d} |\n"
                       for n, d in enumerate(done_when, 1))
        (self.root / ".workflow" / "TASKS.md").write_text(HEADER + rows, encoding="utf-8")
        claims = "".join(f"T-{n} | src/{n}.py\n" for n in range(1, len(done_when) + 1))
        (self.root / ".workflow" / "claims.md").write_text(claims, encoding="utf-8")
        if finished:
            (self.root / "project-log").mkdir(exist_ok=True)
            (self.root / "project-log" / "tasks.md").write_text(HEADER + finished, encoding="utf-8")
        result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_uncovered_criteria_are_named(self):
        out = self.run_plan(["criteria 1-2", "criterion 4, real-result check"])
        self.assertIn("Criteria coverage: missing: docs/specs/f.md criteria 3, 5 are in no task's Done "
                      "when column; add them to a task", out.splitlines())

    def test_ranges_lists_and_all(self):
        self.assertNotIn("missing", self.run_plan(["criteria 1 to 2", "criteria 3, 4 and 5"]))
        self.assertNotIn("missing", self.run_plan(["all criteria"]))

    def test_finished_tasks_of_the_same_spec_count(self):
        finished = "| T-0 | earlier part, docs/specs/f.md |  | 1 | no |  |  |  | criteria 3-5 |\n"
        self.assertNotIn("missing", self.run_plan(["criteria 1-2"], finished=finished))

    def test_json_and_brief_report_it(self):
        data = json.loads(self.run_plan(["criteria 1-4"], "--json"))
        self.assertEqual(data["uncovered_criteria"], {"docs/specs/f.md": [5]})
        brief = self.run_plan(["criteria 1-4"], "--brief", "T-1")
        self.assertIn("Criteria coverage: missing: docs/specs/f.md criteria 5", brief)

    def test_bug_section_appears_in_the_brief(self):
        spec = self.SPEC.replace("## Real-result check", "## Bug\n<!-- note -->\nCurrent: crash.\n"
                                 "Expected: error.\nUnchanged: other input.\n\n## Real-result check")
        (self.root / "docs" / "specs" / "f.md").write_text(spec, encoding="utf-8")
        brief = self.run_plan(["all criteria"], "--brief", "T-1")
        self.assertIn("Bug:\nCurrent: crash.\nExpected: error.\nUnchanged: other input.", brief)
        self.assertLess(brief.index("Bug:"), brief.index("Acceptance criteria:"))


if __name__ == "__main__":
    unittest.main()
