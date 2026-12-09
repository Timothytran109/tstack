#!/usr/bin/env python3
"""Pick an execution path for each task in .workflow/TASKS.md and print the order of waves.

Paths: direct (the lead does it), single builder, parallel builders, dependency-aware builders.
The choice is deterministic: it reads TASKS.md and claims.md and makes no model calls.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

PATHS = {
    "direct": "Direct",
    "single": "Single builder",
    "parallel": "Parallel builders",
    "dependency": "Dependency-aware builders",
}
WILDCARD = re.compile(r"[*?\[]")
CLAIMS_FILE = ".workflow/claims.md"


class PlanError(Exception):
    pass


def project_root():
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return pathlib.Path.cwd()
    return pathlib.Path(top)


def cells(line):
    line = line.strip()
    if not line.startswith("|"):
        return None
    return [cell.strip() for cell in line.strip("|").split("|")]


def read_tasks(path):
    """Rows of the first Markdown table with an ID column, keyed by lower-case header."""
    header, rows = None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        row = cells(line)
        if row is None:
            if header is not None and rows:
                break
            continue
        if header is None:
            names = [name.lower() for name in row]
            if "id" in names:
                header = names
            continue
        if all(set(cell) <= set("-: ") for cell in row):
            continue
        record = dict(zip(header, row + [""] * (len(header) - len(row))))
        if record.get("id"):
            rows.append(record)
    if header is None:
        raise PlanError(f"no task table with an ID column in {path}")
    for column in ("depends", "tier", "critical"):
        if column not in header:
            raise PlanError(f"TASKS.md has no {column.title()} column; update it from the template")
    return rows


def read_claims(path):
    claims = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("#") or "|" not in line:
            continue
        key, globs = line.split("|", 1)
        found = [glob.strip() for glob in globs.split(",") if glob.strip()]
        claims.setdefault(key.strip(), []).extend(found)
    return claims


def fixed_part(glob):
    match = WILDCARD.search(glob)
    return glob[:match.start()] if match else glob


def overlap(first, second):
    for a in first:
        for b in second:
            pa, pb = fixed_part(a), fixed_part(b)
            if pa.startswith(pb) or pb.startswith(pa):
                return True
    return False


def parse_task(row, claims):
    task_id = row["id"]
    tier = row.get("tier", "")
    if tier not in ("0", "1", "2", "3"):
        raise PlanError(f"{task_id}: Tier must be 0 to 3, got '{tier}'")
    critical = row.get("critical", "").lower()
    if critical not in ("yes", "no"):
        raise PlanError(f"{task_id}: Critical must be yes or no, got '{row.get('critical', '')}'")
    if task_id not in claims:
        raise PlanError(f"{task_id}: no claim in {CLAIMS_FILE}")
    depends = [dep for dep in re.split(r"[,\s]+", row.get("depends", "")) if dep and dep != "-"]
    return {"id": task_id, "tier": int(tier), "critical": critical == "yes",
            "depends": depends, "globs": claims[task_id]}


def not_direct_reason(task):
    if task["critical"]:
        return "critical"
    if task["tier"] >= 2:
        return f"tier {task['tier']}"
    wild = [glob for glob in task["globs"] if WILDCARD.search(glob) or glob.endswith("/")]
    if wild:
        return f"claim has a pattern ({wild[0]})"
    if len(task["globs"]) > 2:
        return f"claim lists {len(task['globs'])} files"
    return None


def reaches(edges, start, goal):
    seen, stack = set(), [start]
    while stack:
        node = stack.pop()
        if node == goal:
            return True
        if node not in seen:
            seen.add(node)
            stack.extend(edges[node])
    return False


def plan(rows, claims):
    tasks = [parse_task(row, claims) for row in rows]
    ids = [task["id"] for task in tasks]
    if len(set(ids)) != len(ids):
        raise PlanError("duplicate task IDs: " + ", ".join(sorted({i for i in ids if ids.count(i) > 1})))
    by_id = {task["id"]: task for task in tasks}
    unknown = sorted({f"{t['id']} -> {d}" for t in tasks for d in t["depends"] if d not in by_id})
    if unknown:
        raise PlanError("unknown dependency: " + ", ".join(unknown))

    # edges[a] holds tasks that must wait for a. Stated dependencies first.
    edges = {task_id: set() for task_id in ids}
    for task in tasks:
        for dep in task["depends"]:
            edges[dep].add(task["id"])
    explicit = {task_id: set(after) for task_id, after in edges.items()}
    shared = {task_id: set() for task_id in ids}
    for i, a in enumerate(tasks):
        for b in tasks[i + 1:]:
            if overlap(a["globs"], b["globs"]):
                first, second = (b, a) if reaches(explicit, b["id"], a["id"]) else (a, b)
                edges[first["id"]].add(second["id"])
                shared[second["id"]].add(first["id"])

    # Waves by dependency level (Kahn's algorithm, IDs in table order within a wave).
    waiting = {task_id: sum(task_id in after for after in edges.values()) for task_id in ids}
    waves, wave_of = [], {}
    ready = [task_id for task_id in ids if waiting[task_id] == 0]
    while ready:
        waves.append(ready)
        for task_id in ready:
            wave_of[task_id] = len(waves)
        following = []
        for task_id in ready:
            for nxt in edges[task_id]:
                waiting[nxt] -= 1
                if waiting[nxt] == 0:
                    following.append(nxt)
        ready = [task_id for task_id in ids if task_id in following]
    if len(wave_of) != len(ids):
        raise PlanError("dependency cycle among: " + ", ".join(i for i in ids if i not in wave_of))

    delegated = [task for task in tasks if not_direct_reason(task)]
    linked = {a for a, after in edges.items() if after} | {b for after in edges.values() for b in after}
    results = []
    for task in tasks:
        why_not = not_direct_reason(task)
        task_id = task["id"]
        if why_not is None:
            path = "direct"
            reason = (f"not critical, tier {task['tier']}, {len(task['globs'])} named file(s): "
                      "the lead does it in its own session")
        elif task_id in linked:
            path = "dependency"
            after = [f"after {d}" for d in task["depends"]]
            after += [f"shares files with {s}" for s in sorted(shared[task_id], key=ids.index)]
            reason = f"{why_not}; wave {wave_of[task_id]}" + (f" ({', '.join(after)})" if after else "")
        elif len(delegated) > 1:
            path = "parallel"
            reason = f"{why_not}; no dependencies or shared files: own worktree, runs with the others"
        else:
            path = "single"
            reason = f"{why_not}; the only delegated task"
        if task["critical"]:
            review = "required (critical: Sol high builds, Claude reviews)"
        elif task["tier"] >= 2:
            review = "required (tier 2 or 3)"
        else:
            review = "as LEAD.md says for tier 0 and 1"
        results.append({"id": task_id, "path": path, "label": PATHS[path], "reason": reason,
                        "wave": wave_of[task_id], "depends": task["depends"],
                        "shares_files_with": sorted(shared[task_id], key=ids.index),
                        "tests": "lead runs the full test command", "review": review})
    return {"tasks": results, "waves": waves}


def print_plan(result):
    for task in result["tasks"]:
        print(f"{task['id']}: {task['label']}. {task['reason']}")
        print(f"  verify: tests: {task['tests']}; review: {task['review']}")
    print("Waves:")
    for number, wave in enumerate(result["waves"], 1):
        print(f"  {number}: {', '.join(wave)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tasks", type=pathlib.Path, help="default: .workflow/TASKS.md of this git project")
    parser.add_argument("--claims", type=pathlib.Path, help="default: .workflow/claims.md of this git project")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    root = project_root()
    tasks_path = args.tasks or root / ".workflow" / "TASKS.md"
    claims_path = args.claims or root / CLAIMS_FILE
    try:
        result = plan(read_tasks(tasks_path), read_claims(claims_path))
    except (OSError, UnicodeDecodeError) as error:
        print(f"plan.py: {error}", file=sys.stderr)
        sys.exit(2)
    except PlanError as error:
        print(f"plan.py: {error}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(result))
    else:
        print_plan(result)


if __name__ == "__main__":
    main()
