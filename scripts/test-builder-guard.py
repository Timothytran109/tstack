#!/usr/bin/env python3
"""Check which tool calls builder-guard.py refuses, on throwaway repositories."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


GUARD = Path(__file__).resolve().with_name("builder-guard.py")


class BuilderGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.temp.name).resolve()
        cls.main, cls.task, cls.other = (cls.root / name for name in ("main", "main T-1", "main-other"))
        cls.git("init", "-q", "-b", "main", str(cls.main))
        cls.git("-C", str(cls.main), "-c", "user.name=t", "-c", "user.email=t@example.com",
                "commit", "-q", "--allow-empty", "-m", "init")
        cls.git("-C", str(cls.main), "worktree", "add", "-q", "-b", "feat/T-1", str(cls.task))
        cls.git("-C", str(cls.main), "worktree", "add", "-q", "-b", "other", str(cls.other))
        (cls.task / "sub").mkdir()

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    @staticmethod
    def git(*args):
        env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], env=env, check=True, capture_output=True)

    def check(self, allowed, tool, cwd=None, env=None, **tool_input):
        event = {"cwd": str(cwd or self.main), "tool_name": tool, "tool_input": tool_input}
        result = subprocess.run([sys.executable, str(GUARD)], input=json.dumps(event), text=True,
                                capture_output=True, env={**os.environ, **(env or {})})
        self.assertEqual(result.returncode, 0 if allowed else 2, (tool_input, result.stderr))
        self.assertEqual("builder-guard:" in result.stderr, not allowed)

    def test_edits(self):
        for allowed, path in (
            (True, self.task / "new/deep/a.py"),
            (True, self.root / "notes.txt"),
            (False, self.main / "a.py"),
            (False, self.main / "new/deep/a.py"),
            (False, self.main / ".git/config"),
            (False, self.task / "../main/a.py"),
            (False, self.other / "a.py"),
        ):
            for tool, field in (("Edit", "file_path"), ("Write", "file_path"), ("NotebookEdit", "notebook_path")):
                with self.subTest(tool=tool, path=path):
                    self.check(allowed, tool, **{field: str(path)})

    def test_edit_through_a_link_into_main(self):
        link = self.task / "link"
        link.symlink_to(self.main)
        self.addCleanup(link.unlink)
        self.check(False, "Edit", file_path=str(link / "a.py"))

    def test_cd_through_a_link_and_back_ends_where_the_shell_does(self):
        link = self.main / "link"
        link.symlink_to(self.task / "sub")
        self.addCleanup(link.unlink)
        self.check(False, "Bash", command=f"cd '{link}/..' && ls")

    def test_edit_in_main_on_a_task_branch(self):
        self.git("-C", str(self.main), "checkout", "-q", "-b", "feat/T-2")
        self.addCleanup(self.git, "-C", str(self.main), "checkout", "-q", "main")
        self.check(False, "Edit", file_path=str(self.main / "a.py"))

    def test_edit_in_a_repository_git_cannot_read(self):
        broken = self.root / "broken"
        (broken / ".git").mkdir(parents=True)
        self.check(False, "Edit", file_path=str(broken / "a.py"))

    def test_git_variables_do_not_change_the_answer(self):
        self.check(False, "Edit", file_path=str(self.main / "a.py"),
                   env={"GIT_DIR": str(self.main / ".git/worktrees/main T-1"), "GIT_WORK_TREE": str(self.task)})

    def test_commands_from_the_main_checkout(self):
        for allowed, command in (
            (True, f"cd '{self.task}' && git status"),
            (True, f'cd "{self.task}/sub" && ls'),
            (True, f"cd -- '{self.task}' && ls"),
            (True, "cd " + str(self.task).replace(" ", "\\ ")),
            (False, "git status"),
            (False, "echo x > a.py"),
            (False, f"cd '{self.task}'; echo x > a.py"),
            (False, f"cd '{self.main}' && ls"),
            (False, f"cd '{self.root}' && ls"),
            (False, f"cd '{self.root}/missing' && ls"),
        ):
            with self.subTest(command=command):
                self.check(allowed, "Bash", command=command)

    def test_commands_from_the_task_worktree(self):
        for allowed, command in (
            (True, "python3 -m unittest"),
            (True, "cd sub && ls"),
            (False, f"cd {self.main} && ls"),
            (False, f"cd {self.main}; ls"),
            (False, "cd $HOME && ls"),
        ):
            with self.subTest(command=command):
                self.check(allowed, "Bash", cwd=self.task, command=command)

    def test_unreadable_input_does_not_pass(self):
        result = subprocess.run([sys.executable, str(GUARD)], input="{}", text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
