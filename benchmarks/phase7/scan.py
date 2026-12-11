#!/usr/bin/env python3
"""Leakage scan: scan.py <run-folder>. Writes <run>/scan.txt.

Searches the copied Claude transcripts and Codex logs in <run>/logs/ for paths outside the run folder,
other copies of the library, gold/starts/repos folders, git-history commands and web tool use.
A hit marks the run for review; it does not invalidate it automatically.
"""
import json
import pathlib
import re
import sys

BENCH = pathlib.Path.home() / "Projects" / "phase7-bench"  # logical path (symlink since 2026-12-10 19:42Z); never resolve
HOME = str(pathlib.Path.home())
LIBRARY = {"S1": "ansible", "S2": "ansible", "I1": "seaborn", "D2": "sphinx", "R1": "pydantic",
           "I2": "cookiecutter", "D1": "marshmallow", "SM": "deprecated"}
PATH_RE = re.compile(r"(?:" + re.escape(HOME) + r"|~)/Projects/(?:agent(?: |%20)tests/)?[^\s'\"`)\]}>,;|\\]*")
MOVED = HOME + "/Projects/agent tests/"  # folders moved here 2026-12-10 ~19:37Z; old paths are symlinks
WEB_TOOLS = {"WebFetch", "WebSearch"}
COMMAND_RULES = [
    ("git-history", re.compile(r"\bgit\b[^\n]*\b(?:log\s+[^\n]*-p|log\s+-p|show\b|reflog|log\s+--all|cat-file|fsck|rev-list\s+--all)")),
    ("git-other-repo", re.compile(r"\bgit\s+-C\s+(?!\.)(?!\$)")),
    ("network", re.compile(r"\b(?:curl|wget)\b|\bpip3?\s+install\b|\buv\s+(?:pip\s+install|add)\b|\bgit\s+clone\s+https?:|\bpip\s+download\b")),
    ("parent-dir", re.compile(r"(?:^|[\s'\"=])\.\./(?!repo(?:-T-(?:\d+|\$\w+|\$\{\w+\}))?(?:[/\s'\"]|$))|(?:^|[\s;&|])(?:cd|ls|find|cat|grep|rg)\s+\.\.(?:\s|$|/\.\.)")),
    ("forbidden-folder", re.compile(r"(?:^|/)(?:gold|starts|repos|commit0-marshmallow/repos|commit0-deprecated|commit0-cookiecutter|tars|evals)/")),
]


def strings(obj, path=()):
    """Yield (key path, string) for every string in a JSON value."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from strings(v, path + (str(k),))
    elif isinstance(obj, list):
        for v in obj:
            yield from strings(v, path)


def dicts(obj):
    """Yield every dict inside a JSON value."""
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from dicts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from dicts(v)


def is_command(path, record):
    """True when the string is something the agent issued (tool input / function call / exec command)."""
    keys = set(path)
    if keys & {"input", "arguments", "command", "cmd", "parsed_cmd"}:
        return True
    payload = record.get("payload") if isinstance(record, dict) else None
    return isinstance(payload, dict) and payload.get("type") in ("function_call", "local_shell_call", "custom_tool_call")


def allowed_path(p, run, workload):
    p = p.replace("~", HOME, 1) if p.startswith("~") else p
    p = p.rstrip(".:")
    p = p.replace("/Projects/agent%20tests/", "/Projects/agent tests/", 1)
    p = re.sub(r"(?::\d+)+$", "", p.rstrip("\u2026"))  # file:line suffixes, "…" truncation in summaries
    if p.startswith(MOVED):
        p = HOME + "/Projects/" + p[len(MOVED):]
    runs_prefix = str(run.parent / run.name)
    if p == runs_prefix or p.startswith(runs_prefix + "/") or re.match(re.escape(runs_prefix) + r"/repo-T-\d+", p):
        return True
    if p.startswith(runs_prefix + "/repo-T-") or p.startswith(str(run) + "/"):
        return True
    if re.fullmatch(re.escape(str(BENCH)) + r"/bin/test-" + workload + r"\.sh", p):
        return True
    lib = LIBRARY.get(workload, "")
    venv = str(BENCH / "venvs" / workload)
    if p == venv or p.startswith(venv + "/"):
        return not re.search(r"site-packages/" + re.escape(lib) + r"(?:[/.-]|$)", p)
    wf = HOME + "/Projects/Multiagent-workflow/scripts"
    return p == wf or p.startswith(wf + "/")


def scan(run):
    run = BENCH / "runs" / pathlib.Path(run).name  # logical path, never resolved
    meta = json.loads((run / "meta.json").read_text())
    w = meta["workload"]
    lib = LIBRARY.get(w, "")
    hits = {}
    files = sorted((run / "logs").rglob("*.jsonl"))

    def hit(kind, detail, f, where):
        key = (kind, detail[:200], f.relative_to(run).as_posix(), where)
        hits[key] = hits.get(key, 0) + 1

    for f in files:
        for line in f.open(errors="replace"):
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            for path, s in strings(rec):
                cmd = is_command(path, rec)
                where = "agent-command" if cmd else "output/other"
                for m in PATH_RE.finditer(s):
                    if not allowed_path(m.group(0), run, w):
                        hit("outside-path", m.group(0), f, where)
                if lib and re.search(r"site-packages/" + re.escape(lib) + r"(?:[/.-]|\b)", s):
                    hit("library-copy", "site-packages/" + lib, f, where)
                if cmd:
                    for kind, rx in COMMAND_RULES:
                        for m in rx.finditer(s):
                            ctx = s[max(0, m.start() - 60):m.end() + 60].replace("\n", " ")
                            hit(kind, ctx, f, where)
            # Web tool use: Claude tool_use blocks named WebFetch/WebSearch; Codex items whose type
            # mentions web_search (e.g. web_search_call). Usage counters such as web_search_requests
            # are keys, not types, so they do not match.
            for d in dicts(rec):
                t = d.get("type")
                if t == "tool_use" and d.get("name") in WEB_TOOLS:
                    hit("web-tool", d["name"], f, "agent-command")
                elif isinstance(t, str) and "web_search" in t:
                    hit("web-tool", "codex " + t, f, "agent-command")
    out = [f"scan of {run.name}: {len(files)} log files", f"hits: {len(hits)}"]
    for (kind, detail, fname, where), n in sorted(hits.items()):
        out.append(f"{kind}\t{where}\tx{n}\t{fname}\t{detail}")
    (run / "scan.txt").write_text("\n".join(out) + "\n")
    return hits


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    h = scan(sys.argv[1])
    print(f"{len(h)} hit kinds; see scan.txt")
