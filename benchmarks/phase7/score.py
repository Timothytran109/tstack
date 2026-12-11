#!/usr/bin/env python3
"""Score one run: score.py <run-id>. Writes runs/<run-id>/score.json.

Applies final.diff to a fresh clone of the start state (a diff that does not apply scores 0 with the
reason recorded), then scores with the official harness:
- Commit0 (I2, D1, SM): `commit0 evaluate --backend local --branch <b>` in scoring/<run-id>/, on a
  fresh local clone of the Commit0 repo with the diff committed on top of the stub commit.
- SWE-bench Pro V2 (S1, S2): Harbor, a copy of the task with solution/gold_patch.diff = final.diff,
  `-a oracle` (`-a nop` for an empty diff).
- FeatureBench (I1, D2): `fb eval` through evals/fb/fb_eval_nogpu.py, pinned --data-version.
The scoring workspace lives in scoring/<run-id>/ (outside every run folder); Commit0 repo clones
are deleted after scoring because they hold the reference history.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

BENCH = pathlib.Path.home() / "Projects" / "phase7-bench"  # logical path (symlink since 2026-12-10 19:42Z); never resolve
HOME = pathlib.Path.home()
COMMIT0 = HOME / "Projects" / "commit0-tinydb" / ".venv" / "bin" / "commit0"
COMMIT0_REPOS = {
    "I2": ("cookiecutter", BENCH / "commit0-cookiecutter" / "repos" / "cookiecutter"),
    "D1": ("marshmallow", HOME / "Projects" / "commit0-marshmallow" / "repos" / "marshmallow"),
    "SM": ("deprecated", BENCH / "commit0-deprecated" / "repos" / "deprecated"),
}
SM_BASE = "b7e2114c046abb489e4e23ab9f829778b076650d"
FB_REV = "76b4a4566e04f4bcc13c35125d4f301791efa736"


def sh(cmd, cwd=None, check=False):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise RuntimeError(f"{' '.join(map(str, cmd))} failed: {r.stderr.strip()}")
    return r


def workload_info(w):
    if w == "SM":
        return {"id": "SM", "dataset": "wentingzhao/commit0_combined", "base_commit": SM_BASE}
    return {x["id"]: x for x in json.load(open(BENCH / "workloads.json"))}[w]


def check_applies(diff, w, tree, work):
    """Apply the diff to a fresh clone of the start state; return (ok, reason)."""
    clone = work / "start-check"
    shutil.rmtree(clone, ignore_errors=True)
    sh(["git", "clone", "-q", str(BENCH / "starts" / w), str(clone)], check=True)
    got = sh(["git", "-C", str(clone), "rev-parse", "HEAD^{tree}"]).stdout.strip()
    if got != tree:
        return False, f"start clone tree {got} != {tree}"
    if not diff.read_text().strip():
        shutil.rmtree(clone)
        return True, "empty diff"
    r = sh(["git", "-C", str(clone), "apply", "--binary", str(diff)])
    shutil.rmtree(clone)
    return (r.returncode == 0), (r.stderr.strip() or "applies")


def score_commit0(w, run_id, diff, work):
    name, src = COMMIT0_REPOS[w]
    base = workload_info(w)["base_commit"]
    repos = work / "repos"
    shutil.rmtree(repos, ignore_errors=True)
    repos.mkdir(parents=True)
    repo = repos / name
    sh(["git", "clone", "-q", "--no-hardlinks", str(src), str(repo)], check=True)
    branch = "score-" + re.sub(r"[^A-Za-z0-9_-]", "-", run_id)
    sh(["git", "-C", str(repo), "switch", "-q", "-c", branch, base], check=True)
    if diff.read_text().strip():
        sh(["git", "-C", str(repo), "apply", "--binary", str(diff)], check=True)
    sh(["git", "-C", str(repo), "add", "-A"], check=True)
    sh(["git", "-C", str(repo), "-c", "user.name=bench", "-c", "user.email=bench@local", "-c",
        "core.hooksPath=/dev/null", "commit", "-q", "--allow-empty", "--no-gpg-sign", "-m", f"run {run_id}"],
       check=True)
    (work / ".commit0.yaml").write_text(
        f"base_dir: {repos}\ndataset_name: wentingzhao/commit0_combined\ndataset_split: test\nrepo_split: {name}\n")
    r = sh([str(COMMIT0), "evaluate", "--branch", branch, "--backend", "local"], cwd=work)
    (work / "evaluate.log").write_text(r.stdout + r.stderr)
    m = re.search(rf"^{re.escape(name)},[0-9.]+,(\d+)/(\d+)$", r.stdout, re.M)
    shutil.rmtree(repos)  # holds the reference history
    if not m:
        return {"error": "could not parse commit0 evaluate output", "returncode": r.returncode}
    passed, total = int(m.group(1)), int(m.group(2))
    return {"passed": passed, "total": total, "resolved": passed == total, "harness": "commit0 evaluate --backend local"}


def score_pro(w, diff, work):
    info = workload_info(w)
    src = BENCH / "SWE-bench_Pro-os" / "v2" / "tasks" / info["instance_id"]
    task = work / "task" / info["instance_id"]
    shutil.rmtree(work / "task", ignore_errors=True)
    shutil.copytree(src, task)
    empty = not diff.read_text().strip()
    agent = "nop" if empty else "oracle"
    if not empty:
        shutil.copy(diff, task / "solution" / "gold_patch.diff")
    job = f"score-{w}"
    r = sh([str(BENCH / ".venv-pro" / "bin" / "harbor"), "run", "-p", str(task), "-e", "docker", "-a", agent,
            "-n", "1", "-o", str(work / "jobs"), "--job-name", job], cwd=work)
    (work / "harbor.log").write_text(r.stdout + r.stderr)
    trials = [p for p in (work / "jobs" / job).glob("*/result.json")]
    if not trials:
        return {"error": "no Harbor trial result", "returncode": r.returncode}
    res = json.loads(trials[0].read_text())
    reward = ((res.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    out = trials[0].parent / "verifier" / "output.json"
    status = {}
    if out.exists():
        status = {t["name"]: t["status"] for t in json.loads(out.read_text()).get("tests", [])}
    f2p, p2p = info["FAIL_TO_PASS"], info["PASS_TO_PASS"]
    ok = lambda names: sum(status.get(n) == "PASSED" for n in names)
    return {"resolved": reward == 1.0, "reward": reward, "f2p_passed": ok(f2p), "f2p_total": len(f2p),
            "p2p_passed": ok(p2p), "p2p_total": len(p2p), "harness": f"harbor -a {agent}",
            "exception": res.get("exception_info")}


def score_fb(w, diff, work):
    info = workload_info(w)
    iid = info["instance_id"]
    shutil.rmtree(work / "fb", ignore_errors=True)
    (work / "fb").mkdir(parents=True)
    pred = {"instance_id": iid, "model_name_or_path": work.name, "model_patch": diff.read_text()}
    (work / "fb" / "output.jsonl").write_text(json.dumps(pred) + "\n")
    r = sh([str(BENCH / ".venv-fb" / "bin" / "python"), str(BENCH / "evals" / "fb" / "fb_eval_nogpu.py"),
            "-p", "fb/output.jsonl", "--task-id", iid, "--split", "lite", "--data-version", FB_REV], cwd=work)
    (work / "fb-eval.log").write_text(r.stdout + r.stderr)
    reports = list((work / "fb" / "eval_outputs").glob(f"{iid}/attempt-*/report.json"))
    if not reports:
        top = work / "fb" / "report.json"
        return {"resolved": False, "error": "no instance report (empty or not applied patch?)",
                "top_report": json.loads(top.read_text()) if top.exists() else None}
    rep = json.loads(reports[0].read_text())[iid]
    st = rep.get("tests_status", {})
    n = lambda k, s: len(st.get(k, {}).get(s, []))
    return {"resolved": rep.get("resolved"), "applied": rep.get("patch_successfully_applied"),
            "f2p_passed": n("FAIL_TO_PASS", "success"),
            "f2p_total": n("FAIL_TO_PASS", "success") + n("FAIL_TO_PASS", "failure"),
            "p2p_passed": n("PASS_TO_PASS", "success"),
            "p2p_total": n("PASS_TO_PASS", "success") + n("PASS_TO_PASS", "failure"),
            "harness": "fb eval (no-GPU wrapper)"}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    run_id = sys.argv[1]
    run = BENCH / "runs" / run_id
    meta = json.loads((run / "meta.json").read_text())
    w, diff = meta["workload"], run / "final.diff"
    work = BENCH / "scoring" / run_id
    work.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    ok, reason = check_applies(diff, w, meta["start_tree"], work)
    score = {"run_id": run_id, "workload": w, "diff_bytes": diff.stat().st_size, "applies": ok,
             "apply_note": reason}
    if not ok:
        score.update(resolved=False, passed=0, note="diff does not apply; scored 0")
    elif w in COMMIT0_REPOS:
        score.update(score_commit0(w, run_id, diff, work))
    elif w in ("S1", "S2"):
        score.update(score_pro(w, diff, work))
    else:
        score.update(score_fb(w, diff, work))
    score["scoring_wall_seconds"] = round(time.monotonic() - t0, 1)
    (run / "score.json").write_text(json.dumps(score, indent=1) + "\n")
    print(json.dumps(score))


if __name__ == "__main__":
    main()
