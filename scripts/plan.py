#!/usr/bin/env python3
"""Pick an execution path for each task in .workflow/TASKS.md and print the order of waves.

Paths: direct (the lead does it), single builder, parallel builders, dependency-aware builders.
The choice is deterministic: it reads TASKS.md and claims.md and makes no model calls.
--brief <task-id> prints the context a builder needs: spec, criteria, files, dependencies, tests, retry rule.
Both outputs name acceptance criteria that no task's Done when column covers.
--archive <task-id> moves a merged task to project-log/tasks.md and releases its claim. It requires
a log row and a lead run. Builder paths also need a builder or rescuer run or a logged override.
The lead's own code also needs a review verdict unless it is logged as a small change, and a probe
waits for the defect counts of the tasks it covers.
Full Self-Coding delegates code and requires a successful independent review and passing verdict.
"""
import argparse
import csv
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

# Do not create a bytecode cache when reading the plan or refusing an archive.
sys.dont_write_bytecode = True
from full_self_coding import ModeError, mode_enabled
from telemetry import parse_time

PATHS = {
    "direct": "Direct",
    "single": "Single builder",
    "parallel": "Parallel builders",
    "dependency": "Dependency-aware builders",
}
WILDCARD = re.compile(r"[*?\[]")
CLAIMS_FILE = ".workflow/claims.md"
LOG_FILE = ".workflow/log.csv"
RUNS_FILE = ".workflow/runs.csv"
FINISHED_TASKS_FILE = "project-log/tasks.md"
SPEC_PATH = re.compile(r"docs/specs/[\w./-]+\.md")
TEST_COMMAND = re.compile(r"^Commands: test `([^`]+)`", re.M)
RETRY_RULE = ("If the same failure happens twice, or the task takes about 2x its estimate, stop and "
              "report with the Task Report. The lead then calls the rescuer once.")
MISSING = "missing"


class PlanError(Exception):
    pass


def project_root():
    try:
        top = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True,
                             text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return pathlib.Path.cwd()
    return pathlib.Path(top)


UNESCAPED_PIPE = re.compile(r"(?<!\\)\|")


def cells(line):
    """Cells of a Markdown table row. An escaped pipe (\\|) stays inside its cell."""
    line = line.strip()
    if not line.startswith("|"):
        return None
    inner = line[1:]
    if UNESCAPED_PIPE.search(inner[-1:]):
        inner = inner[:-1]
    return [cell.strip() for cell in UNESCAPED_PIPE.split(inner)]


def read_task_table(path):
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
    return header, rows


def read_tasks(path):
    header, rows = read_task_table(path)
    if header is None:
        raise PlanError(f"no task table with an ID column in {path}")
    for column in ("depends", "tier", "critical"):
        if column not in header:
            raise PlanError(f"TASKS.md has no {column.title()} column; update it from the template")
    return rows


def read_completed_rows(root):
    try:
        _, rows = read_task_table(root / FINISHED_TASKS_FILE)
    except FileNotFoundError:
        return []
    return rows


def read_completed_tasks(root):
    return {row["id"] for row in read_completed_rows(root)}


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


def documentation_only(globs):
    return bool(globs) and all(glob.lower().endswith(".md") for glob in globs)


def mode_code(globs, root):
    return not documentation_only(globs) or any(WILDCARD.search(glob) or (root / glob).is_dir()
                                               for glob in globs)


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


def plan(rows, claims, completed, root, enabled):
    tasks = [parse_task(row, claims) for row in rows]
    ids = [task["id"] for task in tasks]
    if len(set(ids)) != len(ids):
        raise PlanError("duplicate task IDs: " + ", ".join(sorted({i for i in ids if ids.count(i) > 1})))
    by_id = {task["id"]: task for task in tasks}
    unknown = sorted({f"{t['id']} -> {d}" for t in tasks for d in t["depends"]
                      if d not in by_id and d not in completed})
    if unknown:
        raise PlanError("unknown dependency: " + ", ".join(unknown))

    # edges[a] holds tasks that must wait for a. Stated dependencies first.
    edges = {task_id: set() for task_id in ids}
    for task in tasks:
        for dep in task["depends"]:
            if dep in by_id:
                edges[dep].add(task["id"])
    shared = {task_id: set() for task_id in ids}
    for i, a in enumerate(tasks):
        for b in tasks[i + 1:]:
            if overlap(a["globs"], b["globs"]):
                # Respect earlier overlap edges as well as stated dependencies.
                first, second = (b, a) if reaches(edges, b["id"], a["id"]) else (a, b)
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

    probes = {row["id"] for row in rows if is_probe(row)}
    code = {task["id"] for task in tasks if enabled and task["id"] not in probes
            and (task["critical"] or mode_code(task["globs"], root))}
    reasons = {task["id"]: not_direct_reason(task) for task in tasks}
    ordinary_delegated = sum(reason is not None for reason in reasons.values())
    for task_id in code:
        reasons[task_id] = reasons[task_id] or "Full Self-Coding delegates code"
    delegated = sum(reason is not None for reason in reasons.values())
    linked = {a for a, after in edges.items() if after} | {b for after in edges.values() for b in after}
    results = []
    for task in tasks:
        task_id = task["id"]
        why_not = reasons[task_id]
        if why_not is None:
            path = "direct"
            reason = (f"not critical, tier {task['tier']}, {len(task['globs'])} named file(s): "
                      "the lead does it in its own session")
        elif task_id in linked:
            path = "dependency"
            after = [f"after {d}" for d in task["depends"]]
            after += [f"shares files with {s}" for s in sorted(shared[task_id], key=ids.index)]
            reason = f"{why_not}; wave {wave_of[task_id]}" + (f" ({', '.join(after)})" if after else "")
        elif (ordinary_delegated if task_id in probes else delegated) > 1:
            path = "parallel"
            reason = f"{why_not}; no dependencies or shared files: own worktree, runs with the others"
        else:
            path = "single"
            reason = f"{why_not}; the only delegated task"
        if task_id in code:
            review = "required (the other provider than the builder must review)"
        elif task["critical"]:
            review = "required (critical: Sol high builds, Claude reviews)"
        elif task["tier"] >= 2:
            review = "required (tier 2 or 3)"
        elif path == "direct" and documentation_only(task["globs"]):
            review = "not required (documentation only)"
        elif path == "direct":
            review = "required (the lead's own code)"
            if task["tier"] == 0:
                review += ", unless logged as small: <reason>"
        else:
            review = "as LEAD.md says for tier 0 and 1"
            if not documentation_only(task["globs"]):
                review += "; required if you do it yourself"
        results.append({"id": task_id, "path": path, "label": PATHS[path], "reason": reason,
                        "wave": wave_of[task_id], "depends": task["depends"],
                        "shares_files_with": sorted(shared[task_id], key=ids.index),
                        "tests": "lead runs the full test command", "review": review})
    return {"tasks": results, "waves": waves}


def spec_sections(text):
    sections, name = {}, None
    for line in text.splitlines():
        if line.startswith("## "):
            name = line[3:].strip().lower()
            sections[name] = []
        elif name is not None:
            sections[name].append(line)
    return {key: "\n".join(lines).strip() for key, lines in sections.items()}


CRITERION_ITEM = re.compile(r"^(\d+)\.\s", re.M)
CRITERIA_REF = re.compile(
    r"criteri(?:a|on)\s+(\d+(?:\s*(?:-|to)\s*\d+)?(?:\s*(?:,|and)\s*\d+(?:\s*(?:-|to)\s*\d+)?)*)",
    re.I)
ALL_CRITERIA = re.compile(r"\ball (?:acceptance )?criteria\b", re.I)


def spec_criteria(text):
    """Numbers of the top-level numbered items under Acceptance criteria."""
    return {int(n) for n in CRITERION_ITEM.findall(spec_sections(text).get("acceptance criteria", ""))}


def cited_criteria(done_when):
    """Criterion numbers a Done when cell names: 'criteria 1-5', 'criterion 7', 'criteria 2, 4 and 9'.
    None means all of them."""
    if ALL_CRITERIA.search(done_when):
        return None
    found = set()
    for group in CRITERIA_REF.findall(done_when):
        for part in re.split(r"\s*(?:,|and)\s*", group):
            ends = [int(n) for n in re.split(r"\s*(?:-|to)\s*", part) if n]
            found.update(range(ends[0], ends[-1] + 1))
    return found


def uncovered_criteria(rows, completed_rows, root):
    """{spec path: sorted criterion numbers} for each spec named by an open task, where no open or
    finished task of that spec cites the criterion in its Done when column."""
    by_spec = {}
    for row in list(rows) + list(completed_rows):
        match = SPEC_PATH.search(row.get("what", ""))
        if match:
            by_spec.setdefault(match.group(0), []).append(row.get("done when", ""))
    open_specs = {m.group(0) for m in (SPEC_PATH.search(r.get("what", "")) for r in rows) if m}
    result = {}
    for spec in sorted(open_specs):
        try:
            wanted = spec_criteria((root / spec).read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        covered = set()
        for done_when in by_spec[spec]:
            cited = cited_criteria(done_when)
            if cited is None:
                covered = wanted
                break
            covered |= cited
        if wanted - covered:
            result[spec] = sorted(wanted - covered)
    return result


def coverage_line(spec, numbers):
    listed = ", ".join(str(n) for n in numbers)
    return (f"Criteria coverage: {MISSING}: {spec} criteria {listed} are in no task's Done when "
            "column; add them to a task")


def git_commit(root, branch):
    try:
        return subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "--verify", "-q",
                               f"refs/heads/{branch}"], capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def brief(task_id, rows, claims, result, root, completed, uncovered=None, enabled=False):
    """Return the builder brief and its missing field lines."""
    row = next((r for r in rows if r["id"] == task_id), None)
    if row is None:
        raise PlanError(f"{task_id}: not in TASKS.md")
    task = next(t for t in result["tasks"] if t["id"] == task_id)
    match = SPEC_PATH.search(row.get("what", ""))
    spec_path = match.group(0) if match else None
    spec_value = spec_path
    spec_missing = f"{MISSING} (put the spec path in the What column)"
    sections = {}
    if spec_path:
        try:
            sections = spec_sections((root / spec_path).read_text(encoding="utf-8"))
        except OSError:
            spec_value = None
            spec_missing = f"{spec_path} ({MISSING}: file not found)"
    command_missing = MISSING
    try:
        agents = (root / "AGENTS.md").read_text(encoding="utf-8")
        found = TEST_COMMAND.search(agents)
        test_command = found.group(1) if found else ""
        if test_command.strip() in ("", "<TEST_CMD>"):
            test_command = None
    except OSError:
        test_command = None
        command_missing = f"{MISSING} (no AGENTS.md)"
    deps = []
    for dep in task["depends"]:
        commit = git_commit(root, f"feat/{dep}")
        if dep in completed:
            location = f" on feat/{dep} at {commit}" if commit else f", see {FINISHED_TASKS_FILE}"
            deps.append(f"{dep} (completed{location})")
        else:
            deps.append(f"{dep} (feat/{dep} at {commit})" if commit else f"{dep} (feat/{dep}: branch not found)")

    missing = []

    def field(value, pattern="{}", fallback=MISSING):
        line = pattern.format(value or fallback)
        if not value:
            missing.append(line)
        return line

    lines = [
        f"Task: {task_id} ({task['label']}, wave {task['wave']})",
        field(spec_value, "Spec: {}", spec_missing),
        f"Claimed files: {', '.join(claims[task_id])}",
        f"Always allowed: {', '.join(claims.get('ALWAYS', [])) or 'none'}",
        field(sections.get("relevant files"), "Relevant files (read these first): {}"),
        f"Depends on: {', '.join(deps) or 'none'}",
        "Acceptance criteria:",
        field(sections.get("acceptance criteria")),
        field(test_command, "Tests: run `{}` before you report.", command_missing),
        field(sections.get("tests"), "Spec tests: {}"),
        f"Retries: {RETRY_RULE}",
    ]
    bug = re.sub(r"<!--.*?-->", "", sections.get("bug", ""), flags=re.S).strip()
    if enabled and not is_probe(row):
        lines.append(f"Review: {task['review']}")
    if bug:
        lines.insert(lines.index("Acceptance criteria:"), f"Bug:\n{bug}")
    if uncovered and spec_path in uncovered:
        line = coverage_line(spec_path, uncovered[spec_path])
        lines.append(line)
        missing.append(line)
    return "\n".join(lines), missing


def table_span(lines):
    """(header index, index after the last row) of the first table with an ID column, or None."""
    for start, line in enumerate(lines):
        row = cells(line)
        if row and "id" in [name.lower() for name in row]:
            end = start + 1
            while end < len(lines) and cells(lines[end]) is not None:
                end += 1
            return start, end
    return None


def read_keep_endings(path):
    with open(path, encoding="utf-8", newline="") as stream:
        return stream.read()


def write_atomic(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temp = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
            stream.write(text)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.unlink(temp)
        raise


def id_index(line):
    names = [name.lower() for name in cells(line)]
    return names.index("id")


def row_id(line, column):
    row = cells(line) or []
    return row[column] if column < len(row) else ""


def git_ok(root, *args):
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True).returncode == 0
    except OSError:
        return False


def task_rows(path, task_id):
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return [row for row in csv.DictReader(handle) if row.get("task_id") == task_id]


def verification_skill_claim(globs):
    folders = set()
    for glob in globs:
        parts = glob.split("/")
        if (len(parts) < 3 or parts[0] != "skills" or not re.fullmatch(r"verify-.+", parts[1])
                or WILDCARD.search(parts[1]) or ".." in parts or "\\" in glob):
            return False
        folders.add(parts[1])
    return len(folders) == 1


def refuse_unverified_code(task_id, runs, log, verification_skill):
    def last_run(roles, after=-1):
        return next(((index, runs[index]) for index in range(len(runs) - 1, after, -1)
                     if runs[index].get("role") in roles), (-1, {}))

    if verification_skill:
        # The lead row is recorded after integration, so use its start time.
        _, author = last_run({"lead"})
        _, review = last_run({"reviewer"})
    else:
        index, author = last_run({"builder", "rescuer"})
        if author.get("result") != "done":
            raise PlanError(f"{task_id}: the last builder or rescuer run in {RUNS_FILE} must have "
                            "result 'done'; nothing changed")
        _, review = last_run({"reviewer"}, index)
    earliest_review = parse_time(author.get("started_at" if verification_skill else "ended_at"))
    review_started = parse_time(review.get("started_at"))
    if (review.get("result") != "done"
            or (earliest_review and review_started and review_started < earliest_review)):
        when = "after the lead run starts" if verification_skill else "after the code is ready"
        raise PlanError(f"{task_id}: record a successful reviewer run in {RUNS_FILE} "
                        f"{when}; nothing changed")
    providers = {"claude", "codex"}
    if (author.get("provider") not in providers or review.get("provider") not in providers
            or author["provider"] == review["provider"]):
        raise PlanError(f"{task_id}: the reviewer in {RUNS_FILE} must use the other provider "
                        "than the code author; nothing changed")
    verdict = log.get("verdict") or ""
    if not verdict.startswith("PASS") or re.search(r"\(same provider:", verdict, re.I):
        raise PlanError(f"{task_id}: the last verdict in {LOG_FILE} must start with PASS "
                        "and reflect an other-provider review; nothing changed")


def is_probe(record):
    what = record.get("what", "")
    return bool(re.match(r"Probe\b", what, re.I) and SPEC_PATH.search(what))


def refuse_unlogged(task_id, root, record, claims_path, enabled):
    logs = task_rows(root / LOG_FILE, task_id)
    if not logs:
        raise PlanError(f"{task_id}: no row in {LOG_FILE}; log the task first (procedures/logging.md), "
                        "with unavailable for any figure you cannot read; nothing changed")
    runs = task_rows(root / RUNS_FILE, task_id)
    roles = {row.get("role") for row in runs}
    if "lead" not in roles:
        raise PlanError(f"{task_id}: no lead row in {RUNS_FILE}; record it first with python3 "
                        f"~/Projects/tstack/scripts/telemetry.py record-run --role lead --runs {RUNS_FILE} "
                        f"--task {task_id} ... (procedures/logging.md); nothing changed")
    override = any((row.get("path_reason") or "").startswith("override:") for row in logs)
    # An override after a builder run means the builder failed and the lead finished the task.
    lead_did = override or not roles.intersection({"builder", "rescuer"})
    reason = logs[-1].get("path_reason") or ""
    small = reason.startswith("small:")
    task = None
    if enabled and not is_probe(record):
        task = parse_task(record, read_claims(claims_path))
        code = mode_code(task["globs"], root)
        verification_skill = reason == "override: must run the app"
        if verification_skill and not verification_skill_claim(task["globs"]):
            raise PlanError(f"{task_id}: this override requires all claims in one skills/verify-<app>/ "
                            "folder; nothing changed")
        if code or (task["critical"] and not verification_skill):
            if small:
                raise PlanError(f"{task_id}: 'small: <reason>' is only for text in Full Self-Coding; nothing changed")
            if reason.startswith("override:") and not verification_skill:
                raise PlanError(f"{task_id}: Full Self-Coding requires a builder or rescuer for code; "
                                f"remove the override from {LOG_FILE} and delegate the task; nothing changed")
            refuse_unverified_code(task_id, runs, logs[-1], verification_skill)
            return
        if verification_skill:
            return
    if not lead_did and not small:
        return
    if task is None:
        task = parse_task(record, read_claims(claims_path))
    if small:
        too_big = not_direct_reason(task) or (f"tier {task['tier']}" if task["tier"] else None)
        folder = next((glob for glob in task["globs"] if (root / glob).is_dir()), None)
        if not too_big and not task["globs"]:
            too_big = "claim lists no file"
        elif not too_big and folder:
            too_big = f"claim has a folder ({folder})"
        if too_big:
            raise PlanError(f"{task_id}: 'small: <reason>' is only for a non-critical tier 0 task with one or "
                            f"two named files, not: {too_big}; remove the mark from path_reason in "
                            f"{LOG_FILE} and use the normal path; nothing changed")
    if not lead_did:
        return
    if not_direct_reason(task) and not override:
        raise PlanError(f"{task_id}: delegate the task or log 'override: <reason>' in path_reason "
                        f"in {LOG_FILE}; nothing changed")
    reviewed = (logs[-1].get("verdict") or "").startswith(("PASS", "FAIL"))
    if not (small or reviewed or documentation_only(task["globs"])):
        raise PlanError(f"{task_id}: the lead's own code needs an independent review; get one "
                        f"(procedures/review.md) and put its PASS or FAIL in the verdict column of "
                        f"{LOG_FILE}; nothing changed")


def refuse_uncounted(task_id, root, record, open_rows):
    """A probe waits until every task it covers has a defects_later count."""
    if not is_probe(record):
        return
    spec = SPEC_PATH.search(record["what"])

    def number(other):
        digits = re.search(r"\d+$", other)
        return int(digits.group(0)) if digits else None

    last = number(task_id)
    covered = set()
    for row in open_rows + read_completed_rows(root):
        other = SPEC_PATH.search(row.get("what", ""))
        if (other and other.group(0) == spec.group(0) and not re.match(r"Probe\b", row["what"], re.I)
                and last is not None and number(row["id"]) is not None and number(row["id"]) < last):
            covered.add(row["id"])
    blank = []
    for other in sorted(covered, key=number):
        logs = task_rows(root / LOG_FILE, other)
        if logs and not re.fullmatch(r"\d+", (logs[-1].get("defects_later") or "").strip()):
            blank.append(other)
    if blank:
        raise PlanError(f"{task_id}: set defects_later in {LOG_FILE} to a whole number for {', '.join(blank)} "
                        "(0 if the probe found no defect) before archiving the probe; nothing changed")


def archive(task_id, root, tasks_path, claims_path, no_branch=False, enabled=False):
    """Archive one task. Returns the messages to print. Raises PlanError and changes nothing on refusal.

    Not safe to run twice at the same time on one project; the lead archives one task at a time.
    """
    finished_path = root / FINISHED_TASKS_FILE
    active_text = read_keep_endings(tasks_path)
    active = active_text.splitlines(keepends=True)
    claims_text = read_keep_endings(claims_path)
    claim_lines = claims_text.splitlines(keepends=True)
    finished_text = read_keep_endings(finished_path) if finished_path.exists() else ""
    finished = finished_text.splitlines(keepends=True)

    span = table_span(active)
    if span is None:
        raise PlanError(f"no task table with an ID column in {tasks_path}")
    header = [name.lower() for name in cells(active[span[0]])]
    column = id_index(active[span[0]])
    index = next((i for i in range(span[0] + 1, span[1]) if row_id(active[i], column) == task_id), None)
    done_span = table_span(finished)
    done_ids = set()
    if done_span:
        done_column = id_index(finished[done_span[0]])
        done_ids = {row_id(line, done_column) for line in finished[done_span[0] + 1:done_span[1]]}
    owned = [i for i, line in enumerate(claim_lines)
             if not line.lstrip().startswith("#") and "|" in line and line.split("|", 1)[0].strip() == task_id]

    if index is None and task_id not in done_ids:
        raise PlanError(f"{task_id}: not in {tasks_path.name} or {FINISHED_TASKS_FILE}")
    if index is not None:
        branch = f"refs/heads/feat/{task_id}"
        if not git_ok(root, "rev-parse", "--git-dir"):
            raise PlanError(f"{task_id}: cannot run git in {root}; nothing changed")
        exists = git_ok(root, "rev-parse", "--verify", "--quiet", branch)
        if not exists and not no_branch:
            raise PlanError(f"{task_id}: branch feat/{task_id} not found; pass --no-branch for a lead task without one")
        if exists and not git_ok(root, "merge-base", "--is-ancestor", branch, "HEAD"):
            raise PlanError(f"{task_id}: feat/{task_id} is not merged into the current branch; nothing changed")
        record = dict(zip(header, cells(active[index]) + [""] * len(header)))
        refuse_unlogged(task_id, root, record, claims_path, enabled)
        refuse_uncounted(task_id, root, record, read_task_table(tasks_path)[1])

    messages = []
    if index is not None and task_id not in done_ids:
        if done_span is None:
            names = [name for name in cells(active[span[0]]) if name.lower() not in ("depends", "tier", "critical")]
            if finished and not finished[-1].endswith("\n"):
                finished[-1] += "\n"
            finished += ([] if not finished else ["\n"]) + [
                "| " + " | ".join(names) + " |\n", "|" + "|".join("-" * (len(n) + 2) for n in names) + "|\n"]
            if not finished_text:
                finished.insert(0, "# Finished tasks\n\n")
            done_span = table_span(finished)
        names = cells(finished[done_span[0]])
        row = "| " + " | ".join(record.get(name.lower(), "") for name in names) + " |\n"
        end = done_span[1]
        if end > 0 and not finished[end - 1].endswith("\n"):
            finished[end - 1] += "\n"
        finished.insert(end, row)
        write_atomic(finished_path, "".join(finished))
        messages.append(f"{task_id}: row added to {FINISHED_TASKS_FILE}")
    if index is not None:
        del active[index]
        write_atomic(tasks_path, "".join(active))
        messages.append(f"{task_id}: row removed from {tasks_path.name}")
    if owned:
        for i in reversed(owned):
            del claim_lines[i]
        write_atomic(claims_path, "".join(claim_lines))
        messages.append(f"{task_id}: claim released in {claims_path.name}")
    if not messages:
        messages.append(f"{task_id}: already archived; nothing changed")
    return messages


def refuse_task_branch(root):
    """The hook reads any feat/ branch as a task ID, so planning happens on a feature/<name> branch."""
    try:
        branch = subprocess.run(["git", "-C", str(root), "symbolic-ref", "--quiet", "--short", "HEAD"],
                                capture_output=True, text=True).stdout.strip()
    except OSError:
        return
    if branch.startswith("feat/"):
        raise PlanError(f"branch {branch} is a task branch; plan and brief from a feature/<name> branch")


def print_plan(result):
    for task in result["tasks"]:
        print(f"{task['id']}: {task['label']}. {task['reason']}")
        print(f"  verify: tests: {task['tests']}; review: {task['review']}")
    print("Waves:")
    for number, wave in enumerate(result["waves"], 1):
        print(f"  {number}: {', '.join(wave)}")
    for spec, numbers in result.get("uncovered_criteria", {}).items():
        print(coverage_line(spec, numbers))


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tasks", type=pathlib.Path, help="default: .workflow/TASKS.md of this git project")
    parser.add_argument("--claims", type=pathlib.Path, help="default: .workflow/claims.md of this git project")
    parser.add_argument("--root", type=pathlib.Path, help="project folder for specs, AGENTS.md and branches")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--brief", metavar="TASK_ID", help="print the builder brief for one task")
    parser.add_argument("--check", action="store_true", help="with --brief: print only missing fields")
    parser.add_argument("--archive", metavar="TASK_ID",
                        help="move a task merged into the current branch to project-log/tasks.md and release its claim")
    parser.add_argument("--no-branch", action="store_true",
                        help="with --archive: the task had no feat/<task-id> branch (a lead's own task)")
    args = parser.parse_args()
    if args.check and (not args.brief or args.archive):
        parser.error("--check requires --brief without --archive")
    root = args.root or project_root()
    try:
        enabled = mode_enabled(root)
    except ModeError as error:
        print(f"plan.py: {error}", file=sys.stderr)
        return 2
    tasks_path = args.tasks or root / ".workflow" / "TASKS.md"
    claims_path = args.claims or root / CLAIMS_FILE
    if args.archive:
        try:
            print("\n".join(archive(args.archive, root, tasks_path, claims_path, args.no_branch, enabled)))
        except (OSError, UnicodeDecodeError, csv.Error, PlanError) as error:
            print(f"plan.py: {error}", file=sys.stderr)
            sys.exit(2)
        return
    try:
        refuse_task_branch(root)
        rows, claims = read_tasks(tasks_path), read_claims(claims_path)
        reused = sorted(read_completed_tasks(root) & {row["id"] for row in rows})
        if reused:
            raise PlanError(f"task ID already used in {FINISHED_TASKS_FILE}: {', '.join(reused)}; "
                            "give the task the next free ID")
        completed_rows = read_completed_rows(root)
        completed = {row["id"] for row in completed_rows}
        result = plan(rows, claims, completed, root, enabled)
        result["uncovered_criteria"] = uncovered_criteria(rows, completed_rows, root)
        if args.brief:
            text, missing = brief(args.brief, rows, claims, result, root, completed,
                                  result["uncovered_criteria"], enabled)
            if not args.check:
                print(text)
            elif missing:
                print("\n".join(missing))
                return 1
            return 0
    except (OSError, UnicodeDecodeError, PlanError) as error:
        print(f"plan.py: {error}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(result))
    else:
        print_plan(result)


if __name__ == "__main__":
    sys.exit(main())
