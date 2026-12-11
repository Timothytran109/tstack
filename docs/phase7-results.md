# Phase 7 results: standalone Sonnet vs single builder vs multiple builders

Dates: 2026-12-10 to 2026-12-11. 16 counted runs (6 workloads; C not applicable to S1, S2).
Harness, run records and per-workload reports: [benchmarks/phase7/](../benchmarks/phase7/README.md)
(`data/results.csv`, `reports/`, `HARNESS-CHANGES.md`). Full transcripts and run folders (760 MB) stay on
Tim's Mac in `~/Projects/agent tests/phase7-bench/runs/`. Protocol: [specs/phase7-benchmark.md](specs/phase7-benchmark.md). This is exploratory evidence: one run per configuration.

Configurations: **A** Sonnet medium alone. **B** Opus medium lead, one Codex `gpt-6.2-sol` medium
builder, Sonnet high reviewer. **C** same, with 2 to 3 builders in parallel waves.
Models and efforts were verified per invocation (Claude `modelUsage` and `perTurnEffort`, Codex `turn_context`).

## Results

| Workload | Score A | Score B | Score C | Time A | Time B | Time C | Speedup vs A (B, C) |
|---|---|---|---|---|---|---|---|
| S1 Pro V2 ansible password | resolved | resolved | n/a | 0.3 min | 3.9 min | n/a | 0.09, n/a |
| S2 Pro V2 ansible callback | resolved | resolved | n/a | 0.4 min | 2.5 min | n/a | 0.15, n/a |
| D1 Commit0 marshmallow | 1227/1229 (max) | 1227/1229 | 1227/1229 | 5.4 min | 11.6 min | 14.6 min | 0.47, 0.37 |
| I2 Commit0 cookiecutter | 367/367 | 367/367 | 367/367 | 5.2 min | 13.2 min* | 13.1 min | 0.39, 0.40 |
| I1 FeatureBench seaborn | **41/52** | 52/52 | 52/52 | 4.7 min | 31.4 min | 19.6 min | 0.15, 0.24 |
| D2 FeatureBench sphinx | **28/35** | 35/35 | 35/35 | 3.1 min | 33.7 min | 41.8 min | 0.09, 0.07 |

\* I2-B: 30.9 min to process exit; 18 min of that was an idle scheduled wake-up, so the time to the last
action is used. Regression (pass-to-pass) tests passed in every run.

| Workload | Claude tokens A / B / C | Codex tokens B / C | Claude 5-hour points A / B / C | Codex 5-hour points B / C |
|---|---|---|---|---|
| S1 | 0.22M / 1.06M / n/a | 0.67M / n/a | +1 / +4 | unavailable |
| S2 | 0.23M / 0.82M / n/a | 0.27M / n/a | +4 (read 7 min late) / +3 | unavailable |
| D1 | 2.83M / 2.61M / 2.96M | 2.58M / 7.03M | unavailable / +10 / +10 | about 10 / 28 |
| I2 | 3.06M / 2.84M / 3.24M | 2.52M / 4.66M | +5 / +8 / +10 | 10 / 23 |
| I1 | 0.76M / 2.93M / 4.90M | 5.09M / 5.31M | +2 / +9 / +10 | see I1 report |
| D2 | 1.40M / 5.17M / 6.82M | 5.07M / 10.15M | +3 / +9 / +13 | 16 / 27 |

Tokens include cache reads and writes; Claude and Codex tokens are not added together. Claude points are
whole-account percentages and include the driver session's overhead.

## Answers to the four questions

**1. Does B justify delegation and independent review?** Partly, and not for the reason the design assumes.
B solved both FeatureBench tasks that A failed. In both, the task needed code that was removed but not listed
in the interface. A stopped at the interface; every Opus lead widened the scope. No review fix changed any
score (reviews found issues that the lead confirmed and fixed in 8 of the 10 B and C runs; none in S1-B and S2-B). So the gain came from the lead's
planning, and the lead is a different model (Opus) from A (Sonnet). The experiment cannot separate "Opus
plans better" from "delegation helps". Cost: B took 2 to 12 times as long as A, used 0.9 to 4.9 times A's
Claude tokens, plus Codex. On the 4 saturated workloads, B bought nothing.

**2. Does C improve on B when work can be divided?** Not reliably. C was 1.6 times faster than B on seaborn,
equal on cookiecutter, and slower on marshmallow and sphinx. It used 1.0 to 2.7 times B's Codex tokens and
1 to 4 more Claude 5-hour points. Every C lead started with a base task that could not be split, and parallel
work only followed it. On sphinx that base task took 3 attempts in a row. C's lead on sphinx also skipped one
review and left a known defect.

**3. Which workloads favor which configuration?**
- Small, well-specified changes (S1, S2) and familiar libraries (D1, I2): A. Same result, 2 to 12 times faster, far cheaper.
- Underspecified tasks where hidden dependencies must be found and restored (I1, D2): a lead that plans (B or C).
- Parallel builders help only when the work after the base task is large and splits into similar-sized parts (I1).

**4. Do the adaptive rules match?** Mostly. LEAD.md already sends tier 0 to 1 tasks of one or two files down the
direct path; the experiment forced delegation and confirms that rule (S1, S2). The parallel path rule
(no dependencies, no shared files) is correct but not sufficient: in practice a base wave always came first,
so parallel builders paid off once in four tries. The data do not support skipping or adding reviews: no
review changed a score, but reviews did find real defects that the hidden tests may not cover.

## Recommended next steps (targeted, before any policy change)
1. Separate the model from the architecture: run A with Opus medium on I1 and D2, and A with Sonnet plus one
   prompt line asking it to restore missing dependencies. If those solve I1 and D2, the B gain is the lead model
   or the instruction, not delegation.
2. Repeat B and C on I1 and D2 (2 more runs each) to get a spread before any routing rule changes.
3. Find unsaturated workloads: the Pro V2 public split and two Commit0 libraries hit the ceiling.

## Limitations
- One run per configuration; public benchmarks (contamination likely on Pro V2 and Commit0).
- Model confound: the B and C leads are Opus, A is Sonnet.
- Claude allowance: whole percents, account-wide, include the session that drove the runs. D1-A's figure is
  lost (window reset overnight). Readings became automatic (`claude-usage`) from S2-B on.
- Codex 5-hour readings can be stale; some are unavailable.
- Two invalid seaborn runs (C-1 interrupted by sleep and a session exit; B-1 stopped at Tim's pause), rerun as
  C-2 and B-2 with Tim's approval; the invalid runs are scored for information only (49/52 and 52/52).
- Mid-experiment harness changes, all logged: advisor stays listed (server-side, never called); scheduling
  tools disallowed from I2-A; benchmark folders moved into a path with a space (symlinks; Codex worktrees saw the
  space from S2-B on; 2 cookiecutter visible tests fail on the path, scorer unaffected); caffeinate and detached
  runs from I1-A.
- Isolation notes: two leads listed sibling folder names once; nothing was read. Leakage scans were otherwise clean.
- Codex memories are still off on the Mac. Restore with
  `cp -p ~/Projects/phase7-bench/codex-config.backup.toml ~/.codex/config.toml` if `config.toml` has not changed since.
