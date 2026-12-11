#!/usr/bin/env python3
"""Run one benchmark run: run.py <W> <A|B|C> <run-id> [--cap-minutes N] [--dry]

See HARNESS.md. --dry replaces the agent command with `true` (harness check only).
"""
import argparse
import csv
import datetime
import hashlib
import json
import os
import pathlib
import re
import shutil
import signal
import subprocess
import sys
import time

BENCH = pathlib.Path.home() / "Projects" / "phase7-bench"  # logical path (symlink since 2026-12-10 19:42Z); never resolve
WORKFLOW = pathlib.Path.home() / "Projects" / "Multiagent-workflow"
CLAUDE_PROJECTS = pathlib.Path.home() / ".claude" / "projects"
CODEX_SESSIONS = pathlib.Path.home() / ".codex" / "sessions"
PROMPTS = ("A.md", "lead-B.md", "lead-C.md", "lead-common.md")
EXCLUDES = [":!AGENTS.md", ":!CLAUDE.md", ":!.workflow", ":!.githooks", ":!.gitattributes",
            ":!docs/specs", ":!docs/decisions.md", ":!project-log", ":!.agent-tmp"]
BENCH_GIT = ["-c", "user.name=bench", "-c", "user.email=bench@local", "-c", "commit.gpgsign=false"]


def sh(cmd, cwd=None, check=True, **kw):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, **kw)
    if check and r.returncode:
        raise SystemExit(f"command failed ({r.returncode}): {' '.join(map(str, cmd))}\n{r.stdout}\n{r.stderr}")
    return r


def git(repo, *args, check=True):
    return sh(["git", "-C", str(repo), *args], check=check).stdout.strip()


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.isoformat().replace("+00:00", "Z")


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def claude_project_dir(path):
    """Claude Code stores transcripts under ~/.claude/projects/<cwd with non-alphanumerics as '-'>."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(path))


def save_usage(dest):
    r = sh([sys.executable, str(WORKFLOW / "scripts" / "usage.py"), "--json"], check=False)
    dest.write_text(r.stdout if r.returncode == 0 else json.dumps({"error": r.stderr.strip()}))


def agent_command(config, model):
    flags = ["--output-format", "json", "--model", model, "--effort", "medium", "--max-turns", "300",
             "--permission-mode", "acceptEdits", "--allowedTools", "Bash Read Edit Write Grep Glob",
             "--disallowedTools", "Agent Task WebFetch WebSearch Workflow advisor ScheduleWakeup CronCreate CronDelete CronList RemoteTrigger"]
    return ["claude", "-p", *flags]


def agent_prompt(w, config, run_tmp, cap):
    task = (BENCH / "tasks" / f"{w}.md").read_text()
    if config == "A":
        return (BENCH / "prompts" / "A.md").read_text() + "\n" + task
    common = (BENCH / "prompts" / "lead-common.md").read_text()
    common = common.replace("$RUN_TMP", str(run_tmp)).replace("$CAP_MINUTES", str(cap))
    return common + "\n" + (BENCH / "prompts" / f"lead-{config}.md").read_text() + "\n" + task


def run_agent(cmd, cwd, env, prompt, out, err, timeout):
    """Start the agent in its own process group; kill the group at the timeout."""
    with open(out, "wb") as so, open(err, "wb") as se:
        env = {**env, "PWD": str(cwd)}  # logical (symlink) path; the kernel cwd is the real path
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=so, stderr=se,
                             start_new_session=True)
        try:
            p.stdin.write(prompt.encode())
            p.stdin.close()
        except BrokenPipeError:
            pass
        try:
            return p.wait(timeout=timeout), False
        except subprocess.TimeoutExpired:
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(p.pid, sig)
                except ProcessLookupError:
                    break
                try:
                    p.wait(timeout=30)
                    break
                except subprocess.TimeoutExpired:
                    continue
            return p.wait(), True


def copy_logs(run, repo):
    logs = run / "logs"
    (logs / "claude").mkdir(parents=True, exist_ok=True)
    (logs / "codex").mkdir(parents=True, exist_ok=True)
    copied = []
    # The A/lead session runs in repo/; nested reviewer sessions run in sibling worktrees repo-T-N.
    # Since 2026-12-10 19:42Z the bench path is a symlink: Claude Code may name the project folder after
    # either the symlink path or the real path (with "agent tests"), so look under both.
    for base in sorted({claude_project_dir(repo), claude_project_dir(repo.resolve())}):
        for d in sorted(CLAUDE_PROJECTS.glob(base + "*")):
            if d.name == base or re.fullmatch(re.escape(base) + r"-T-[0-9]+", d.name):
                shutil.copytree(d, logs / "claude" / d.name, dirs_exist_ok=True)
                copied.append(str(d))
    ids = []
    runs_csv = repo / ".workflow" / "runs.csv"
    if runs_csv.exists():
        with open(runs_csv, newline="") as f:
            ids = [r["session_id"] for r in csv.DictReader(f)
                   if r.get("provider") == "codex" and r.get("session_id", "unavailable") != "unavailable"]
    for sid in ids:
        for p in CODEX_SESSIONS.rglob(f"*{sid}*.jsonl"):
            shutil.copy2(p, logs / "codex" / p.name)
            copied.append(str(p))
    return copied, ids


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("workload")
    ap.add_argument("config", choices=("A", "B", "C"))
    ap.add_argument("run_id")
    ap.add_argument("--cap-minutes", type=int, default=120)
    ap.add_argument("--dry", action="store_true", help="replace the agent command with `true`")
    a = ap.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", a.run_id):
        ap.error("run id: letters, digits, . _ - only")
    w, config = a.workload, a.config
    start_dir = BENCH / "starts" / w
    task_file = BENCH / "tasks" / f"{w}.md"
    test_cmd = BENCH / "bin" / f"test-{w}.sh"
    trees = json.loads((BENCH / "start-trees.json").read_text())
    for p in (start_dir, task_file, test_cmd):
        if not p.exists():
            ap.error(f"missing {p}")
    if w not in trees:
        ap.error(f"no recorded start tree for {w}")
    sums = dict(reversed(line.split()) for line in (BENCH / "prompts" / "SHA256SUMS").read_text().splitlines())
    hashes = {name: sha256(BENCH / "prompts" / name) for name in PROMPTS}
    if any(sums.get(n) != h for n, h in hashes.items()):
        raise SystemExit("prompts differ from prompts/SHA256SUMS; refusing to run")

    # 1. Run folder and clone.
    run = BENCH / "runs" / a.run_id
    if run.exists():
        raise SystemExit(f"{run} exists; refusing")
    run.mkdir(parents=True)
    repo, tmp = run / "repo", run / "tmp"
    tmp.mkdir()
    sh(["git", "clone", "-q", str(start_dir), str(repo)])
    git(repo, "remote", "remove", "origin")
    tree = git(repo, "rev-parse", "HEAD^{tree}")
    if tree != trees[w]:
        raise SystemExit(f"start tree {tree} != recorded {trees[w]}; aborting")
    start_commit = git(repo, "rev-parse", "HEAD")

    # 2. Workflow overlay for B and C, committed on feature/bench (never main, no ALLOW_MAIN).
    overlay = None
    if config in ("B", "C"):
        git(repo, "switch", "-q", "-c", "feature/bench")
        env = {k: v for k, v in os.environ.items() if k not in ("ALLOW_MAIN", "SKIP_CLAIMS")}
        r = sh([str(WORKFLOW / "install.sh"), "project", str(repo)], env=env)
        (run / "install.log").write_text(r.stdout + r.stderr)
        agents = repo / "AGENTS.md"
        text = agents.read_text()
        if "<TEST_CMD>" not in text:
            raise SystemExit("AGENTS.md has no <TEST_CMD> placeholder (existing AGENTS.md kept?)")
        text = text.replace("<TEST_CMD>", str(test_cmd))
        text = text.replace("`<LINT_CMD>`", "none").replace("`<BUILD_CMD>`", "none")
        text = text.replace("`<src/payments/**>`, `<src/auth/**>`", "none in this project")
        agents.write_text(text)
        git(repo, "add", "-A")
        r = sh(["git", "-C", str(repo), *BENCH_GIT, "commit", "-q", "-m", "workflow overlay"], env=env)
        overlay = git(repo, "rev-parse", "HEAD")
        if git(repo, "rev-parse", "--verify", "main") != start_commit:
            raise SystemExit("main moved during the overlay; aborting")

    # 3. meta.json
    model = "sonnet" if config == "A" else "opus"
    start = now()
    meta = {
        "workload": w, "config": config, "run_id": a.run_id, "dry": a.dry,
        "start_tree": tree, "start_commit": start_commit, "overlay_commit": overlay,
        "prompt_hashes": hashes, "task_hash": sha256(task_file), "cap_minutes": a.cap_minutes,
        "claude_version": sh(["claude", "--version"]).stdout.strip(),
        "codex_version": sh(["codex", "--version"]).stdout.strip(),
        "workflow_commit": git(WORKFLOW, "rev-parse", "HEAD"),
        "workflow_dirty": bool(git(WORKFLOW, "status", "--porcelain")),
        "test_command": str(test_cmd), "model": model, "effort": "medium",
        "start_utc": iso(start), "start_epoch": int(start.timestamp()),
    }
    (run / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")

    # 4. Codex usage at start (Claude figures there are stale; readings.csv holds Tim's typed ones).
    save_usage(run / "usage-start.json")

    # 5. Agent.
    prompt = agent_prompt(w, config, tmp, a.cap_minutes)
    (run / "prompt.txt").write_text(prompt)
    cmd = ["true"] if a.dry else agent_command(config, model)
    env = {k: v for k, v in os.environ.items() if k not in ("ALLOW_MAIN", "SKIP_CLAIMS")}
    env.update(RUN_TMP=str(tmp), CAP_MINUTES=str(a.cap_minutes),
               BASH_DEFAULT_TIMEOUT_MS="1800000", BASH_MAX_TIMEOUT_MS="7200000")
    t0 = time.monotonic()
    rc, killed = run_agent(cmd, repo, env, prompt, run / "agent.json", run / "agent.err",
                           (a.cap_minutes + 10) * 60)
    wall = time.monotonic() - t0

    # 6. End time, Codex usage, the agent's own row.
    end = now()
    save_usage(run / "usage-end.json")
    agent_json = None
    try:
        agent_json = json.loads((run / "agent.json").read_text())
    except (ValueError, OSError):
        pass
    result = "killed" if killed else ("failed" if rc or (agent_json or {}).get("is_error") else "done")
    top = run / "runs-top.csv"
    shutil.copy(WORKFLOW / "templates" / "project" / ".workflow" / "runs.csv", top)
    rec = [sys.executable, str(WORKFLOW / "scripts" / "telemetry.py"), "record-run", "--runs", str(top),
           "--task", "T-0", "--role", "lead", "--provider", "claude", "--model", model, "--effort", "medium",
           "--attempt", "1", "--started", iso(start), "--ended", iso(end), "--result", result]
    if isinstance(agent_json, dict):
        rec += ["--claude-json", str(run / "agent.json")]
    r = sh(rec, check=False)
    if r.returncode:
        print("record-run failed:", r.stderr, file=sys.stderr)

    # 7. Final diff (B and C: on feature/bench).
    notes = []
    if config in ("B", "C"):
        branch = git(repo, "branch", "--show-current", check=False)
        if branch != "feature/bench":
            notes.append(f"repo was on '{branch}' at the end; switched to feature/bench")
            r = sh(["git", "-C", str(repo), "switch", "-q", "feature/bench"], check=False)
            if r.returncode:
                notes.append("switch failed: " + r.stderr.strip())
    git(repo, "add", "-A")
    diff = sh(["git", "-C", str(repo), "diff", "--cached", "--binary", start_commit, "--", ".", *EXCLUDES])
    (run / "final.diff").write_text(diff.stdout)
    stat = sh(["git", "-C", str(repo), "diff", "--cached", "--stat", start_commit, "--", ".", *EXCLUDES])
    (run / "final.stat").write_text(stat.stdout)

    # 8. Transcripts and Codex logs.
    copied, codex_ids = copy_logs(run, repo)

    meta.update(end_utc=iso(end), end_epoch=int(end.timestamp()), wall_seconds=round(wall, 1),
                returncode=rc, killed=killed, result=result, final_branch=git(repo, "branch", "--show-current"),
                final_head=git(repo, "rev-parse", "HEAD"), notes=notes, logs_copied=copied,
                codex_session_ids=codex_ids,
                session_id=(agent_json or {}).get("session_id") if isinstance(agent_json, dict) else None)
    (run / "meta.json").write_text(json.dumps(meta, indent=1) + "\n")

    # 9. Leakage scan.
    sh([sys.executable, str(BENCH / "scan.py"), str(run)], check=False)
    print(json.dumps({k: meta[k] for k in ("run_id", "result", "wall_seconds", "killed", "returncode")}))


if __name__ == "__main__":
    main()
