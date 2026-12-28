#!/usr/bin/env python3
"""Run an agent in a linked Git worktree and record its telemetry."""

import argparse
import datetime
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
REJECTED_RESEARCH = "rejected: changed outside docs/research"
REJECTED_BUILD = "rejected"
RESEARCH_DIR = "docs/research/"
CLAIMS_HOOK = pathlib.Path(".githooks/pre-commit")
GUARDED_ROLES = ("reviewer", "researcher", "verifier")
BUILD_ROLES = ("builder", "rescuer")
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
    # A literal body can end with one or two apostrophes immediately before its delimiter.
    match = re.search(r"""^developer_instructions = ('''|"{3})(.*?)\1(?!')""",
                      text, re.DOTALL | re.MULTILINE)
    if not match or not match.group(2).strip():
        raise ValueError(f"no developer_instructions in {path}")
    return match.group(2).strip()


def rescuer_instructions():
    text = RESCUE_PROCEDURE.read_text(encoding="utf-8")
    match = re.search(r"^## Rescuer instructions[ \t]*\n(.*?)(?=^## |\Z)", text,
                      re.DOTALL | re.MULTILINE)
    if not match or not match.group(1).strip():
        raise ValueError(f"missing or empty '## Rescuer instructions' in {RESCUE_PROCEDURE}")
    return match.group(1).strip()


TEST_COMMAND = re.compile(r"^Commands: test `([^`]+)`", re.MULTILINE)
CLAUDE_GIT_RULES = "Bash(pwd),Bash(git status),Bash(git add -- *),Bash(git commit -m *)"
CLAUDE_BUILD_NOTE = (
    "Run only the project's test command, in whole or in part, and these Git commands from the task "
    "worktree: `pwd`, `git status`, `git add -- <claimed paths>`, `git commit -m <message>`."
)
VERIFY_INSTRUCTIONS = (
    "Verifier instructions take precedence over the builder instructions. Run the task's tests and "
    "the spec's real-result check. Report the commands and their actual output. Change nothing: "
    "no edits, no staging, no commits. End with a Verdict line: VERIFIED or NOT VERIFIED, and why."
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
    for value in (args.task, args.model, args.effort):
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


def git_dirs(root, env):
    rev_parse = ("-C", str(root), "rev-parse", "--path-format=absolute")
    return tuple(pathlib.Path(git_output(git(env, *rev_parse, flag))).resolve(strict=True)
                 for flag in ("--absolute-git-dir", "--git-common-dir"))


def require_registered_worktree(root, git_dir):
    # Git records the path back to the checkout in the linked worktree's metadata.
    backpointer = os.fsdecode((git_dir / "gitdir").read_bytes()).removesuffix("\n")
    marker = root / ".git"
    if marker.is_symlink() or (git_dir / backpointer).resolve(strict=True) != marker:
        raise ValueError("Git directory is registered to a different worktree")


def require_task_branch(root, task, env):
    branch = git(env, "-C", str(root), "symbolic-ref", "--quiet", "HEAD")
    if branch.returncode or git_output(branch) != f"refs/heads/feat/{task}":
        raise ValueError(f"worktree must be on branch feat/{task}")


def worktree_for(args, env):
    current = git(env, "rev-parse", "--show-toplevel")
    if current.returncode:
        raise ValueError("run agent-run.py from the main project or its lead worktree")
    caller = pathlib.Path(git_output(current)).resolve(strict=True)
    root = args.worktree.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("worktree must be a directory")
    git_args = ("-C", str(root))
    toplevel = git_output(git(env, *git_args, "rev-parse", "--show-toplevel"))
    if not root.samefile(toplevel):
        raise ValueError("worktree must be the root of a Git checkout")
    if root.samefile(caller):
        raise ValueError("worktree must differ from the caller's checkout")
    git_dir, common_dir = git_dirs(root, env)
    if git_dir == common_dir:
        raise ValueError("worktree must be a linked worktree")
    _, caller_common_dir = git_dirs(caller, env)
    if common_dir != caller_common_dir or git_dir.parent != common_dir / "worktrees":
        raise ValueError("worktree Git directories must belong to the caller's repository")
    require_registered_worktree(root, git_dir)
    if args.role != "reviewer":
        require_task_branch(root, args.task, env)
    project = common_dir.parent
    if not root.parent.samefile(project.parent):
        expected = project.parent / f"{project.name}-{args.task}"
        raise ValueError(f"worktree must be next to the main project; expected location: {expected}")
    return root, caller, (git_dir, common_dir)


def validate_builder_brief(task, caller, env):
    planner = pathlib.Path(__file__).resolve().with_name("plan.py")
    brief = subprocess.run([sys.executable, planner, "--brief", task, "--check", "--root", caller],
                           cwd=caller, env=env, capture_output=True, text=True)
    # A clean --check prints missing fields to stdout and nothing to stderr. An uncaught exception in
    # plan.py also exits 1, with a traceback on stderr: show its stderr then.
    if brief.returncode == 1 and brief.stdout.strip() and not brief.stderr.strip():
        raise ValueError("builder brief is incomplete:\n" + brief.stdout.rstrip("\n"))
    if brief.returncode:
        raise ValueError(brief.stderr.strip() or f"plan.py --brief --check exited with status {brief.returncode}")


def codex_temp_dir(root, env, common_dir):
    temp_dir = root / ".agent-tmp"
    if temp_dir.is_symlink():
        raise ValueError("worktree .agent-tmp must not be a symlink")
    temp_dir.mkdir(exist_ok=True)
    exclude = pathlib.Path(git_output(git(
        env, "-C", str(root), "rev-parse", "--git-path", "info/exclude"
    )))
    exclude = root / exclude
    if not exclude.resolve().is_relative_to(common_dir):
        raise ValueError("Git exclude file must be inside the caller's common Git directory")
    exclude.parent.mkdir(parents=True, exist_ok=True)
    with exclude.open("a+b") as stream, telemetry.exclusive_lock(stream):
        stream.seek(0)
        contents = stream.read()
        if b".agent-tmp/" not in contents.splitlines():
            if contents and not contents.endswith(b"\n"):
                stream.write(b"\n")
            stream.write(b".agent-tmp/\n")
    return str(temp_dir)


def agent_command(args, root, env, git_roots):
    reviewer = args.role == "reviewer"
    if args.provider == "codex":
        if not reviewer:
            env["TMPDIR"] = codex_temp_dir(root, env, git_roots[1])
        command = [
            "codex", "exec", "--json", "--cd", str(root), "--sandbox",
            "read-only" if reviewer else "workspace-write",
            "-m", args.model, "-c", f"model_reasoning_effort={args.effort}",
            "-c", "approval_policy=never", "-c", f'web_search="{args.web_search}"',
        ]
        if args.role in BUILD_ROLES:
            writable_roots = json.dumps([str(path) for path in git_roots], ensure_ascii=False)
            command += ["-c", "sandbox_workspace_write.network_access=false",
                        "-c", f"sandbox_workspace_write.writable_roots={writable_roots}"]
        return command + ["-"]
    command = [
        "claude", "-p", "--output-format", "json", "--agent", args.agent,
        "--model", args.model, "--effort", args.effort,
    ]
    if reviewer:
        command += ["--permission-mode", "dontAsk", "--allowedTools", "Read,Grep,Glob"]
    elif args.role == "researcher":
        command += [
            "--permission-mode", "dontAsk", "--tools", "Read,Grep,Glob,Write,WebSearch,WebFetch",
            "--allowedTools", f"Read,Grep,Glob,Edit({RESEARCH_DIR}**),WebSearch,WebFetch",
        ]
    elif args.role == "verifier":
        command += [
            "--permission-mode", "dontAsk", "--tools", "Read,Grep,Glob,Bash",
            "--allowedTools", f"Read,Grep,Glob,{test_command_rules(root)}",
        ]
    else:
        # In print mode, acceptEdits needs an explicit Edit rule, which also covers Write.
        command += [
            "--permission-mode", "acceptEdits",
            "--allowedTools", f"Edit(./**),{test_command_rules(root)},{CLAUDE_GIT_RULES}",
        ]
    return command


def agent_prompt(args, root):
    instructions = []
    if args.role == "researcher":
        instructions.append(f"Search mode: {args.web_search}.")
    elif args.role == "verifier":
        instructions.append(VERIFY_INSTRUCTIONS)
    elif args.role == "rescuer":
        instructions.append(rescuer_instructions())

    if args.provider == "codex":
        instructions.append(codex_instructions(args.agent))
    elif args.role == "researcher":
        path = WORKFLOW_ROOT / "agents" / "claude" / "researcher.md"
        _, separator, body = path.read_text(encoding="utf-8").partition("\n---\n")
        body = body.removeprefix("<!-- Generated from roles/researcher.md. -->\n").strip()
        if not separator or not body:
            raise ValueError(f"no researcher instructions in {path}")
        instructions.append(body)
    elif args.role in BUILD_ROLES:
        instructions.append(CLAUDE_BUILD_NOTE)
    if args.provider == "claude" and args.role in (*BUILD_ROLES, "verifier"):
        instructions.append(f"Your task worktree is {root} on branch feat/{args.task}. The runner checked both. "
                            "Your commands start there, so do not add `cd`.")
    return b"\n\n".join([*(item.encode() for item in instructions), args.prompt_file.read_bytes()])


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


def check_build(task, root, env, caller, base, start_head, git_roots):
    env = {**env, "GIT_NO_REPLACE_OBJECTS": "1"}
    if git_dirs(root, env) != git_roots:
        raise ValueError("worktree Git directories changed during the run")
    require_registered_worktree(root, git_roots[0])
    require_task_branch(root, task, env)
    git_args = ("-C", str(root))
    ancestor = git(env, *git_args, "merge-base", "--is-ancestor", start_head, "HEAD")
    if ancestor.returncode == 1:
        raise ValueError("task branch rewrote its pre-run history")
    git_output(ancestor)
    hook = caller / CLAIMS_HOOK
    if not hook.is_file() or not hook.resolve().is_relative_to(caller):
        raise ValueError(f"no trusted claims hook at {hook}")
    checked = subprocess.run(["/bin/sh", hook, "--check-range", base], cwd=root, env=env,
                             stdin=subprocess.DEVNULL, stdout=sys.stderr)
    if checked.returncode:
        raise ValueError(f"claims range check exited with status {checked.returncode}")


def run(args, command, root, env, prompt, runs, snapshot=None, build_check=None):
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
        verify = [*guard, "verify", root, snapshot]
        if args.role == "researcher":
            verify.extend(("--allow", RESEARCH_DIR))
        check = subprocess.run(verify, env=env, stdout=sys.stderr)
        changed = check.returncode == 1
        if not interrupted:
            status = 3 if changed else status or check.returncode
    rejection = None
    if changed:
        rejection = REJECTED_RESEARCH if args.role == "researcher" else REJECTED
    if build_check is not None:
        try:
            check_build(args.task, root, env, *build_check)
        except (OSError, RuntimeError, ValueError) as error:
            print(f"agent-run: {error}", file=sys.stderr)
            rejection = REJECTED_BUILD
            if not interrupted:
                status = 3
    result = rejection or (FAILED if status else DONE)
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
        options.add_argument("--role", required=True, choices=("builder", "rescuer", *GUARDED_ROLES))
        options.add_argument("--live", action="store_true", help="use live web search for a researcher")
        options.add_argument("--worktree", type=pathlib.Path, required=True)
        options.add_argument("--prompt-file", type=pathlib.Path, required=True)
        options.add_argument("--runs", type=pathlib.Path)
        options.add_argument("--attempt", type=int, default=1)
        if provider == "claude":
            options.add_argument("--agent", help="Claude agent name (required for builder and reviewer)")
        else:
            options.add_argument("--agent", help="Codex agent file whose instructions go into the "
                                 "prompt (defaults by role; builder for rescuer and verifier)")
    args = parser.parse_args()
    if not re.fullmatch(r"T-[0-9]+", args.task):
        parser.error("--task must have the form T-N")
    if args.live and args.role != "researcher":
        parser.error("--live is allowed only with --role researcher")
    args.web_search = "disabled"
    if args.role == "researcher":
        if args.provider == "claude" and not args.live:
            parser.error("Claude has no cached search; --role researcher requires --live")
        args.web_search = "live" if args.live else "cached"
    if args.role in ("rescuer", "researcher", "verifier"):
        agent = "researcher" if args.role == "researcher" else "builder"
        if args.agent not in (None, agent):
            parser.error(f"--role {args.role} requires --agent {agent}")
        args.agent = agent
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
        root, caller, git_roots = worktree_for(args, env)
        if args.role == "builder":
            validate_builder_brief(args.task, caller, env)
        prompt = agent_prompt(args, root)
        runs = args.runs or caller / ".workflow" / "runs.csv"
        validate_run(args, runs)
        build_check = None
        if args.role in BUILD_ROLES:
            base = git_output(git(env, "-C", str(caller), "rev-parse", "--verify", "HEAD^{commit}"))
            start_head = git_output(git(env, "-C", str(root), "rev-parse", "--verify", "HEAD^{commit}"))
            build_check = (caller, base, start_head, git_roots)
        command = agent_command(args, root, env, git_roots)
        if args.role in GUARDED_ROLES:
            with tempfile.TemporaryDirectory(prefix="agent-guard-") as temp:
                return run(args, command, root, env, prompt, runs, pathlib.Path(temp) / "snapshot.json")
        return run(args, command, root, env, prompt, runs, build_check=build_check)
    except (OSError, RuntimeError, ValueError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
