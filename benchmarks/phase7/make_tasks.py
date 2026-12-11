#!/usr/bin/env python3
"""Write tasks/<W>.md (the task section) for every workload, once.

Run with a Python that has pandas: .venv-pro/bin/python make_tasks.py [W ...]
Refuses to overwrite an existing tasks/<W>.md unless --force is given.
"""
import argparse
import hashlib
import json
import pathlib

import pandas as pd

BENCH = pathlib.Path(__file__).resolve().parent
LIBRARY = {"S1": "ansible", "S2": "ansible", "I1": "seaborn", "D2": "sphinx", "R1": "pydantic",
           "I2": "cookiecutter", "D1": "marshmallow", "SM": "deprecated"}
# Smoke workload (not in workloads.json, not part of the experiment).
EXTRA = {"SM": {"id": "SM", "dataset": "wentingzhao/commit0_combined", "instance_id": "commit-0/deprecated"}}
# Phase 3 baseline task text (commit0-marshmallow baseline prompt), library name changed. Its own rules
# and test command are replaced by the Rules section below.
COMMIT0_TEXT = ("You are implementing the Python library {lib} in this folder. Its public functions and "
                "methods are stubbed (bodies replaced with pass). Implement them so the unit tests in tests/ "
                "pass. Read the docstrings, docs/ and the tests.")


def sha(text):
    return hashlib.sha256((text or "").encode()).hexdigest()


def body(w, pro, fb):
    if w["dataset"] == "ScaleAI/SWE-bench_Pro":
        r = pro[pro.instance_id == w["instance_id"]].iloc[0]
        assert sha(r.problem_statement) == w["sha256_problem_statement"]
        assert sha(r.requirements) == w["sha256_requirements"]
        assert sha(r.interface) == w["sha256_interface"]
        return (f"{r.problem_statement.strip()}\n\n## Requirements\n{r.requirements.strip()}\n\n"
                f"## Interface\n{r.interface.strip()}")
    if w["dataset"] == "LiberCoders/FeatureBench":
        r = fb[fb.instance_id == w["instance_id"]].iloc[0]
        assert sha(r.problem_statement) == w["sha256_problem_statement"]
        return r.problem_statement.strip()
    return COMMIT0_TEXT.format(lib=LIBRARY[w["id"]])


def task_text(w, pro, fb):
    lib = LIBRARY[w["id"]]
    command = f"{BENCH}/bin/test-{w['id']}.sh"
    return f"""# Task
{body(w, pro, fb)}

## Rules
- Work only inside this repository (or your assigned worktree). Do not read, list or search any
  other folder on this computer.
- No web access. Do not download packages or source code.
- Do not read another copy of {lib}: not in site-packages, not in other folders, not in git history.
- Do not edit or delete existing test files. You may add new tests.
- Visible test command: `{command}` (run from the repository root). Some tests are hidden; they are
  run after you finish.
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    workloads = {w["id"]: w for w in json.load(open(BENCH / "workloads.json"))}
    workloads.update(EXTRA)
    ids = args.ids or [w for w in workloads if w != "R1"]
    pro = pd.read_parquet(BENCH / "gold/datasets/pro-default.parquet")
    fb = pd.read_parquet(BENCH / "gold/datasets/fb-lite.parquet")
    (BENCH / "tasks").mkdir(exist_ok=True)
    for wid in ids:
        out = BENCH / "tasks" / f"{wid}.md"
        if out.exists() and not args.force:
            print(f"{out.name}: exists, kept")
            continue
        out.write_text(task_text(workloads[wid], pro, fb))
        print(f"{out.name}: written, sha256 {hashlib.sha256(out.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
