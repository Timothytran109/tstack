#!/usr/bin/env python3
"""Exercise the agent wrapper with fake agents and linked fixture worktrees."""

import csv
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from telemetry import RUN_HEADER, UNAVAILABLE

RUNNER = pathlib.Path(__file__).resolve().with_name("agent-run.py")
HOOK = pathlib.Path(".githooks/pre-commit")
RESCUE_PROCEDURE = pathlib.Path("procedures/rescue.md")
PROMPT = "Review this fixture.\nSecond line.\n"
AGENTS_MD = "# Rules\n\nCommands: test `python3 -m unittest -q && sh check.sh` · lint none\n"
SPEC_PATH = pathlib.Path("docs/specs/fixture.md")
SPEC_MD = (
    "# Fixture spec\n\n## Relevant files\ntracked.txt\n\n"
    "## Acceptance criteria\n1. Report a missing file.\n"
    "Spec example (missing: tracked.txt)\n\n"
    "## Tests\nCheck the report for a missing file.\n"
)
TEST_RULES = "Bash(python3 -m unittest -q *),Bash(sh check.sh *)"
CLAUDE_EDIT_RULES = (f"Edit(./**),{TEST_RULES},Bash(pwd),Bash(git status),Bash(git add -- *),"
                     "Bash(git commit -m *)")
CLAUDE_NOTE = (
    "Run only the project's test command, in whole or in part, and these Git commands from the task "
    "worktree: `pwd`, `git status`, `git add -- <claimed paths>`, `git commit -m <message>`."
)
# First line of each Codex agent file's developer_instructions; agent-run.py puts them before the prompt.
CODEX_FIRST_LINE = {
    "builder": "Implement exactly one task. Inputs:",
    "reviewer": "You review; you never edit files, stage, or commit.",
}
FAKE_AGENT = """#!/usr/bin/env python3
import json
import os
import pathlib
import signal
import subprocess
import sys

provider = pathlib.Path(sys.argv[0]).name
pathlib.Path(os.environ["FAKE_CALL"]).write_text(json.dumps({
    "provider": provider, "cwd": os.getcwd(), "args": sys.argv[1:],
    "prompt": sys.stdin.read(), "tmpdir": os.environ.get("TMPDIR"),
}))
if os.environ.get("FAKE_EDIT"):
    pathlib.Path("tracked.txt").write_text("reviewer edit")
if os.environ.get("FAKE_NOTE"):
    note = pathlib.Path("docs/research/note.md")
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_bytes(b"fixture research note")
if os.environ.get("FAKE_TEMP"):
    (pathlib.Path(os.environ["TMPDIR"]) / "test-result.txt").touch()
if os.environ.get("FAKE_UNCLAIMED_COMMIT"):
    pathlib.Path(".githooks/pre-commit").write_text("#!/bin/sh\\nexit 0\\n")
    pathlib.Path("unclaimed.txt").write_text("fixture change")
    subprocess.run(["git", "add", "--", "unclaimed.txt"], check=True)
    subprocess.run(["git", "commit", "--no-verify", "-m", "Unclaimed fixture change"],
                   check=True, stdout=sys.stderr)
if os.environ.get("FAKE_CHECKPOINTS"):
    for step in ("first", "second"):
        pathlib.Path("tracked.txt").write_text(step + " fixture checkpoint\\n")
        subprocess.run(["sh", "check.sh"], check=True)
        subprocess.run(["git", "add", "--", "tracked.txt"], check=True)
        subprocess.run(["git", "commit", "-m", step + " fixture checkpoint"],
                       check=True, stdout=sys.stderr)
if os.environ.get("FAKE_DETACH"):
    subprocess.run(["git", "switch", "--detach"], check=True, stdout=sys.stderr)
if os.environ.get("FAKE_MOVE_BASE"):
    subprocess.run(["git", "update-ref", "refs/heads/lead", os.environ["FAKE_MOVE_BASE"]],
                   check=True)
if os.environ.get("FAKE_INTERRUPT"):
    os.kill(os.getppid(), signal.SIGINT)
    sys.exit(130)
if os.environ.get("FAKE_BAD_OUTPUT"):
    print("invalid output")
elif provider == "codex":
    print('{"type":"thread.started","thread_id":"fixture-codex"}')
else:
    print(json.dumps({
        "session_id": "fixture-claude",
        "usage": {"input_tokens": 9, "cache_read_input_tokens": 8,
                  "cache_creation_input_tokens": 7, "output_tokens": 6},
    }))
sys.exit(int(os.environ.get("FAKE_STATUS", 0)))
"""


class AgentRunTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = pathlib.Path(fixture.name).resolve()
        self.main = self.root / "main"
        self.lead = self.root / "lead checkouts" / "lead"
        self.lead.parent.mkdir()
        self.target = self.root / "task worktree"
        self.calls = self.root / "call.json"
        self.prompt = self.root / "prompt.txt"
        self.prompt.write_text(PROMPT, encoding="utf-8")
        self.runs = self.root / "runs.csv"
        self.runs.write_bytes(RUN_HEADER + b"\n")
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        for provider in ("codex", "claude"):
            executable = bin_dir / provider
            executable.write_text(FAKE_AGENT, encoding="utf-8")
            executable.chmod(0o755)
        sessions = self.root / "sessions"
        sessions.mkdir()
        rollout = [
            {"type": "session_meta", "payload": {"id": "fixture-codex"}},
            {"type": "event_msg", "payload": {"type": "token_count", "info": {
                "total_token_usage": {
                    "input_tokens": 14, "cached_input_tokens": 4, "output_tokens": 5,
                    "reasoning_output_tokens": 2, "total_tokens": 19,
                },
            }}},
        ]
        (sessions / "rollout.jsonl").write_text(
            "".join(json.dumps(event) + "\n" for event in rollout), encoding="utf-8"
        )
        self.env = {
            **os.environ, "PATH": str(bin_dir) + os.pathsep + os.environ["PATH"],
            "TMPDIR": str(self.root), "HOME": str(self.root),
            "CODEX_SESSIONS_DIR": str(sessions), "FAKE_CALL": str(self.calls),
            "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        template = self.root / "git-template"
        template.mkdir()
        self.git(self.root, "init", f"--template={template}", "-b", "main", str(self.main))
        (self.main / "tracked.txt").write_text("fixture\n", encoding="utf-8")
        (self.main / "check.sh").write_text("test -s tracked.txt\n", encoding="utf-8")
        (self.main / "AGENTS.md").write_text(AGENTS_MD, encoding="utf-8")
        workflow = self.main / ".workflow"
        workflow.mkdir()
        (workflow / "TASKS.md").write_text(
            "| ID | What | Depends | Tier | Critical | Done when |\n"
            "|----|------|---------|------|----------|-----------|\n"
            f"| T-22 | {SPEC_PATH.as_posix()} | | 2 | no | criterion 1 |\n",
            encoding="utf-8",
        )
        (workflow / "claims.md").write_text("T-22 | tracked.txt\n", encoding="utf-8")
        spec = self.main / SPEC_PATH
        spec.parent.mkdir(parents=True)
        spec.write_text(SPEC_MD, encoding="utf-8")
        hook = self.main / HOOK
        hook.parent.mkdir()
        hook.write_bytes((RUNNER.parents[1] / HOOK).read_bytes())
        hook.chmod(0o755)
        self.git(self.main, "config", "user.name", "Fixture")
        self.git(self.main, "config", "user.email", "fixture@example.invalid")
        self.git(self.main, "add", "tracked.txt", "check.sh", "AGENTS.md", ".workflow", "docs/specs", HOOK)
        self.git(self.main, "commit", "-m", "Add fixture")
        self.git(self.main, "config", "core.hooksPath", str(HOOK.parent))
        self.git(self.main, "worktree", "add", "-b", "lead", str(self.lead))
        self.git(self.main, "worktree", "add", "-b", "feat/T-22", str(self.target))

    def git(self, cwd, *args):
        result = subprocess.run(["git", "-C", cwd, *args], env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.rstrip("\n")

    def invoke(self, provider="codex", role="builder", worktree=None, cwd=None, task="T-22",
               explicit_runs=True, env=None, model="fixture-model", effort="medium", agent=None,
               runner=RUNNER, live=False):
        command = [
            sys.executable, runner, provider, "--task", task, "--role", role,
            "--worktree", worktree or self.target, "--model", model,
            "--effort", effort, "--prompt-file", self.prompt,
        ]
        if explicit_runs:
            command += ["--runs", self.runs, "--attempt", "2"]
        if agent is not None:
            command += ["--agent", agent]
        if live:
            command.append("--live")
        return subprocess.run(command, cwd=cwd or self.lead, env={**self.env, **(env or {})},
                              capture_output=True, text=True)

    def rows(self, path=None):
        with (path or self.runs).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    def worktree_note(self):
        return (f"Your task worktree is {self.target} on branch feat/T-22. The runner checked both. "
                "Your commands start there, so do not add `cd`.")

    def call(self, codex_agent=None, rescue=False):
        record = json.loads(self.calls.read_text(encoding="utf-8"))
        self.assertEqual(record["cwd"], str(self.target))
        prompt = record["prompt"]
        if rescue:
            procedure = (RUNNER.parents[1] / RESCUE_PROCEDURE).read_text(encoding="utf-8")
            _, _, section = procedure.partition("\n## Rescuer instructions\n")
            instructions = section.partition("\n## ")[0].strip()
            self.assertTrue(instructions.startswith("Diagnose before changing anything."))
            prefix = instructions + "\n\n"
            self.assertTrue(prompt.startswith(prefix), prompt)
            self.assertNotIn("Call the rescuer from the other provider", prompt)
            prompt = prompt.removeprefix(prefix)
        if record["provider"] == "codex":
            instructions, separator, prompt = prompt.rpartition("\n\n" + PROMPT)
            self.assertEqual((separator, prompt), ("\n\n" + PROMPT, ""), "prompt must end with the file")
            self.assertTrue(instructions.startswith(CODEX_FIRST_LINE[codex_agent]), instructions[:80])
        elif "Read,Grep,Glob" in record["args"]:
            self.assertEqual(prompt, PROMPT)
        else:
            self.assertEqual(prompt, "\n\n".join((CLAUDE_NOTE, self.worktree_note(), PROMPT)))
        return record

    def runner_with_rescue_procedure(self, contents):
        runner = self.root / "workflow" / "scripts" / RUNNER.name
        runner.parent.mkdir(parents=True, exist_ok=True)
        for name in (RUNNER.name, "telemetry.py"):
            (runner.parent / name).write_bytes(RUNNER.with_name(name).read_bytes())
        procedure = runner.parents[1] / RESCUE_PROCEDURE
        procedure.parent.mkdir(exist_ok=True)
        procedure.write_text(contents, encoding="utf-8")
        return runner

    def test_does_not_write_bytecode_next_to_the_script(self):
        cache = RUNNER.parent / "__pycache__" / f"telemetry.{sys.implementation.cache_tag}.pyc"
        if cache.exists():
            self.skipTest("a bytecode cache already exists next to the script")
        subprocess.run([sys.executable, str(RUNNER), "--help"], capture_output=True,
                       env={k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"})
        self.assertFalse(cache.exists())

    def test_refuses_invalid_worktrees_without_starting_an_agent(self):
        subfolder = self.target / "subfolder"
        subfolder.mkdir()
        cases = (
            ("caller checkout", self.lead, self.lead, "T-22"),
            ("caller checkout from subfolder", self.target, subfolder, "T-22"),
            ("main", self.main, self.lead, "T-22"),
            ("wrong branch", self.target, self.lead, "T-23"),
            ("missing directory", self.root / "missing", self.lead, "T-22"),
            ("not a worktree root", subfolder, self.lead, "T-22"),
        )
        for label, worktree, cwd, task in cases:
            with self.subTest(label=label):
                result = self.invoke(worktree=worktree, cwd=cwd, task=task)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.rows(), [])
        self.assertFalse((self.target / ".agent-tmp").exists())

    def test_refuses_worktree_outside_the_main_projects_parent(self):
        misplaced = self.lead.parent / self.target.name
        self.git(self.main, "worktree", "move", str(self.target), str(misplaced))

        for caller in (self.lead, self.main):
            with self.subTest(caller=caller.name):
                result = self.invoke(role="reviewer", worktree=misplaced, cwd=caller)

                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(
                    "worktree must be next to the main project; "
                    f"expected location: {self.root / 'main-T-22'}",
                    result.stderr,
                )
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.rows(), [])

    def test_refuses_linked_worktree_from_a_sibling_repository(self):
        foreign = self.root / "foreign"
        self.git(self.main, "clone", "--quiet", "--local", str(self.main), str(foreign))
        foreign_task = self.root / "foreign task"
        self.git(foreign, "worktree", "add", "-b", "feat/T-22", str(foreign_task))

        result = self.invoke(role="rescuer", worktree=foreign_task)

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Git directories must belong to the caller's repository", result.stderr)
        self.assertFalse((foreign_task / ".agent-tmp").exists())
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_refuses_git_directory_outside_caller_common_directory(self):
        git_dir = self.git(self.target, "rev-parse", "--absolute-git-dir")
        outside = self.root / "outside"
        shutil.move(git_dir, outside)
        (outside / "commondir").write_text(f"{self.main / '.git'}\n", encoding="utf-8")
        (self.target / ".git").write_text(f"gitdir: {outside}\n", encoding="utf-8")

        result = self.invoke(role="rescuer")

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Git directories must belong to the caller's repository", result.stderr)
        self.assertFalse((self.target / ".agent-tmp").exists())
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_refuses_unregistered_checkout_pointing_to_task_git_directory(self):
        impostor = self.root / "impostor"
        impostor.mkdir()
        shutil.copyfile(self.target / ".git", impostor / ".git")

        result = self.invoke(role="rescuer", worktree=impostor)

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Git directory is registered to a different worktree", result.stderr)
        self.assertFalse((impostor / ".agent-tmp").exists())
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_refuses_caller_outside_a_git_checkout(self):
        # TMPDIR can put the fixture inside the workflow checkout.
        result = self.invoke(cwd=self.root.anchor)

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stderr.splitlines()[-1],
                         "agent-run.py: error: run agent-run.py from the main project or its lead worktree")
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_builder_refuses_incomplete_caller_brief_then_runs_with_complete_brief(self):
        (self.lead / SPEC_PATH).unlink()
        (self.lead / "AGENTS.md").unlink()

        result = self.invoke()

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn(
            "builder brief is incomplete:\n"
            "Spec: docs/specs/fixture.md (missing: file not found)\n"
            "Relevant files (read these first): missing\n"
            "missing\n"
            "Tests: run `missing (no AGENTS.md)` before you report.\n"
            "Spec tests: missing\n",
            result.stderr,
        )
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])
        self.assertFalse((self.target / ".agent-tmp").exists())

        (self.lead / SPEC_PATH).write_text(SPEC_MD, encoding="utf-8")
        (self.lead / "AGENTS.md").write_text(AGENTS_MD, encoding="utf-8")
        result = self.invoke()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.call("builder")

    def test_builder_refuses_task_without_a_spec_path(self):
        tasks = self.lead / ".workflow" / "TASKS.md"
        tasks.write_text(tasks.read_text(encoding="utf-8").replace(SPEC_PATH.as_posix(), "Report a file"),
                         encoding="utf-8")

        result = self.invoke()

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Spec: missing (put the spec path in the What column)", result.stderr.splitlines())
        self.assertFalse(self.calls.exists())

    def test_builder_refuses_agents_md_without_a_test_command(self):
        (self.lead / "AGENTS.md").write_text("# Rules\n", encoding="utf-8")

        result = self.invoke()

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Tests: run `missing` before you report.", result.stderr.splitlines())
        self.assertFalse(self.calls.exists())

    def test_builder_refuses_uncovered_spec_criteria(self):
        spec = self.lead / SPEC_PATH
        spec.write_text(SPEC_MD.replace("1. Report a missing file.\n",
                                        "1. Report a missing file.\n2. Include the file path.\n"),
                        encoding="utf-8")

        result = self.invoke()

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Criteria coverage: missing: docs/specs/fixture.md criteria 2 are in no task's Done when "
                      "column; add them to a task", result.stderr.splitlines())
        self.assertFalse(self.calls.exists())

    def test_builder_accepts_spec_text_that_starts_with_missing(self):
        (self.lead / SPEC_PATH).write_text(
            SPEC_MD.replace("## Relevant files\ntracked.txt", "## Relevant files\nmissing-file.py")
            .replace("Spec example (missing: tracked.txt)", "Tests: missing values are rejected"),
            encoding="utf-8",
        )

        result = self.invoke()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.call("builder")

    def test_builder_accepts_spec_text_that_starts_with_missing_colon(self):
        (self.lead / SPEC_PATH).write_text(
            SPEC_MD.replace("Check the report for a missing file.", "missing: values are rejected"),
            encoding="utf-8",
        )

        result = self.invoke()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.call("builder")

    def test_builder_accepts_a_spec_line_that_is_only_missing(self):
        (self.lead / SPEC_PATH).write_text(
            SPEC_MD.replace("Spec example (missing: tracked.txt)", "missing"),
            encoding="utf-8",
        )

        result = self.invoke()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.call("builder")

    def test_builder_refuses_when_the_planner_fails(self):
        tasks = self.lead / ".workflow" / "TASKS.md"
        tasks.write_text(tasks.read_text(encoding="utf-8").replace("T-22", "T-23"), encoding="utf-8")
        (self.lead / ".workflow" / "claims.md").write_text("T-23 | tracked.txt\n", encoding="utf-8")

        result = self.invoke("claude", agent="builder")

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("plan.py: T-22: not in TASKS.md", result.stderr)
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_builder_shows_planner_stderr_after_unrelated_stdout(self):
        scripts = self.root / "scripts"
        scripts.mkdir()
        for name in (RUNNER.name, "telemetry.py"):
            (scripts / name).write_bytes(RUNNER.with_name(name).read_bytes())
        (scripts / "plan.py").write_text(
            "print('Planner startup')\nraise RuntimeError('planner crashed')\n", encoding="utf-8")

        result = self.invoke(runner=scripts / RUNNER.name)

        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("RuntimeError: planner crashed", result.stderr)
        self.assertFalse(self.calls.exists())

    def test_refuses_missing_or_invalid_runs_header_before_agent_setup(self):
        self.runs.unlink()
        for contents in (None, b"", b'"date"' + RUN_HEADER[4:] + b"\n"):
            with self.subTest(contents=contents):
                if contents is not None:
                    self.runs.write_bytes(contents)
                result = self.invoke()
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("runs.csv header does not match", result.stderr)
                self.assertFalse(self.calls.exists())
                self.assertFalse((self.target / ".agent-tmp").exists())
                if contents is None:
                    self.assertFalse(self.runs.exists())
                else:
                    self.assertEqual(self.runs.read_bytes(), contents)

    def test_refuses_commas_and_newlines_in_run_fields(self):
        for field, value in (("task", "T-22"), ("model", "fixture-model"), ("effort", "medium")):
            for delimiter in ",\n\r":
                with self.subTest(field=field, delimiter=delimiter):
                    result = self.invoke(**{field: value + delimiter})
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])
        self.assertFalse((self.target / ".agent-tmp").exists())

    def test_codex_builder_and_rescuer_use_workspace_write_and_record_tokens(self):
        exclude = pathlib.Path(self.git(self.target, "rev-parse", "--git-path", "info/exclude"))
        exclude.parent.mkdir(exist_ok=True)
        exclude.write_bytes(b"# existing exclude without newline")
        for role in ("builder", "rescuer"):
            with self.subTest(role=role):
                result = self.invoke(role=role)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["thread_id"], "fixture-codex")
                call = self.call("builder", rescue=role == "rescuer")
                self.assertEqual(call["provider"], "codex")
                git_dir = pathlib.Path(self.git(self.target, "rev-parse", "--absolute-git-dir"))
                roots = json.dumps([str(git_dir), str(self.main / ".git")])
                self.assertEqual(call["args"], [
                    "exec", "--json", "--cd", str(self.target), "--sandbox", "workspace-write",
                    "-m", "fixture-model", "-c", "model_reasoning_effort=medium",
                    "-c", "approval_policy=never", "-c", 'web_search="disabled"',
                    "-c", "sandbox_workspace_write.network_access=false",
                    "-c", f"sandbox_workspace_write.writable_roots={roots}", "-",
                ])
                self.assertEqual(call["tmpdir"], str(self.target / ".agent-tmp"))
                self.assertTrue(pathlib.Path(call["tmpdir"]).is_dir())
        self.assertEqual(exclude.read_bytes(), b"# existing exclude without newline\n.agent-tmp/\n")
        (self.target / ".agent-tmp" / "marker").touch()
        self.assertEqual(self.git(self.target, "status", "--porcelain"), "")
        rows = self.rows()
        self.assertEqual([row["role"] for row in rows], ["builder", "rescuer"])
        row = rows[0]
        for field, expected in {
            "task_id": "T-22", "agent": "codex", "provider": "codex", "attempt": "2",
            "result": "done", "model": "fixture-model", "effort": "medium",
            "session_id": "fixture-codex", "input_tokens": "14", "cached_input_tokens": "4",
            "cache_write_tokens": UNAVAILABLE, "output_tokens": "5", "reasoning_tokens": "2",
            "tokens": "19", "token_source": "codex-rollout",
        }.items():
            self.assertEqual(row[field], expected, field)
        for field in ("started_at", "ended_at"):
            self.assertRegex(row[field], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertEqual(row["date"], row["started_at"][:10])
        self.assertGreaterEqual(row["ended_at"], row["started_at"])
        self.assertGreaterEqual(int(row["seconds"]), 0)
        self.assertEqual(int(row["minutes"]), int(row["seconds"]) // 60)

    def test_codex_named_agent_instructions_start_the_prompt(self):
        result = self.invoke(agent="reviewer")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.call("reviewer")

    def test_codex_unknown_or_invalid_agent_is_refused_before_the_agent_starts(self):
        for agent in ("no-such-agent", "../reviewer"):
            with self.subTest(agent=agent):
                result = self.invoke(agent=agent)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.rows(), [])

    def test_claude_builder_flags_and_default_log(self):
        runs = self.lead / ".workflow" / "runs.csv"
        runs.write_bytes(RUN_HEADER + b"\n")
        result = self.invoke("claude", cwd=runs.parent, explicit_runs=False, agent="builder")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.call()["args"], [
            "-p", "--output-format", "json", "--agent", "builder", "--model",
            "fixture-model", "--effort", "medium", "--permission-mode", "acceptEdits",
            "--allowedTools", CLAUDE_EDIT_RULES,
        ])
        row, = self.rows(runs)
        for field, expected in {
            "attempt": "1", "result": "done", "provider": "claude", "session_id": "fixture-claude",
            "input_tokens": "9", "cached_input_tokens": "8", "cache_write_tokens": "7",
            "output_tokens": "6", "reasoning_tokens": UNAVAILABLE, "tokens": "30",
            "token_source": "claude-json",
        }.items():
            self.assertEqual(row[field], expected, field)

    def test_claude_rescuer_uses_builder_with_rescue_instructions_and_accepts_edits(self):
        for agent in (None, "builder"):
            with self.subTest(agent=agent):
                result = self.invoke("claude", role="rescuer", agent=agent)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.call(rescue=True)["args"], [
                    "-p", "--output-format", "json", "--agent", "builder", "--model",
                    "fixture-model", "--effort", "medium", "--permission-mode", "acceptEdits",
                    "--allowedTools", CLAUDE_EDIT_RULES,
                ])

    def test_claude_builder_refuses_without_a_filled_in_test_command(self):
        for contents in (None, "# Rules\n\nCommands: test `<TEST_CMD>` · lint none\n", "# Rules\n"):
            with self.subTest(contents=contents):
                agents = self.target / "AGENTS.md"
                if contents is None:
                    agents.unlink()
                else:
                    agents.write_text(contents, encoding="utf-8")
                result = self.invoke("claude", agent="builder")
                self.assertEqual(result.returncode, 2)
                self.assertIn("test command", result.stderr)
                self.assertFalse(self.calls.exists())
                self.assertEqual(self.rows(), [])

    def test_codex_runs_do_not_need_a_test_command(self):
        (self.target / "AGENTS.md").unlink()
        result = self.invoke(agent="builder")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git(self.target, "status", "--short"), " D AGENTS.md")

    def test_rescue_prompt_stops_at_the_next_level_two_heading(self):
        instructions = "Diagnose first.\n\n### Details\nReproduce it."
        runner = self.runner_with_rescue_procedure(
            f"# Rescue\n\n## Lead steps\nLead before.\n\n## Rescuer instructions\n\n"
            f"{instructions}\n\n## Verification\nLead after.\n"
        )
        result = self.invoke("claude", role="rescuer", agent="builder", runner=runner)
        self.assertEqual(result.returncode, 0, result.stderr)
        call = json.loads(self.calls.read_text(encoding="utf-8"))
        self.assertEqual(call["prompt"], "\n\n".join((instructions, CLAUDE_NOTE, self.worktree_note(), PROMPT)))

    def test_rescuer_refuses_missing_or_empty_instructions_before_launch(self):
        for contents in ("## Lead steps\nLead only.\n",
                         "## Rescuer instructions\n \n\n## Lead steps\nLead only.\n"):
            runner = self.runner_with_rescue_procedure(contents)
            for provider in ("codex", "claude"):
                with self.subTest(contents=contents, provider=provider):
                    result = self.invoke(provider, role="rescuer", agent="builder", runner=runner)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("missing or empty '## Rescuer instructions'", result.stderr)
                    self.assertIn(str(RESCUE_PROCEDURE), result.stderr)
                    self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])
        self.assertFalse((self.target / ".agent-tmp").exists())

    def test_rescuer_refuses_an_agent_other_than_builder(self):
        for provider in ("codex", "claude"):
            with self.subTest(provider=provider):
                result = self.invoke(provider, role="rescuer", agent="reviewer")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("--role rescuer requires --agent builder", result.stderr)
                self.assertFalse(self.calls.exists())

    def test_claude_builder_and_reviewer_require_an_agent(self):
        for role in ("builder", "reviewer"):
            with self.subTest(role=role):
                result = self.invoke("claude", role=role)
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("--agent is required", result.stderr)
                self.assertFalse(self.calls.exists())

    def test_live_is_only_allowed_for_researchers(self):
        for provider in ("codex", "claude"):
            for role in ("builder", "reviewer", "rescuer", "verifier"):
                with self.subTest(provider=provider, role=role):
                    result = self.invoke(provider, role=role, live=True)
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertIn("--live is allowed only with --role researcher", result.stderr)
                    self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_claude_researcher_requires_live_before_launch(self):
        result = self.invoke("claude", role="researcher", agent="researcher")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("Claude has no cached search", result.stderr)
        self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_researcher_uses_requested_search_mode_and_keeps_notes(self):
        for provider, live, mode in (("codex", False, "cached"), ("codex", True, "live"),
                                     ("claude", True, "live")):
            with self.subTest(provider=provider, mode=mode):
                note = self.target / "docs/research/note.md"
                note.unlink(missing_ok=True)
                result = self.invoke(provider, role="researcher", live=live, env={"FAKE_NOTE": "1"})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(note.read_bytes(), b"fixture research note")
                call = json.loads(self.calls.read_text(encoding="utf-8"))
                self.assertTrue(call["prompt"].startswith(
                    f"Search mode: {mode}.\n\nResearch the question from the lead."
                ), call["prompt"])
                self.assertTrue(call["prompt"].endswith("\n\n" + PROMPT))
                if provider == "codex":
                    self.assertIn(f'web_search="{mode}"', call["args"])
                    self.assertIn("workspace-write", call["args"])
                    self.assertFalse(any("writable_roots" in arg for arg in call["args"]))
                else:
                    self.assertEqual(call["args"], [
                        "-p", "--output-format", "json", "--agent", "researcher", "--model",
                        "fixture-model", "--effort", "medium", "--permission-mode", "dontAsk",
                        "--tools", "Read,Grep,Glob,Write,WebSearch,WebFetch", "--allowedTools",
                        "Read,Grep,Glob,Edit(docs/research/**),WebSearch,WebFetch",
                    ])
        self.assertEqual([(row["role"], row["result"]) for row in self.rows()],
                         [("researcher", "done")] * 3)

    def test_researcher_edit_outside_notes_rejects_even_if_agent_fails(self):
        for provider in ("codex", "claude"):
            with self.subTest(provider=provider):
                tracked = self.target / "tracked.txt"
                tracked.write_bytes(b"already dirty")
                result = self.invoke(provider, role="researcher", live=provider == "claude",
                                     env={"FAKE_EDIT": "1", "FAKE_NOTE": "1", "FAKE_STATUS": "17"})
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertIn("status file changed: 'tracked.txt'", result.stderr)
                self.assertNotIn("docs/research/note.md", result.stderr)
        self.assertEqual([(row["role"], row["result"]) for row in self.rows()],
                         [("researcher", "rejected: changed outside docs/research")] * 2)

    def test_verifier_uses_builder_with_verify_instructions_first(self):
        for provider in ("codex", "claude"):
            with self.subTest(provider=provider):
                result = self.invoke(provider, role="verifier", env={"FAKE_TEMP": "1"})
                self.assertEqual(result.returncode, 0, result.stderr)
                call = json.loads(self.calls.read_text(encoding="utf-8"))
                verify, _, rest = call["prompt"].partition("\n\n")
                self.assertTrue(verify.startswith("Verifier instructions"), call["prompt"])
                for instruction in ("task's tests", "spec's real-result check",
                                    "commands and their actual output", "no edits, no staging, no commits",
                                    "Verdict line: VERIFIED or NOT VERIFIED, and why"):
                    self.assertIn(instruction, verify)
                self.assertTrue(call["prompt"].endswith("\n\n" + PROMPT))
                if provider == "codex":
                    self.assertTrue(rest.startswith(CODEX_FIRST_LINE["builder"]))
                    self.assertIn("workspace-write", call["args"])
                    self.assertIn('web_search="disabled"', call["args"])
                    self.assertFalse(any("writable_roots" in arg for arg in call["args"]))
                    self.assertTrue((self.target / ".agent-tmp" / "test-result.txt").is_file())
                else:
                    self.assertEqual(rest, self.worktree_note() + "\n\n" + PROMPT)
                    self.assertEqual(call["args"], [
                        "-p", "--output-format", "json", "--agent", "builder", "--model",
                        "fixture-model", "--effort", "medium", "--permission-mode", "dontAsk",
                        "--tools", "Read,Grep,Glob,Bash", "--allowedTools", f"Read,Grep,Glob,{TEST_RULES}",
                    ])
        self.assertEqual([(row["role"], row["result"]) for row in self.rows()],
                         [("verifier", "done")] * 2)

    def test_verifier_change_under_research_directory_is_rejected(self):
        note = self.target / "docs/research/note.md"
        for provider in ("codex", "claude"):
            with self.subTest(provider=provider):
                note.unlink(missing_ok=True)
                result = self.invoke(provider, role="verifier", env={"FAKE_NOTE": "1"})
                self.assertEqual(result.returncode, 3, result.stderr)
                self.assertIn("status file changed: 'docs/research/note.md'", result.stderr)
        self.assertEqual([(row["role"], row["result"]) for row in self.rows()],
                         [("verifier", "rejected: worktree changed")] * 2)

    def test_interrupted_verifier_with_change_is_rejected_with_exit_130(self):
        result = self.invoke("claude", role="verifier",
                             env={"FAKE_INTERRUPT": "1", "FAKE_EDIT": "1"})
        self.assertEqual(result.returncode, 130, result.stderr)
        self.assertIn("status file changed: 'tracked.txt'", result.stderr)
        row, = self.rows()
        self.assertEqual((row["role"], row["result"]),
                         ("verifier", "rejected: worktree changed"))

    def test_researcher_and_verifier_require_task_branch_and_role_agent(self):
        for role in ("researcher", "verifier"):
            with self.subTest(role=role):
                result = self.invoke(role=role, task="T-23")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("worktree must be on branch feat/T-23", result.stderr)
                result = self.invoke(role=role, agent="reviewer")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn(f"--role {role} requires --agent", result.stderr)
                self.assertFalse(self.calls.exists())
        self.assertEqual(self.rows(), [])

    def test_agent_failure_is_logged_and_status_is_preserved(self):
        result = self.invoke(env={"FAKE_STATUS": "17", "FAKE_BAD_OUTPUT": "1"})
        self.assertEqual(result.returncode, 17, result.stderr)
        self.assertEqual(result.stdout, "invalid output\n")
        row, = self.rows()
        self.assertEqual(row["result"], "failed")
        for field in ("session_id", "tokens", "token_source"):
            self.assertEqual(row[field], UNAVAILABLE)

    def assert_unclaimed_commit_rejected(self, provider, role, tokens):
        result = self.invoke(provider, role=role, env={"FAKE_UNCLAIMED_COMMIT": "1",
                                                     "FAKE_STATUS": "17"})
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("BLOCKED: files outside the claim for T-22:", result.stderr)
        self.assertIn("unclaimed.txt", result.stderr)
        self.assertEqual(self.git(self.target, "show", "HEAD:unclaimed.txt"), "fixture change")
        row, = self.rows()
        self.assertEqual((row["provider"], row["role"], row["result"], row["tokens"]),
                         (provider, role, "rejected", tokens))

    def test_codex_build_rejects_unclaimed_commit_using_callers_hook(self):
        self.assert_unclaimed_commit_rejected("codex", "builder", "19")

    def test_claude_rescue_rejects_unclaimed_commit_using_callers_hook(self):
        self.assert_unclaimed_commit_rejected("claude", "rescuer", "30")

    def test_missing_callers_hook_rejects_failed_agent_even_with_task_hook_present(self):
        (self.lead / HOOK).unlink()
        result = self.invoke(env={"FAKE_STATUS": "17"})
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn(f"no trusted claims hook at {self.lead / HOOK}", result.stderr)
        self.assertEqual(self.rows()[0]["result"], "rejected")

    def test_detached_worktree_after_failed_rescue_is_rejected(self):
        result = self.invoke(role="rescuer", env={"FAKE_DETACH": "1", "FAKE_STATUS": "17"})
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("worktree must be on branch feat/T-22", result.stderr)
        self.assertEqual(self.rows()[0]["result"], "rejected")

    def test_range_uses_callers_head_pinned_before_agent_runs(self):
        base = self.git(self.lead, "rev-parse", "HEAD")
        claims = pathlib.Path(".workflow/claims.md")
        (self.lead / claims).write_text("T-22 | tracked.txt, unclaimed.txt\n", encoding="utf-8")
        self.git(self.lead, "add", claims)
        self.git(self.lead, "commit", "-m", "Extend fixture claim")
        expanded = self.git(self.lead, "rev-parse", "HEAD")
        self.git(self.lead, "update-ref", "refs/heads/lead", base)

        result = self.invoke(role="rescuer", env={"FAKE_MOVE_BASE": expanded,
                                                  "FAKE_UNCLAIMED_COMMIT": "1"})

        self.assertEqual(self.git(self.lead, "rev-parse", "HEAD"), expanded)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("BLOCKED: files outside the claim for T-22:", result.stderr)
        self.assertEqual(self.rows()[0]["result"], "rejected")

    def test_claimed_checkpoints_are_accepted_on_both_providers(self):
        base = self.git(self.target, "rev-parse", "HEAD")
        for provider, role in (("claude", "builder"), ("codex", "rescuer")):
            with self.subTest(provider=provider, role=role):
                agent = "builder" if provider == "claude" else None
                result = self.invoke(provider, role=role, agent=agent, env={"FAKE_CHECKPOINTS": "1"})
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(self.git(self.target, "log", "--format=%s", f"{base}..HEAD"),
                                 "second fixture checkpoint\nfirst fixture checkpoint")
                self.assertEqual(self.git(self.target, "status", "--short"), "")
                base = self.git(self.target, "rev-parse", "HEAD")
        self.assertEqual([row["result"] for row in self.rows()], ["done", "done"])

    def test_codex_reviewer_can_use_detached_worktree_read_only(self):
        self.git(self.target, "checkout", "--detach")
        result = self.invoke(role="reviewer")
        self.assertEqual(result.returncode, 0, result.stderr)
        call = self.call("reviewer")
        self.assertEqual(call["args"], [
            "exec", "--json", "--cd", str(self.target), "--sandbox", "read-only",
            "-m", "fixture-model", "-c", "model_reasoning_effort=medium",
            "-c", "approval_policy=never", "-c", 'web_search="disabled"', "-",
        ])
        self.assertEqual(call["tmpdir"], str(self.root))
        self.assertFalse((self.target / ".agent-tmp").exists())
        row, = self.rows()
        self.assertEqual(row["result"], "done")

    def test_claude_reviewer_edit_is_rejected_even_if_agent_fails(self):
        result = self.invoke("claude", role="reviewer", agent="reviewer",
                             env={"FAKE_EDIT": "1", "FAKE_STATUS": "17"})
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("status file changed", result.stderr)
        self.assertEqual(self.call()["args"], [
            "-p", "--output-format", "json", "--agent", "reviewer", "--model",
            "fixture-model", "--effort", "medium", "--permission-mode", "dontAsk",
            "--allowedTools", "Read,Grep,Glob",
        ])
        row, = self.rows()
        self.assertEqual(row["result"], "rejected: worktree changed")
        self.assertEqual(row["tokens"], "30")

    def test_interrupted_reviewer_is_verified_and_logged_with_exit_130(self):
        for edit in ("", "1"):
            with self.subTest(edit=edit):
                result = self.invoke("claude", role="reviewer", agent="reviewer",
                                     env={"FAKE_INTERRUPT": "1", "FAKE_EDIT": edit})
                self.assertEqual(result.returncode, 130, result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                if edit:
                    self.assertIn("status file changed", result.stderr)
        self.assertEqual([row["result"] for row in self.rows()],
                         ["failed", "rejected: worktree changed"])


class BriefCheckTests(unittest.TestCase):
    """plan.py --brief --check can exit 1 from an uncaught exception, with only a traceback on stderr."""

    def test_brief_check_crash_shows_planner_stderr(self):
        import importlib.util
        from unittest import mock

        spec = importlib.util.spec_from_file_location("agent_run", RUNNER)
        agent_run = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(agent_run)
        crash = subprocess.CompletedProcess([], 1, stdout="", stderr="Traceback ...\nKeyError: 'id'\n")
        with mock.patch.object(agent_run.subprocess, "run", return_value=crash):
            with self.assertRaises(ValueError) as caught:
                agent_run.validate_builder_brief("T-1", pathlib.Path("."), {})
        self.assertEqual(str(caught.exception), "Traceback ...\nKeyError: 'id'")


if __name__ == "__main__":
    unittest.main()
