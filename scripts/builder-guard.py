#!/usr/bin/env python3
"""PreToolUse hook for the Claude builder: refuse work outside a task worktree.

A task worktree is a linked Git worktree on a feat/<task-id> branch.
- Edit, Write and NotebookEdit: a file in a Git repository must be in a task worktree.
- Bash: the command must start in a task worktree, by its folder or with `cd <worktree path> &&`.
This stops mistakes, not a determined agent: it does not read the rest of a Bash command.
Exit 2 blocks the call and shows the reason to the builder. The agent file sets onFailure: block.
"""

import json
import os
import pathlib
import re
import shlex
import subprocess
import sys

# A leading `cd` with a plain, quoted or escaped path, alone or followed by `&&`.
LEADING_CD = re.compile(r"""\s*cd\s+(?:--\s+)?((?:'[^']*'|"[^"$`\\]*"|\\.|[^\s'"\\;&|<>()$`])+)\s*(?:&&|$)""")


def git(folder, *args):
    # Ignore Git variables that could point at another checkout.
    env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    result = subprocess.run(["git", "-C", str(folder), *args], env=env, capture_output=True, text=True)
    return result.stdout.removesuffix("\n") if result.returncode == 0 else None


def problem(folder):
    """Return why this folder is not in a task worktree, or None. Outside Git: 'not in Git'."""
    dirs = git(folder, "rev-parse", "--path-format=absolute", "--absolute-git-dir", "--git-common-dir")
    if dirs is None:
        # Git also fails on a repository it cannot read or does not trust. Only a folder with no .git above is outside.
        if any(os.path.lexists(parent / ".git") for parent in (folder, *folder.parents)):
            return "is in a repository that Git cannot read"
        return "not in Git"
    git_dir, common_dir = dirs.splitlines()
    if git(folder, "rev-parse", "--is-inside-work-tree") != "true":
        return "is inside a Git directory"
    if os.path.samefile(git_dir, common_dir):
        return "is in a main checkout"
    branch = git(folder, "symbolic-ref", "--quiet", "HEAD") or "no branch"
    if not re.fullmatch(r"refs/heads/feat/.+", branch):
        return f"is on {branch.removeprefix('refs/heads/')}, not on a feat/<task-id> branch"
    return None


def refusal(event):
    cwd = pathlib.Path(event["cwd"])
    tool, tool_input = event["tool_name"], event["tool_input"]
    if tool == "Bash":
        command = tool_input["command"]
        match = LEADING_CD.match(command)
        if not match and re.match(r"\s*cd\b", command):
            return "cannot read the folder in this `cd`. Use `cd <worktree path> &&`."
        folder = cwd
        if match:
            # `cd` drops `..` from the text of the path, before it follows links.
            folder = pathlib.Path(os.path.normpath(cwd / os.path.expanduser(shlex.split(match.group(1))[0])))
        reason = problem(folder) if folder.is_dir() else "does not exist"
        return reason and f"{folder} {reason}. Start the command with `cd <worktree path> &&`."
    path = (cwd / (tool_input.get("file_path") or tool_input["notebook_path"])).resolve()
    folder = path.parent
    while not folder.is_dir():
        folder = folder.parent
    reason = problem(folder)
    if reason and reason != "not in Git":
        return f"{path} {reason}. Edit only files in your task worktree."
    return None


def main():
    reason = refusal(json.load(sys.stdin))
    if reason:
        print(f"builder-guard: {reason} If the lead gave you no worktree path, stop and report.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
