# Phase 4 analysis: joins estimates, outcomes, and the archived task-log rows; prints descriptive stats
# and Spearman rank correlations (average ranks for ties). Stdlib only.
# Inputs (see README.md here): <records>/copilot-calibration.csv, <records>/copilot-calibration-outcomes.csv,
# and <records>/calibration/task-logs.csv (verbatim snapshot of the bench log.csv rows).
import argparse, csv, pathlib, statistics as st, sys
ap = argparse.ArgumentParser(description="Phase 4 calibration analysis")
ap.add_argument("--records", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[1],
                help="folder with the calibration CSVs (default: the project-log folder of this checkout)")
wf = ap.parse_args().records
def table(path):
    with open(path, newline="", encoding="utf-8") as f: return list(csv.DictReader(f))
est = {(r["project"], r["task_id"]): r for r in table(wf / "copilot-calibration.csv")}
out = {(r["project"], r["task_id"]): r for r in table(wf / "copilot-calibration-outcomes.csv")}
logs = {}
for r in table(wf / "calibration" / "task-logs.csv"): logs.setdefault((r["project"], r["task_id"]), r)
O = {"S": 1, "M": 2, "L": 3, "small": 1, "medium": 2, "large": 3}
def ranks(v):
    s = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and v[s[j + 1]] == v[s[i]]: j += 1
        for k in range(i, j + 1): r[s[k]] = (i + j) / 2 + 1
        i = j + 1
    return r
def spearman(x, y):
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if len(pairs) < 3: return None, len(pairs)
    rx, ry = ranks([p[0] for p in pairs]), ranks([p[1] for p in pairs])
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry)); den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return (round(num / den, 2) if den else None), len(pairs)
rows = []
for k, e in est.items():
    o = out.get(k)
    if not o: continue
    lr = logs.get(k, {})
    num = lambda v: float(v) if v not in ("", "unavailable", None) else None
    rows.append(dict(key=f"{k[0]} {k[1]}", cat=e["category"], human=O[e["human_size"]], hbasis="lead" if e["human_basis"].startswith("lead") else "annotator",
        size=O[e["est_size"]], tier=int(e["est_tier"]), ctx=O.get(e["est_context"]), secs=num(o["elapsed_seconds"]),
        retries=num(lr.get("retries")), codex5=num(lr.get("codex_5h_pct")), claude5=num(lr.get("claude_5h_pct")),
        resolved=None if o["benchmark_result"].startswith(("deferred", "intermediate")) else (0 if o["benchmark_result"].startswith("unresolved") else 1),
        files=num(o["files_touched"]), hit=num(o["likely_files_hit"]), nlikely=len([p for p in e["est_likely_files"].split(";") if p]),
        credits=float(e["est_copilot_usage"].split()[0]) if e["est_copilot_usage"] != "unavailable" else None, esecs=num(e["est_seconds"]),
        status=o["status"], influenced=e["influenced"]))
print("task | cat | human | est size | est tier | ctx | seconds | retries | codex 5h | resolved")
for r in rows: print(r["key"], r["cat"], r["human"], r["size"], r["tier"], r["ctx"], r["secs"], r["retries"], r["codex5"], r["resolved"], sep=" | ")
g = lambda f: [r[f] for r in rows]
print("n =", len(rows), "| influenced != no:", sum(r["influenced"] != "no" for r in rows))
for a, b in [("size", "secs"), ("human", "secs"), ("tier", "secs"), ("human", "size"), ("tier", "retries"), ("tier", "codex5"), ("size", "codex5"), ("ctx", "codex5"), ("tier", "resolved")]:
    print(f"spearman {a} vs {b}:", spearman(g(a), g(b)))
for label, subset in (("pytest tasks", [r for r in rows if r["cat"] in ("bugfix", "test")]),
                      ("voluptuous", [r for r in rows if r["cat"] == "implementation"])):
    print(f"spearman size vs secs, {label} only:", spearman([r["size"] for r in subset], [r["secs"] for r in subset]))
anno = [r for r in rows if r["hbasis"] == "annotator"]
print("annotator subset n =", len(anno), "human vs secs", spearman([r["human"] for r in anno], [r["secs"] for r in anno]), "est size vs secs", spearman([r["size"] for r in anno], [r["secs"] for r in anno]))
secs = [r["secs"] for r in rows if r["secs"] is not None]
print("elapsed seconds: median", st.median(secs), "min", min(secs), "max", max(secs))
print("estimator seconds median", st.median([r["esecs"] for r in rows]), "credits total", round(sum(r["credits"] for r in rows if r["credits"]), 2), "median", st.median([r["credits"] for r in rows if r["credits"]]))
print("likely files precision", round(sum(r["hit"] for r in rows) / sum(r["nlikely"] for r in rows), 2), "recall", round(sum(r["hit"] for r in rows) / sum(r["files"] for r in rows), 2))
print("usable codex 5h deltas:", sum(r["codex5"] is not None for r in rows), "of", len(rows))
print("size agreement est vs human:", sum(r["size"] == r["human"] for r in rows), "of", len(rows), "| est smaller:", sum(r["size"] < r["human"] for r in rows), "| est larger:", sum(r["size"] > r["human"] for r in rows))
