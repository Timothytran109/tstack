#!/usr/bin/env python3
"""Run an agent in a linked Git worktree and record its telemetry."""

import argparse
import datetime
import fcntl
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

# Do not leave a bytecode cache in the workflow checkout that installed projects call into.
sys.dont_write_bytecode = True
import telemetry


DONE = "done"
FAILED = "failed"
REJECTED = "rejected: worktree changed"
WORKFLOW_ROOT = pathlib.Path(__file__).resolve().parent.parent
# `codex exec` does not load Codex agent files, so the role's instructions go into the prompt.
CODEX_AGENTS = WORKFLOW_ROOT / "agents" / "codex"
RESCUE_PROCEDURE = WORKFLOW_ROOT / "procedures" / "rescue.md"


def codex_instructions(agent):
    if not re.fullmatch(r"[a-z][a-z0-9-]*", agent):
        raise ValueError(f"invalid agent name: {agent}")
    path = CODEX_AGENTS / f"{agent}.toml"
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValueError(f"no Codex agent file: {path}") from None
    match = re.search(r'^developer_instructions = """(.*?)"""', text, re.DOTALL | re.MULTILINE)
    if not match or not match.group(1).strip():
        raise ValueError(f"no developer_instructions in {path}")
    return match.group(1).strip()


def rescuer_instructions():
    text = RESCUE_PROCEDURE.read_text(encoding="utf-8")
    match = re.search(r"^## Rescuer instructions[ \t]*\n(.*?)(?=^## |\Z)", text,
                      re.DOTALL | re.MULTILINE)
    if not match or not match.group(1).strip():
        raise ValueError(f"missing or empty '## Rescuer instructions' in {RESCUE_PROCEDURE}")
    return match.group(1).strip()


TEST_COMMAND = re.compile(r"^Commands: test `([^`]+)`", re.MULTILINE)
CLAUDE_BUILD_NOTE = (
    "In this run you may run only the project's test command, in whole or in part (for example one "
    "test file). Do not stage or commit: leave the changes for the lead, who commits."
)


def test_command_rules(root):
    """Bash allow rules for each part of the test command in the worktree's AGENTS.md."""
    try:
        text = (root / "AGENTS.md").read_text(encoding="utf-8")
    except FileNotFoundError:
        raise ValueError("no AGENTS.md in the worktree, so the test command is unknown") from None
    match = TEST_COMMAND.search(text)
    command = match.group(1).strip() if match else ""
    if not command or "<" in command:
        raise ValueError("AGENTS.md has no filled-in test command ('Commands: test `...`')")
    parts = [part.strip() for part in re.split(r"&&|\|\||;|\|", command)]
    if not all(parts):
        raise ValueError(f"cannot split the test command into parts: {command}")
    # A trailing " *" also matches the part with no extra arguments.
    return ",".join(f"Bash({part} *)" for part in dict.fromkeys(parts))


def validate_run(args, runs):
    for value in (args.task, args.model, args.effort, DONE, FAILED, REJECTED):
        if any(character in value for character in ",\n\r"):
            raise ValueError("runs.csv values cannot contain commas or newlines")
    try:
        with runs.open("rb") as stream:
            if stream.readline().rstrip(b"\r\n") != telemetry.RUN_HEADER:
                raise ValueError(telemetry.HEADER_ERROR)
    except FileNotFoundError:
        raise ValueError(telemetry.HEADER_ERROR) from None


def git(env, *args):
    return subprocess.run(["git", *args], env=env, capture_output=True)


def git_output(result):
    if result.returncode:
        raise ValueError(os.fsdecode(result.stderr).strip() or "Git command failed")
    return os.fsdecode(result.stdout).removesuffix("\n")


def worktree_for(args, env):
    root = args.worktree.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("worktree must be a directory")
    git_args = ("-C", str(root))
    toplevel = git_output(git(env, *git_args, "rev-parse", "--show-toplevel"))
    if not root.samefile(toplevel):
        raise ValueError("worktree must be the root of a Git checkout")
    current = git(env, "rev-parse", "--show-toplevel")
    caller = pathlib.Path(git_output(current)) if current.returncode == 0 else pathlib.Path.cwd()
    if root.samefile(caller):
        raise ValueError("worktree must differ from the caller's checkout")
    rev_parse = (*git_args, "rev-parse", "--path-format=absolute")
    git_dir = pathlib.Path(git_output(git(env, *rev_parse, "--git-dir")))
    common_dir = git_output(git(env, *rev_parse, "--git-common-dir"))
    if git_dir.samefile(common_dir):
        raise ValueError("worktree must be a linked worktree")
    if args.role != "reviewer":
        branch = git(env, *git_args, "symbolic-ref", "--quiet", "HEAD")
        if branch.returncode or git_output(branch) != f"refs/heads/feat/{args.task}":
            raise ValueError(f"worktree must be on branch feat/{args.task}")
    return root, caller


def codex_temp_dir(root, env):
    temp_dir = root / ".agent-tmp"
    if temp_dir.is_symlink():
        raise ValueError("worktree .agent-tmp must not be a symlink")
    temp_dir.mkdir(exist_ok=True)
    exclude = pathlib.Path(git_output(git(
        env, "-C", str(root), "rev-parse", "--git-path", "info/exclude"
    )))
    exclude = root / exclude
    exclude.parent.mkdir(parents=True, exist_ok=True)
    with exclude.open("a+b") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX)
        stream.seek(0)
        contents = stream.read()
        if b".agent-tmp/" not in contents.splitlines():
            if contents and not contents.endswith(b"\n"):
                stream.write(b"\n")
            stream.write(b".agent-tmp/\n")
    return str(temp_dir)


def agent_command(args, root, env):
    reviewer = args.role == "reviewer"
    if args.provider == "codex":
        if not reviewer:
            env["TMPDIR"] = codex_temp_dir(root, env)
        return [
            "codex", "exec", "--json", "--cd", str(root), "--sandbox",
            "read-only" if reviewer else "workspace-write",
            "-m", args.model, "-c", f"model_reasoning_effort={args.effort}",
            "-c", "approval_policy=never", "-",
        ]
    command = [
        "claude", "-p", "--output-format", "json", "--agent", args.agent,
        "--model", args.model, "--effort", args.effort,
    ]
    if reviewer:
        command += ["--permission-mode", "dontAsk", "--allowedTools", "Read,Grep,Glob"]
    else:
        # Builders and rescuers may edit files and run the test command, nothing else.
        command += ["--permission-mode", "acceptEdits", "--allowedTools", test_command_rules(root)]
    return command


def decoded_json(data):
    try:
        return telemetry.fields(json.loads(data))
    except (ValueError, RecursionError):
        return {}


def agent_telemetry(provider, output):
    if provider == "claude":
        return telemetry.claude_result(decoded_json(output))
    for line in output.splitlines():
        event = decoded_json(line)
        if event.get("type") == "thread.started":
            session = telemetry.text_value(event.get("thread_id"))
            if session != telemetry.UNAVAILABLE:
                return telemetry.codex_session(telemetry.default_sessions_dir(), session)
    return {}


def run(args, command, root, env, prompt, runs, snapshot=None):
    guard = [sys.executable, str(pathlib.Path(__file__).resolve().with_name("review-guard.py"))]
    if snapshot is not None:
        check = subprocess.run([*guard, "snapshot", root, snapshot], env=env, stdout=sys.stderr)
        if check.returncode:
            return 2

    started = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    output = b""
    interrupted = False
    try:
        completed = subprocess.run(command, cwd=root, env=env, input=prompt, stdout=subprocess.PIPE)
        status, output = completed.returncode, completed.stdout
        if status < 0:
            status = 128 - status
    except KeyboardInterrupt:
        interrupted = True
        status = 130
    except OSError as error:
        print(f"agent-run: {error}", file=sys.stderr)
        status = 127 if isinstance(error, FileNotFoundError) else 126
    ended = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)

    changed = False
    if snapshot is not None:
        check = subprocess.run([*guard, "verify", root, snapshot], env=env, stdout=sys.stderr)
        changed = check.returncode == 1
        if not interrupted:
            status = 3 if changed else status or check.returncode
    result = FAILED if status else DONE
    if changed:
        result = REJECTED
    seconds = (ended - started) // datetime.timedelta(seconds=1)
    row = {
        **agent_telemetry(args.provider, output),
        "date": started.date().isoformat(), "task_id": args.task, "role": args.role,
        "agent": args.provider, "attempt": args.attempt, "minutes": seconds // 60,
        "result": result, "started_at": telemetry.format_time(started),
        "ended_at": telemetry.format_time(ended), "seconds": seconds,
        "provider": args.provider, "model": args.model, "effort": args.effort,
    }
    try:
        telemetry.append_run(runs, row)
    except (OSError, ValueError) as error:
        print(f"agent-run: {error}", file=sys.stderr)
        status = status or 2
    sys.stdout.buffer.write(output)
    return status


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    providers = parser.add_subparsers(dest="provider", required=True)
    for provider in ("codex", "claude"):
        options = providers.add_parser(provider)
        for option in ("task", "model", "effort"):
            options.add_argument(f"--{option}", required=True)
        options.add_argument("--role", required=True, choices=("builder", "reviewer", "rescuer"))
        options.add_argument("--worktree", type=pathlib.Path, required=True)
        options.add_argument("--prompt-file", type=pathlib.Path, required=True)
        options.add_argument("--runs", type=pathlib.Path)
        options.add_argument("--attempt", type=int, default=1)
        if provider == "claude":
            options.add_argument("--agent", help="Claude agent name (required for builder and "
                                 "reviewer roles, defaults to builder for a rescue)")
        else:
            options.add_argument("--agent", help="Codex agent file whose instructions go into the "
                                 "prompt (builder for builds and rescues, reviewer for reviews)")
    args = parser.parse_args()
    if not re.fullmatch(r"T-[0-9]+", args.task):
        parser.error("--task must have the form T-N")
    if args.role == "rescuer":
        if args.agent not in (None, "builder"):
            parser.error("--role rescuer requires --agent builder")
        args.agent = "builder"
    elif args.agent is None:
        if args.provider == "claude":
            parser.error("--agent is required for Claude builder and reviewer runs")
        args.agent = args.role
    try:
        env = os.environ.copy()
        # Ignore Git overrides that could point validation at a different checkout.
        for name in git_output(git(env, "rev-parse", "--local-env-vars")).splitlines():
            env.pop(name, None)
        env.pop("GIT_CEILING_DIRECTORIES", None)
        root, caller = worktree_for(args, env)
        prompt = args.prompt_file.read_bytes()
        instructions = []
        if args.role == "rescuer":
            instructions.append(rescuer_instructions().encode())
        if args.provider == "codex":
            instructions.append(codex_instructions(args.agent).encode())
        elif args.role != "reviewer":
            instructions.append(CLAUDE_BUILD_NOTE.encode())
        prompt = b"\n\n".join([*instructions, prompt])
        runs = args.runs or caller / ".workflow" / "runs.csv"
        validate_run(args, runs)
        command = agent_command(args, root, env)
        if args.role == "reviewer":
            with tempfile.TemporaryDirectory(prefix="agent-review-") as temp:
                return run(args, command, root, env, prompt, runs, pathlib.Path(temp) / "snapshot.json")
        return run(args, command, root, env, prompt, runs)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
