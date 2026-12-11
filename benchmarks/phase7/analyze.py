#!/usr/bin/env python3
"""analyze.py: one row per run in results.csv, plus results-by-workload.md.

Reads runs/*/meta.json, runs-top.csv (model only), agent.json modelUsage (A/lead tokens), repo/.workflow/runs.csv, repo/.workflow/log.csv, score.json,
readings.csv (typed by Tim), usage-*.json (Codex figures only) and each Codex session log's turn_context
(applied model and effort per builder run). Missing values stay "unavailable", never 0.
"""
import csv
import json
import pathlib

BENCH = pathlib.Path.home() / "Projects" / "phase7-bench"  # logical path (symlink since 2026-12-10 19:42Z); never resolve
U = "unavailable"


def read_csv(path):
    try:
        with open(path, newline="") as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def read_json(path):
    try:
        return json.loads(pathlib.Path(path).read_text())
    except (OSError, ValueError):
        return None


def num(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None


def total(rows, col):
    """Sum a column; unavailable if no rows or any row lacks the value."""
    vals = [num(r.get(col)) for r in rows]
    if not vals or any(v is None for v in vals):
        return U
    return sum(vals)


def codex_left(usage, window):
    for x in usage or []:
        if isinstance(x, dict) and x.get("tool") == "codex" and x.get("window") == window:
            return x.get("left_percent") if x.get("left_percent") is not None else U
    return U


def codex_turn_context(run, session_id):
    """Applied model, effort and cwd from the first turn_context of the copied Codex log."""
    for p in (run / "logs" / "codex").glob(f"*{session_id}*.jsonl"):
        for line in p.open(errors="replace"):
            if '"turn_context"' not in line:
                continue
            try:
                pl = json.loads(line).get("payload", {})
            except ValueError:
                continue
            return pl.get("model", U), pl.get("effort", U), pl.get("cwd", U)
    return U, U, U


MU_FIELDS = (("input_tokens", "inputTokens"), ("cached_input_tokens", "cacheReadInputTokens"),
             ("cache_write_tokens", "cacheCreationInputTokens"), ("output_tokens", "outputTokens"),
             ("reasoning_tokens", "thinkingTokens"))


def top_usage(run):
    """A or lead token totals from agent.json modelUsage, summed over models.

    The top-level `usage` in agent.json can cover only part of the session (D1-B-1: 594,126 of
    2,012,792 tokens), so it is not used. tokens = input + cache read + cache write + output
    (reasoning is part of output). Per-model detail goes to top_model_usage.
    """
    mu = (read_json(run / "agent.json") or {}).get("modelUsage")
    out = {f"top_{k}": U for k in ("tokens",) + tuple(f for f, _ in MU_FIELDS)}
    out["top_model_usage"] = U
    out["top_token_source"] = U
    if not isinstance(mu, dict) or not mu:
        return out
    sums = {f: 0 for f, _ in MU_FIELDS}
    detail = []
    for model, m in sorted(mu.items()):
        vals = {f: num(m.get(k)) for f, k in MU_FIELDS}
        if any(v is None for v in vals.values()):
            return out
        for f, v in vals.items():
            sums[f] += v
        detail.append(f"{model}:in={vals['input_tokens']}/out={vals['output_tokens']}"
                      f"/cr={vals['cached_input_tokens']}/cw={vals['cache_write_tokens']}")
    out.update({f"top_{f}": v for f, v in sums.items()})
    out["top_tokens"] = sum(sums[f] for f in ("input_tokens", "cached_input_tokens",
                                              "cache_write_tokens", "output_tokens"))
    out["top_model_usage"] = "; ".join(detail)
    out["top_token_source"] = "agent.json modelUsage"
    return out


def readings(run_id):
    rows = {r.get("when"): r for r in read_csv(BENCH / "readings.csv") if r.get("run_id") == run_id}
    out = {}
    for when in ("start", "end"):
        r = rows.get(when, {})
        out[f"claude_5h_{when}"] = r.get("claude_5h_used_pct") or U
        out[f"claude_weekly_{when}"] = r.get("claude_weekly_used_pct") or U
    for k in ("5h", "weekly"):
        s, e = num(out[f"claude_{k}_start"]), num(out[f"claude_{k}_end"])
        same_window = rows.get("start", {}).get(f"claude_{k}_resets") == rows.get("end", {}).get(f"claude_{k}_resets")
        out[f"claude_{k}_delta"] = (e - s) if (s is not None and e is not None and same_window) else U
    return out


def e2e(meta, adj):
    """Primary end-to-end seconds: process wall time, or start -> last agent action where adjustments.json
    records an idle tail (I2-B-1, ScheduleWakeup; see HARNESS-CHANGES.md 2026-12-10 20:48 UTC)."""
    a = adj.get(meta.get("run_id"))
    if not a:
        return meta.get("wall_seconds", U), "process wall"
    import datetime
    t = datetime.datetime.fromisoformat(a["last_action_utc"].replace("Z", "+00:00"))
    return round(t.timestamp() - meta["start_epoch"], 1), "adjusted: start to last agent action"


def main():
    adj = read_json(BENCH / "adjustments.json") or {}
    results, builders = [], []
    for meta_path in sorted(BENCH.glob("runs/*/meta.json")):
        run = meta_path.parent
        meta = read_json(meta_path) or {}
        top = (read_csv(run / "runs-top.csv") or [{}])[0]
        wf_path = run / "repo" / ".workflow" / "runs.csv"
        wf = read_csv(wf_path)
        log = read_csv(run / "repo" / ".workflow" / "log.csv")
        score = read_json(run / "score.json") or {}
        us, ue = read_json(run / "usage-start.json"), read_json(run / "usage-end.json")
        b = [r for r in wf if r.get("role") == "builder"]
        rv = [r for r in wf if r.get("role") == "reviewer"]
        row = {
            "run_id": meta.get("run_id", run.name), "workload": meta.get("workload", U),
            "config": meta.get("config", U), "dry": meta.get("dry", U), "result": meta.get("result", U),
            "killed": meta.get("killed", U), "wall_seconds": meta.get("wall_seconds", U),
            "e2e_seconds": e2e(meta, adj)[0], "e2e_note": e2e(meta, adj)[1],
            "start_utc": meta.get("start_utc", U),
            "valid": not ((run / "STOPPED.md").exists() or (run / "INTERRUPTED.md").exists()),
            "counted": score.get("counted", True) and not ((run / "STOPPED.md").exists() or (run / "INTERRUPTED.md").exists()),
            "resolved": score.get("resolved", U),
            "passed": score.get("passed", score.get("f2p_passed", U)),
            "total": score.get("total", score.get("f2p_total", U)),
            "p2p_passed": score.get("p2p_passed", U), "p2p_total": score.get("p2p_total", U),
            "top_model": top.get("model", U),
            **top_usage(run),
            "builder_runs": len(b) if wf_path.exists() else U, "reviewer_runs": len(rv) if wf_path.exists() else U,
            "builder_seconds": total(b, "seconds"), "builder_tokens": total(b, "tokens"),
            "reviewer_seconds": total(rv, "seconds"), "reviewer_tokens": total(rv, "tokens"),
            "log_rows": len(log) if (run / "repo" / ".workflow" / "log.csv").exists() else U,
            **readings(run.name),
            "codex_5h_left_start": codex_left(us, "5h"), "codex_5h_left_end": codex_left(ue, "5h"),
            "codex_weekly_left_start": codex_left(us, "weekly"), "codex_weekly_left_end": codex_left(ue, "weekly"),
        }
        results.append(row)
        for r in b:
            model, effort, cwd = codex_turn_context(run, r.get("session_id", ""))
            builders.append({"run_id": row["run_id"], "task_id": r.get("task_id"), "attempt": r.get("attempt"),
                             "requested_model": r.get("model"), "applied_model": model,
                             "requested_effort": r.get("effort"), "applied_effort": effort, "cwd": cwd,
                             "seconds": r.get("seconds"), "tokens": r.get("tokens")})
    for name, rows in (("results.csv", results), ("builders.csv", builders)):
        if rows:
            with open(BENCH / name, "w", newline="") as f:
                wr = csv.DictWriter(f, fieldnames=list(rows[0]))
                wr.writeheader()
                wr.writerows(rows)
    cols = ["run_id", "config", "dry", "valid", "result", "wall_seconds", "e2e_seconds", "resolved", "passed", "total",
            "top_tokens", "builder_runs", "builder_tokens", "reviewer_tokens", "claude_5h_delta", "claude_weekly_delta"]
    md = ["# Results by workload", ""]
    for w in sorted({r["workload"] for r in results}):
        md += [f"## {w}", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        md += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in results if r["workload"] == w]
        md.append("")
    (BENCH / "results-by-workload.md").write_text("\n".join(md))
    print(f"{len(results)} runs, {len(builders)} builder rows")


if __name__ == "__main__":
    main()
