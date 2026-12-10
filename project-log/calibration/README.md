# Phase 4 calibration records

Results: [docs/phase4-results.md](../../docs/phase4-results.md). Protocol: [docs/specs/phase4-calibration.md](../../docs/specs/phase4-calibration.md).

## Reproduce the analysis

From a fresh checkout, with Python 3 and no other dependencies:

    python3 project-log/calibration/analyze.py

`--records DIR` points it at another copy of the `project-log/` folder. `scripts/test-calibration.py`
checks the headline figures against the report.

## Inputs (all in this repository)

| File | What it holds |
|---|---|
| `project-log/copilot-calibration.csv` | One estimate row per task: human size, Copilot size, tier, context, likely files, estimator usage |
| `project-log/copilot-calibration-outcomes.csv` | One outcome row per task: elapsed seconds, files touched, likely-files hits, benchmark result, limitations |
| `project-log/calibration/task-logs.csv` | Verbatim copy of each task's row from its bench project's `.workflow/log.csv` (retries, usage deltas). Two columns are added in front: `project` and `source` (the file it came from, relative to the bench folder). No value was changed. |
| `project-log/calibration/*.txt` | Raw Copilot estimator output per task |

The outcome rows' `log_ref` column still names the original bench file. It is provenance only; the
analysis no longer reads it.

## What needs external artifacts

These figures are recorded, not recomputed. Checking them again needs the bench folder
(`~/Projects/phase4-bench` on Tim's Mac, not in git) and the public benchmark images:

- `benchmark_result` (hidden SWE-bench tests, SWT reproduction checks, the voluptuous suite): SWE-bench
  Verified and Lite datasets, the `swebench` 5.0.2 harness, and the x86 Docker images.
- `elapsed_seconds` and the usage readings: the bench `estimates/*.start`, `*.end`, and `*-usage.json`
  files.
- Copilot estimator model and credits: the Copilot session logs on the Mac.

Every statistic in the report's tables is computed from the in-repo files above, so it is reproducible
from a fresh checkout. Whether the recorded outcomes are themselves correct cannot be checked without
the artifacts listed here.
