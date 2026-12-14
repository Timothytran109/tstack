#!/usr/bin/env python3
"""Exercise the agent wrapper with fake agents and linked fixture worktrees."""

import csv
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
from telemetry import RUN_HEADER, UNAVAILABLE

RUNNER = pathlib.Path(__file__).resolve().with_name("agent-run.py")
RESCUE_PROCEDURE = pathlib.Path("procedures/rescue.md")
PROMPT = "Review this fixture.\nSecond line.\n"
AGENTS_MD = "# Rules\n\nCommands: test `python3 -m unittest -q && sh check.sh` · lint none\n"
TEST_RULES = "Bash(python3 -m unittest -q *),Bash(sh check.sh *)"
CLAUDE_NOTE = (
    "In this run you may run only the project's test command, in whole or in part (for example one "
    "test file). Do not stage or commit: leave the changes for the lead, who commits."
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
import sys

provider = pathlib.Path(sys.argv[0]).name
pathlib.Path(os.environ["FAKE_CALL"]).write_text(json.dumps({
    "provider": provider, "cwd": os.getcwd(), "args": sys.argv[1:],
    "prompt": sys.stdin.read(), "tmpdir": os.environ.get("TMPDIR"),
}))
if os.environ.get("FAKE_EDIT"):
    pathlib.Path("tracked.txt").write_text("reviewer edit")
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
        self.lead = self.root / "lead"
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
        (self.main / "AGENTS.md").write_text(AGENTS_MD, encoding="utf-8")
        self.git(self.main, "add", "tracked.txt", "AGENTS.md")
        self.git(self.main, "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "-m", "Add fixture")
        self.git(self.main, "worktree", "add", "-b", "lead", str(self.lead))
        self.git(self.main, "worktree", "add", "-b", "feat/T-22", str(self.target))

    def git(self, cwd, *args):
        result = subprocess.run(["git", "-C", cwd, *args], env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.rstrip("\n")

    def invoke(self, provider="codex", role="builder", worktree=None, cwd=None, task="T-22",
               explicit_runs=True, env=None, model="fixture-model", effort="medium", agent=None,
               runner=RUNNER):
        command = [
            sys.executable, runner, provider, "--task", task, "--role", role,
            "--worktree", worktree or self.target, "--model", model,
            "--effort", effort, "--prompt-file", self.prompt,
        ]
        if explicit_runs:
            command += ["--runs", self.runs, "--attempt", "2"]
        if agent is not None:
            command += ["--agent", agent]
        return subprocess.run(command, cwd=cwd or self.lead, env={**self.env, **(env or {})},
                              capture_output=True, text=True)

    def rows(self, path=None):
        with (path or self.runs).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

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
            self.assertEqual(prompt, CLAUDE_NOTE + "\n\n" + PROMPT)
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
                self.assertEqual(call["args"], [
                    "exec", "--json", "--cd", str(self.target), "--sandbox", "workspace-write",
                    "-m", "fixture-model", "-c", "model_reasoning_effort=medium",
                    "-c", "approval_policy=never", "-",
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
        runs.parent.mkdir()
        runs.write_bytes(RUN_HEADER + b"\n")
        result = self.invoke("claude", cwd=runs.parent, explicit_runs=False, agent="builder")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.call()["args"], [
            "-p", "--output-format", "json", "--agent", "builder", "--model",
            "fixture-model", "--effort", "medium", "--permission-mode", "acceptEdits",
            "--allowedTools", TEST_RULES,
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
                    "--allowedTools", TEST_RULES,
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

    def test_rescue_prompt_stops_at_the_next_level_two_heading(self):
        instructions = "Diagnose first.\n\n### Details\nReproduce it."
        runner = self.runner_with_rescue_procedure(
            f"# Rescue\n\n## Lead steps\nLead before.\n\n## Rescuer instructions\n\n"
            f"{instructions}\n\n## Verification\nLead after.\n"
        )
        result = self.invoke("claude", role="rescuer", agent="builder", runner=runner)
        self.assertEqual(result.returncode, 0, result.stderr)
        call = json.loads(self.calls.read_text(encoding="utf-8"))
        self.assertEqual(call["prompt"], instructions + "\n\n" + CLAUDE_NOTE + "\n\n" + PROMPT)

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

    def test_agent_failure_is_logged_and_status_is_preserved(self):
        result = self.invoke(env={"FAKE_STATUS": "17", "FAKE_BAD_OUTPUT": "1"})
        self.assertEqual(result.returncode, 17, result.stderr)
        self.assertEqual(result.stdout, "invalid output\n")
        row, = self.rows()
        self.assertEqual(row["result"], "failed")
        for field in ("session_id", "tokens", "token_source"):
            self.assertEqual(row[field], UNAVAILABLE)

    def test_codex_reviewer_can_use_detached_worktree_read_only(self):
        self.git(self.target, "checkout", "--detach")
        result = self.invoke(role="reviewer")
        self.assertEqual(result.returncode, 0, result.stderr)
        call = self.call("reviewer")
        self.assertEqual(call["args"], [
            "exec", "--json", "--cd", str(self.target), "--sandbox", "read-only",
            "-m", "fixture-model", "-c", "model_reasoning_effort=medium",
            "-c", "approval_policy=never", "-",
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


if __name__ == "__main__":
    unittest.main()
