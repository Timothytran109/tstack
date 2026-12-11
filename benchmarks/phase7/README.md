# Phase 7 benchmark harness and records

Controlled comparison of standalone Sonnet (A), a single Codex builder under an Opus lead (B) and parallel
builders (C). Protocol: [docs/specs/phase7-benchmark.md](../../docs/specs/phase7-benchmark.md). Results:
[docs/phase7-results.md](../../docs/phase7-results.md).

This folder is a copy of the experiment folder from Tim's Mac (`~/Projects/agent tests/phase7-bench/`),
without the run folders (transcripts, worktrees; 760 MB), start states, venvs, gold patches and Docker images.
The scripts use absolute paths on that machine; they are kept as a record and a starting point, not as a
ready-to-run tool.

| Path | What |
|---|---|
| `HARNESS.md` | harness specification as written before the runs |
| `HARNESS-CHANGES.md` | every change made during execution, with time and reason |
| `prompts/` | frozen prompts (`SHA256SUMS` recorded before the first counted run) |
| `make_workloads.py`, `make_tasks.py` | pin dataset rows; build each workload's task text |
| `fb_start_in_container.sh`, `mkstart_from_*.sh` | build reproducible start states |
| `run.py` | one run: fresh start copy, overlay for B and C, agent launch, readings, final diff |
| `score.py`, `run_pro_checks.sh`, `evals/fb/` | official scoring (Harbor, `fb eval`, `commit0 evaluate`) |
| `scan.py` | leakage scan of transcripts and Codex logs |
| `analyze.py` | builds `data/results.csv` and `reports/results-by-workload.md` |
| `bin/test-*.sh` | visible-test wrappers per workload |
| `data/` | `workloads.json` (pinned ids, revisions, hashes), `start-trees.json`, `readings.csv`, `results.csv`, `builders.csv`, `adjustments.json` |
| `reports/` | S0 setup, smoke test, per-workload and all-runs reports |

Never write `0` for a missing figure; `unavailable` means it was not measured.
