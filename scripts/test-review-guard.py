#!/usr/bin/env python3
"""Exercise review-guard.py with Git fixture repositories."""
import hashlib
import json
import os
import pathlib
import runpy
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock


SCRIPT = pathlib.Path(__file__).resolve().with_name("review-guard.py")


class ReviewGuard(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = pathlib.Path(temp.name)
        self.worktree = self.root / "worktree"
        self.worktree.mkdir()
        self.out = self.root / "snapshot.json"
        self.tracked = self.worktree / "tracked.txt"
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        self.git("init", "-q")
        self.git("symbolic-ref", "HEAD", "refs/heads/fixture")
        self.tracked.write_bytes(b"original\n")
        (self.worktree / ".gitignore").write_bytes(b"ignored.txt\n")
        self.git("add", ".")
        self.git("commit", "-qm", "initial fixture")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com",
             "-c", "core.hooksPath=/dev/null", "-C", str(self.worktree), *args],
            capture_output=True, check=True, env=self.env,
        ).stdout

    def run_guard(self, command, *args, status=0):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), command, *(str(arg) for arg in args)],
            capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result

    def snapshot(self):
        self.run_guard("snapshot", self.worktree, self.out)
        return json.loads(self.out.read_text(encoding="utf-8"))

    def verify(self, *args, status=0):
        return self.run_guard("verify", self.worktree, self.out, *args, status=status).stdout.splitlines()

    def test_clean_and_ignored_files(self):
        index = self.worktree / ".git" / "index"
        before = index.read_bytes(), index.stat().st_mtime_ns
        data = self.snapshot()
        self.assertEqual(data["head"], self.git("rev-parse", "HEAD").decode().strip())
        self.assertEqual(data["ref"], "refs/heads/fixture")
        self.assertEqual(data["index"], hashlib.sha256(self.git("ls-files", "-s")).hexdigest())
        self.assertEqual(data["status"], [])
        self.assertEqual(data["files"], {})
        (self.worktree / "ignored.txt").write_bytes(b"ignored\n")
        self.assertEqual(self.verify(), [])
        self.assertEqual((index.read_bytes(), index.stat().st_mtime_ns), before)

    def test_tracked_edit(self):
        self.snapshot()
        self.tracked.write_bytes(b"changed\n")
        self.assertEqual(self.verify(status=1), ["status changed", "status file changed: 'tracked.txt'"])

    def test_allow_ignores_only_file_changes_under_the_directory(self):
        research = self.worktree / "docs/research"
        research.mkdir(parents=True)
        note = research / "note.md"
        note.write_bytes(b"tracked note\n")
        self.git("add", "docs/research/note.md")
        self.git("commit", "-qm", "track a research note")
        self.tracked.write_bytes(b"dirty before snapshot\n")
        self.snapshot()
        note.write_bytes(b"updated note\n")
        (research / "new.md").write_bytes(b"new note\n")
        self.assertEqual(self.verify("--allow", "docs/research/"), [])
        self.assertIn("status file changed: 'docs/research/note.md'", self.verify(status=1))
        sibling = self.worktree / "docs/research-other.md"
        sibling.touch()
        self.assertEqual(self.verify("--allow", "docs/research/", status=1),
                         ["status changed", "status file changed: 'docs/research-other.md'"])
        sibling.unlink()
        self.tracked.write_bytes(b"dirty after snapshot\n")
        self.assertEqual(self.verify("--allow", "docs/research/", status=1),
                         ["status file changed: 'tracked.txt'"])

    def test_allow_keeps_index_and_refs_in_scope(self):
        research = self.worktree / "docs/research"
        research.mkdir(parents=True)
        self.snapshot()
        self.git("mv", "tracked.txt", "docs/research/note.md")
        self.assertEqual(self.verify("--allow", "docs/research/", status=1),
                         ["index changed", "status changed", "status file changed: 'tracked.txt'"])
        self.git("restore", "--staged", "tracked.txt")
        self.snapshot()
        (research / "new.md").touch()
        self.git("add", "docs/research/new.md")
        self.assertEqual(self.verify("--allow", "docs/research/", status=1), ["index changed"])
        self.git("tag", "new-tag")
        self.assertEqual(self.verify("--allow", "docs/research/", status=1),
                         ["index changed", "refs changed"])

    def test_allow_requires_a_relative_directory_on_verify(self):
        self.snapshot()
        for path in ("", "docs/research", "/docs/research/", "docs/../research/", "C:/research/"):
            with self.subTest(path=path):
                self.verify("--allow", path, status=2)
        self.run_guard("snapshot", self.worktree, self.out, "--allow", "docs/research/", status=2)

    def test_snapshot_belongs_to_resolved_worktree(self):
        other = self.root / "other"
        self.git("worktree", "add", "-q", "--detach", str(other))
        self.git("checkout", "-q", "--detach", "HEAD")
        alias = self.root / "alias"
        alias.symlink_to(self.worktree, target_is_directory=True)
        self.run_guard("snapshot", alias, self.out)
        data = json.loads(self.out.read_text(encoding="utf-8"))
        self.assertEqual(data["worktree"], str(self.worktree.resolve()))
        self.assertEqual(self.verify(), [])
        result = self.run_guard("verify", other, self.out, status=2)
        self.assertIn("snapshot is from a different worktree", result.stderr)

    def test_edit_of_already_dirty_file(self):
        self.tracked.write_bytes(b"dirty\n")
        data = self.snapshot()
        self.assertEqual(data["status"], [" M tracked.txt"])
        self.assertEqual(data["files"], {"tracked.txt": hashlib.sha256(b"\0dirty\n").hexdigest()})
        self.tracked.write_bytes(b"other\n")
        self.assertEqual(self.verify(status=1), ["status file changed: 'tracked.txt'"])

    def test_executable_bit_of_already_dirty_file(self):
        self.git("config", "core.filemode", "false")
        self.tracked.write_bytes(b"dirty\n")
        self.tracked.chmod(0o644)
        self.snapshot()
        self.tracked.chmod(0o744)
        self.assertEqual(self.verify(status=1), ["status file changed: 'tracked.txt'"])

    def test_unreadable_file(self):
        self.tracked.write_bytes(b"dirty\n")
        self.snapshot()
        self.tracked.chmod(0)
        if os.access(self.tracked, os.R_OK):
            self.skipTest("fixture file is still readable")
        self.assertEqual(self.verify(status=1), ["status file changed: 'tracked.txt'"])
        self.assertEqual(self.snapshot()["files"]["tracked.txt"], "unreadable")
        self.assertEqual(self.verify(), [])

    def test_fifo_replacing_a_dirty_file(self):
        self.tracked.write_bytes(b"dirty\n")
        self.snapshot()
        self.tracked.unlink()
        os.mkfifo(self.tracked)
        self.assertEqual(self.verify(status=1), ["status file changed: 'tracked.txt'"])
        self.assertEqual(self.snapshot()["files"]["tracked.txt"], "special:fifo")
        self.assertEqual(self.verify(), [])

    def test_socket_marker(self):
        file_digest = runpy.run_path(str(SCRIPT))["file_digest"]
        # Use socket metadata because the sandbox can forbid binding a Unix socket.
        lstat = pathlib.Path.lstat

        def socket_lstat(path):
            if path == self.tracked:
                return mock.Mock(st_mode=stat.S_IFSOCK)
            return lstat(path)

        with mock.patch.object(pathlib.Path, "lstat", socket_lstat):
            self.assertEqual(file_digest(self.worktree, self.tracked.name), "special:socket")

    def test_new_untracked_file(self):
        self.snapshot()
        (self.worktree / "new.txt").write_bytes(b"new\n")
        self.assertIn("status file changed: 'new.txt'", self.verify(status=1))

    def test_staged_change(self):
        self.tracked.write_bytes(b"dirty\n")
        self.snapshot()
        self.git("add", "tracked.txt")
        self.assertEqual(self.verify(status=1), ["index changed", "status changed"])

    def test_commit(self):
        self.snapshot()
        self.git("commit", "--allow-empty", "-qm", "empty fixture commit")
        self.assertEqual(self.verify(status=1), ["head changed", "refs changed"])

    def test_commit_in_another_worktree(self):
        other = self.root / "other"
        self.git("worktree", "add", "-qb", "other", str(other))
        self.snapshot()
        self.git("-C", str(other), "commit", "--allow-empty", "-qm", "commit on another branch")
        self.assertEqual(self.verify(status=1), ["refs changed"])
        help_text = " ".join(self.run_guard("--help").stdout.split())
        self.assertIn("Refs and stash are repository-wide.", help_text)
        self.assertIn("Rerun the review", help_text)

    def test_branch_switch(self):
        self.git("branch", "other")
        self.snapshot()
        self.git("checkout", "-q", "other")
        self.assertEqual(self.verify(status=1), ["ref changed"])

    def test_detached_checkout(self):
        self.snapshot()
        self.git("checkout", "-q", "--detach", "HEAD")
        self.assertEqual(self.verify(status=1), ["ref changed"])
        self.assertIsNone(self.snapshot()["ref"])
        self.assertEqual(self.verify(), [])

    def test_new_tag(self):
        self.snapshot()
        self.git("tag", "new-tag")
        self.assertEqual(self.verify(status=1), ["refs changed"])

    def test_stash(self):
        self.snapshot()
        self.tracked.write_bytes(b"stash this\n")
        self.git("stash", "push", "-qm", "fixture stash")
        self.assertEqual(self.verify(status=1), ["refs changed", "stash changed"])

    def test_rename_with_missing_source_and_newline_in_destination(self):
        name = "renamed\nfile.txt"
        self.git("mv", "tracked.txt", name)
        data = self.snapshot()
        self.assertEqual(data["status"], [f"R  {name}", "tracked.txt"])
        self.assertEqual(data["files"]["tracked.txt"], "missing")
        self.assertEqual(data["files"][name], hashlib.sha256(b"\0original\n").hexdigest())
        self.assertEqual(self.verify(), [])

    def test_symlink_target_is_hashed_without_following_it(self):
        link = self.worktree / "link"
        link.symlink_to("missing-a")
        self.snapshot()
        link.unlink()
        link.symlink_to("missing-b")
        self.assertEqual(self.verify(status=1), ["status file changed: 'link'"])

    def test_symlink_replacing_a_tracked_directory(self):
        folder = self.worktree / "folder"
        folder.mkdir()
        self.git("mv", "tracked.txt", "folder/tracked.txt")
        self.git("commit", "-qm", "track a file in a subdirectory")
        (folder / "tracked.txt").unlink()
        folder.rmdir()
        (self.root / "tracked.txt").write_bytes(b"outside the worktree\n")
        folder.symlink_to(self.root, target_is_directory=True)
        self.assertEqual(self.snapshot()["files"]["folder/tracked.txt"], "missing")
        self.assertEqual(self.verify(), [])

    def test_output_inside_worktree_is_refused(self):
        inside = self.worktree / "snapshot.json"
        alias = self.root / "alias"
        alias.symlink_to(self.worktree, target_is_directory=True)
        paths = [inside, alias / inside.name]
        upper = self.root / "WORKTREE"
        if upper.exists() and upper.samefile(self.worktree):
            paths.append(upper / inside.name)
        for path in paths:
            with self.subTest(path=path):
                result = self.run_guard("snapshot", self.worktree, path, status=2)
                self.assertIn("outside the worktree", result.stderr)
                self.assertFalse(inside.exists())

    def test_bad_snapshot_and_bad_worktree(self):
        valid = self.snapshot()
        for value in ("{", "{}", json.dumps(dict(valid, files=[]))):
            with self.subTest(value=value):
                self.out.write_text(value, encoding="utf-8")
                self.verify(status=2)
        self.run_guard("snapshot", self.root, self.out, status=2)


class Reviewer(unittest.TestCase):
    def test_claude_reviewer_tools(self):
        reviewer = SCRIPT.parents[1] / "agents" / "claude" / "reviewer.md"
        frontmatter = reviewer.read_text(encoding="utf-8").split("---", 2)[1]
        fields = dict(line.split(": ", 1) for line in frontmatter.strip().splitlines())
        self.assertEqual(fields["tools"].split(", "), ["Read", "Grep", "Glob"])
        self.assertEqual(fields["disallowedTools"].split(", "), ["Bash", "Edit", "Write", "NotebookEdit"])


if __name__ == "__main__":
    unittest.main()
