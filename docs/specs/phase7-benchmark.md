# Phase 7 protocol: controlled efficiency benchmark

Date: 2026-12-10. Status: approved by Tim and executed 2026-12-10 to 2026-12-11. This is the plan as approved;
changes made during execution are listed in [benchmarks/phase7/HARNESS-CHANGES.md](../../benchmarks/phase7/HARNESS-CHANGES.md)
and summarized in "Deviations" at the end. Results: [docs/phase7-results.md](../phase7-results.md).
Labels used below: **Verified** (I checked it), **Source** (from a cited page), **Inference** (my
reasoning, not checked), **To verify** (a smoke-test check).

## 1. Verified repository and model configuration

| Item | Finding | Basis |
|---|---|---|
| Mac checkout | `/Users/timothytran/Projects/Multiagent-workflow` on `main` at `0af0464` (PR 28 merge), clean, in sync with `origin/main` | Verified (`git log`, `merge-base --is-ancestor`) |
| Cloud checkout | same commit `0af0464` | Verified |
| Sol model ID | `config/models.env`: `CODEX_MODEL=gpt-6.2-sol`; LEAD.md: "Sol is `gpt-6.2-sol`" | Verified (file). Account access: To verify (`codex debug models`) |
| Claude builder/reviewer files | `reviewer`: Sonnet, effort high, tools Read, Grep, Glob only. `software-engineer`, `data-engineer`: Sonnet medium. `rescuer`: Sonnet high | Verified (repo files) |
| Codex agent files | `reviewer` and `rescuer` set `model_reasoning_effort = "high"`; builders set no effort (the caller must pass it) | Verified (repo files) |
| Installed agent files | Not checked. `~/.claude/agents` and `~/.codex` are outside the folders I can read. HANDOFF.md says `install.sh global` was still pending after the merge | To verify (smoke step S0) |
| Execution wrapper | `scripts/agent-run.py`: `codex exec --cd <worktree> --sandbox workspace-write` (builder) or `read-only` (reviewer), `-m <model> -c model_reasoning_effort=<effort>`; `claude -p --agent <name> --model --effort`, reviewer limited to Read, Grep, Glob with `dontAsk`. Refuses the caller checkout, the main worktree, and any branch other than `feat/T-N`. Reviewer runs are wrapped in `review-guard.py` | Verified (code) |
| Telemetry | `runs.csv` row per run: start, end, seconds, model, effort, input, cached input, cache write, output, reasoning tokens, source. Codex tokens come from the last `total_token_usage` in the session log. Claude tokens come from `claude -p` JSON, including thinking tokens when reported | Verified (code) |
| Old worktrees | `../Multiagent-workflow-T-11`, `-T-16` to `-T-24` and `~/Projects/phase5-smoke` still exist | Verified (`git worktree list`) |
| Free disk on the Mac | 29 GB (Phase 4: about 34 GB). Docker's own disk is separate and not checked | Verified (`df`); Docker: To verify |

### Measurement gaps found in the code
1. **The effort column is the requested value, not the applied one.** `agent-run.py` writes `args.effort`. The model column is real for Codex (read from the session log) and for `claude -p` (read from `modelUsage`). Codex session logs also record the effort per turn, but `telemetry.py` does not read it. Plan: read it in the analysis script, not by changing `telemetry.py`.
2. **Claude effort cannot be verified** from `claude -p` JSON (it has no effort field). To verify in S0 whether the session transcript records it. If not, every Claude effort is reported as "requested, not verified".
3. **Lead tokens.** An interactive lead session has no token record. A lead started with `claude -p --output-format json` does. So I recommend a headless lead for B and C (section 4). This removes the main gap from Phases 3 to 5.
4. **Allowance figures are whole percents**, typed by you for Claude. A small task may move the Claude 5-hour figure by 0 to 2 points, so per-run percentages cannot separate small runs. Tokens are the main resource measure; percentages are reported per provider and window, never converted to tokens or money.
5. **Any Claude session that drives the Mac uses the same allowance.** A Remote Control session from this project would add its own use to the arm's reading. So you would start each run from Terminal with a provided script, and I would not drive runs through Remote Control.
6. **Phase times inside one session are not separable.** For A (one session), only total time is measured. For B and C, planning, build, review, correction and integration times come from `runs.csv` timestamps around the lead's start and end.

## 2. Experimental configurations (experiment controls only)

| | A Standalone | B Single builder | C Multiple builders |
|---|---|---|---|
| Lead / agent | Sonnet medium, one `claude -p` session | Opus medium lead, headless `claude -p` | Opus medium lead, headless `claude -p` |
| Builders | none | 1 Codex `gpt-6.2-sol` medium via `agent-run.py` | 2 to 3 Codex `gpt-6.2-sol` medium, concurrent per wave, one worktree each |
| Reviewer | self-review only | `agent-run.py claude --role reviewer --agent reviewer --model sonnet --effort high` | same |
| Subagents, web, Copilot | Agent tool, web tools, Copilot all off | web and Copilot off; no Claude Agent-tool subagents | same |

Experiment-only overrides, written in the run prompt, not in LEAD.md or `route.py`:
- Models and efforts are fixed. `route.py` and `plan.py` tier rules (Sol high at tier 2) are not applied. `plan.py` is still used for waves in C.
- No rescuer (it runs at high effort). A task that fails twice ends the run as a failure, recorded.
- Claims, `feat/T-N` branches, the pre-commit hook and `review-guard.py` stay on. No benchmark repo touches a critical zone.
- One reviewer per delegated task. The lead acts only on findings it confirms at a line or with a test.

## 3. Recommended six workloads

Selection rules were fixed before any run. Small tasks: the first SWE-bench Pro V2 Python rows in
dataset order with 2 source files, about 40 to 100 changed lines, at least 2 fail-to-pass tests and
`hard = false`. Substantial tasks: picked by component structure read from the task statement and patch file list.

| ID | Class | Benchmark and version | Instance | Start state | Scale (from patch) | C? |
|---|---|---|---|---|---|---|
| S1 | small, coupled | SWE-bench Pro V2 (`ScaleAI/SWE-bench_Pro`, config `default`, released 2026-09-22) | `instance_ansible__ansible-0fd88717c953b92ed8a50495d55e630eb5d59166-vba6da65a0f3baefda7a058ebbd0a8dcafb8512f5` | base `016b7f71b1...`, image `ghcr.io/scaleapi/swe-bench_pro-v2:<instance_id>` | 2 files (`plugins/lookup/password.py`, `utils/encrypt.py`), about 80 lines, 4 F2P | N/A |
| S2 | small, coupled | same | `instance_ansible__ansible-185d41031660a676c43fbb781cd1335902024bfe-vba6da65a0f3baefda7a058ebbd0a8dcafb8512f5` | base `a7c8093ce4...` | 2 files (`plugins/callback/__init__.py`, `default.py`), about 85 lines, 2 F2P | N/A |
| I1 | substantial, independent | FeatureBench v1.1 (`LiberCoders/FeatureBench`, commit `76b4a45`), split `lite` | `mwaskom__seaborn.7001ebe7.test_regression.ce8c62e2.lv1` | base `7001ebe72423238e99c0434a2ef0a0ebc9cb55c1`, image `libercoders/featurebench-specs_seaborn-instance_52738fbb` | about 740 removed lines: `regression.py` (about 300), `axisgrid.py` (about 420), `utils.ci` | yes, 2 builders |
| I2 | substantial, independent | Commit0 (`wentingzhao/commit0_combined`, lite split) | `cookiecutter` (367 tests) | Commit0 stub commit; pinned in S0 | about 15 modules; many leaf modules with their own test files | yes, 3 builders + integration wave |
| D1 | substantial, dependent | Commit0 lite | `marshmallow` (1229 tests) | base `bd290d2` ("Commit 0"), already set up in `~/Projects/commit0-marshmallow` | about 2,500 lines, 73 stubbed bodies; utils, then fields, then schema | yes, 3 waves |
| D2 | substantial, dependent | FeatureBench v1.1, `lite` | `sphinx-doc__sphinx.e347e59c.test_domain_c.4068b9e8.lv1` | base `e347e59ccc27a646c974526252e39a63870f6ea3`, image `libercoders/featurebench-specs_sphinx-instance_6191afb1` | about 480 removed lines over 8 files; parser, then AST, then symbol table | yes, 2 builders, low expected gain |

Reserves, used only if a workload fails its environment check, in this order:
S: the next qualifying Pro V2 Python row. I or D (FeatureBench): `pydantic__pydantic.e1dcaf9e.test_deprecated_fields.40a2ec54.lv1`.
I2: Commit0 `imapclient`. D1: none (it is the historical anchor).

### Per-workload details
**S1, S2 (SWE-bench Pro V2 ansible).** Spec: the dataset's `problem_statement`, `requirements` and
`interface` fields, given in full to every configuration. Acceptance: `fail_to_pass` plus
`pass_to_pass`, run by the official harness on a clean image. Baseline: gold patch resolves, empty
patch fails (Pro V2 enforces this; recheck in S0). Why: real maintenance changes, small, two files
that must change together. Parallelism: none safe; C not applicable. Limit: the public split is
nearly saturated (Source: Opus 5 scored 638/642 public vs 222/272 private), so correctness will
probably not separate configurations; these workloads measure overhead. Environment: x86 image under
emulation on the arm64 Mac, as in Phase 4.

**I1 (FeatureBench seaborn regression).** Spec: the dataset's `problem_statement`. The fail-to-pass file
`tests/test_regression.py` is deleted from the start state by `test_patch`, so it is hidden from all
configurations; 5 pass-to-pass files stay visible. Components: `_RegressionPlotter` and fit methods in
`regression.py`, plus `utils.ci` (builder 1); grid classes in `axisgrid.py` (builder 2). They meet only at
`lmplot`, which the lead integrates. Why: substantial, two components buildable apart. Limit: `axisgrid.py`
may be only partly exercised by the hidden tests; the gain from builder 2 may be small.

**I2 (Commit0 cookiecutter).** Spec: Commit0 stubs and docstrings; tests visible (Commit0's design).
Acceptance: `commit0 evaluate --backend local` pass count. Planned split, checked against the real stub
in S0: builder 1 `vcs.py`, `zipfile.py`, `repository.py`; builder 2 `config.py`, `prompt.py`, `replay.py`,
`utils.py`; builder 3 `hooks.py`, `find.py`, `environment.py`, `extensions.py`, `generate.py`; wave 2 `main.py`,
`cli.py`. Why: the most clearly independent leaf modules among the 16 lite libraries, each with its own tests.
Limit: module list and imports come from my knowledge of cookiecutter (Inference) until S0 checks them.

**D1 (Commit0 marshmallow).** Same setup and scorer as Phase 3 run 2 (reference 1227/1229 is the scorer's
maximum). Waves: utils, registry, error store, validate, decorators in parallel; then fields; then schema.
Why: you asked for it, and it is the only workload with a documented historical comparison. Limit: both
Phase 3 arms reached the maximum, and the baseline took 7 minutes, so it will probably separate on time and
cost only. The Phase 3 workflow arm used a Sonnet lead and Sol medium and high, so it differs from B.

**D2 (FeatureBench sphinx C domain).** Spec: `problem_statement` (four pieces: `get_display_string`,
`parse_declaration` and `parse_expression`, `get_newest_id`, `Symbol.add_declaration`). Hidden: `tests/test_domains/test_domain_c.py`.
Chain: the symbol table uses declarations from the parser and IDs from the AST. C: builder 1 parser,
builder 2 AST, utility and symbol code, integration by the lead. Expected gain is low; it tests whether C
costs more on dependent work.

Not selected:
- **TinyDB:** reproducible, but 201 tests done in 2 minutes by one agent; too small to show anything new.
- **FeatureBench heavy repos** (transformers, pytorch-lightning, mlflow, pandas, astropy): large x86 images on a Mac with 29 GB free.
- **SWE-bench Verified:** rejected in Phase 3 (flawed tests, contamination).

Baseline test results, dependencies and image sizes for S1, S2, I1, I2 and D2 are not measured yet.
They are the first output of S0. D1's are known (stubs 0/1229, reference 1227/1229).

## 4. Experimental controls and evaluation

- **Start state.** One script creates each workload's start repository from the harness (image `/testbed` or Commit0
  stub commit), as a depth-1 repo with no history and no remote, and records its tree hash. Each run gets a fresh
  copy; the hash is checked before the run.
- **What differs between configurations.** B and C copies also get the workflow overlay (`install.sh project`:
  AGENTS.md, `.workflow/`, hooks). That overlay is the treatment. It is removed from the scored diff.
- **Same inputs.** Same task text, same visible tests, same test command (a local venv or `pt.sh`), same
  wall-clock cap. Builders and A see the same repository files.
- **Fresh context.** Each run is a new `claude -p` process; each builder is a new `codex exec` session
  (`agent-run.py` already does this).
- **No leakage.** Reference repos, gold patches, hidden tests and the `repos/` folders live outside every run
  folder. Prompts forbid web access and other copies of the library; A runs with web tools disallowed.
  After each run I search the transcripts and session logs for paths outside the run folder and
  for package-source reads (FeatureBench's own check).
- **Limits.** Wall clock: small tasks 30 min (A) and 60 min (B), substantial 60 min (A) and 120 min (B, C).
  Retries: the LEAD.md rule (same failure twice stops a task). No reruns of a single configuration.
- **Order.** A fixed rotation across workloads, set now: D1 A B C, S1 B A, I1 C A B, S2 A B, I2 B C A, D2 A C B.
  Each run starts after the previous one's score and readings are saved.
- **Evaluation, identical for all.** The run's final diff is applied to a clean start state and scored by the
  official harness: `commit0 evaluate --backend local`; `fb eval -p <preds.jsonl>`; SWE-bench Pro
  `swe_bench_pro_eval.py --use_local_docker` (marked beta upstream) on the V2 images. AI review is recorded
  separately and never counts toward correctness.
- **Failed runs stay in the results.** Invalid runs (for example a leakage hit) are kept and marked, with the reason.

## 5. Measurement plan

| Metric | Source | Available? |
|---|---|---|
| Acceptance, regression, partial scores | harness reports (F2P, P2P, Commit0 pass count) | yes |
| Remaining defects | failing tests after scoring; confirmed review findings not fixed | yes |
| End-to-end wall clock | script start to final commit (scoring excluded, reported separately) | yes |
| Planning, build, review, correction, integration time | B, C: `runs.csv` timestamps and lead start and end. A: total only | B, C yes; A total only |
| Agent invocations, retries, parallel time | `runs.csv` (`attempt`), `telemetry.py task-summary` (elapsed vs agent seconds) | yes |
| Tokens: Codex | session log totals via `agent-run.py` | yes (undocumented format) |
| Tokens: A, headless lead, Claude reviewer | `claude -p` JSON | yes, if S0 confirms nested `claude -p` reports correctly |
| Reasoning tokens | Codex `reasoning_output_tokens`; Claude thinking tokens when reported | partly |
| Model per invocation | Codex session log, Claude `modelUsage` | yes |
| Effort per invocation | Codex session log (analysis script); Claude: requested only | Codex yes; Claude unverified |
| Claude allowance (5-hour, weekly) | typed by you at each run start and end | whole percents, account-wide |
| Codex allowance | `usage.py --compare` | whole percents, can be stale |
| Collaboration | `log.csv`, review verdicts, hook output, merge results | yes |

Unavailable figures are written `unavailable`, never 0.

## 6. Scope and resource estimate (Inference, from Phase 3)

Runs: 6 A + 6 B + 4 C = **16** (C is not applicable to S1 and S2), under the 18-run cap.
Phase 3 marshmallow used +7 Claude 5-hour points (A-like) and +15 (B-like) plus +4 Codex weekly points.
FeatureBench tasks are larger (about 790 changed lines on average; 2025 agents resolved 11 to 20%).

| | Per run, small | Per run, substantial | All 16 runs |
|---|---|---|---|
| Wall clock | 5 to 30 min | 15 to 120 min | about 10 to 20 h of runs, plus scoring |
| Claude 5-hour | 2 to 8 points | 7 to 30 points | 150 to 350 points, over 5 to 10 windows |
| Claude weekly | 0 to 1 | 1 to 4 | about 15 to 40 points |
| Codex weekly | 0 to 2 | 3 to 8 | about 25 to 60 points |

The Opus lead may cost more than the Phase 3 Sonnet lead (the tinydb Opus lead was +11 points for a tiny library).
Disk: 5 to 6 Docker images; sizes unknown, roughly 10 to 20 GB (Inference). That fits 29 GB only with room
to spare if Docker's disk has space; S0 checks.

## 7. Minimal infrastructure

Outside the workflow repo, like Phase 4: `~/Projects/phase7-bench/`.
- `workloads.json`: pinned dataset revisions, instance IDs, base commits, image digests, start-tree hashes.
- `setup-workload.sh`: builds the start repository and test environment, prints the hash.
- `run.sh <workload> <A|B|C>`: copies the start state, installs the overlay for B and C, starts the run with the
  fixed prompt and caps, saves JSON output, transcripts, the diff and timestamps. You start it from Terminal and
  type `/usage` before and after.
- `prompts/`: `A.md`, `lead-B.md`, `lead-C.md`, written once and frozen (hashes in the results).
- `score.sh <workload> <run>`: applies the diff to a clean copy and runs the official harness.
- `analyze.py`: reads `runs.csv`, `log.csv`, scores and readings; writes `results.csv` and tables, with speedup
  vs A per workload.

In the workflow repo, on `feature/phase7-benchmark`: `docs/specs/phase7-benchmark.md` (this protocol) and,
at the end, `docs/phase7-results.md`. No change to production scripts, LEAD.md, agents or `route.py`.

## 8. Smoke test and stopping conditions

S0, no agents (about 1 to 2 h of setup):
1. Check installed agents (`~/.claude/agents/reviewer.md` limits, Codex agent files), `claude --version`, `codex debug models` shows `gpt-6.2-sol`.
2. Pin dataset revisions; check cookiecutter's real stub modules against the planned split.
3. Build each start state twice; tree hashes must match.
4. Score the gold patch (must pass) and an empty patch (must fail) for all six workloads. Record baseline results and image sizes.

S1, agents on a throwaway task (Commit0 `deprecated`, not in the set): about 5 to 10 Claude 5-hour points.
1. One A run: JSON reports Sonnet, tokens present.
2. One C run with 2 parallel builders and 1 review: each Codex session's `cwd` is its own worktree, its log shows
   `gpt-6.2-sol` and effort medium, `runs.csv` rows complete, `review-guard` exit 0, the headless lead's
   nested reviewer reports tokens, task timings sum correctly.
3. Leakage scan finds nothing; the scorer reads the run's diff.

Then D1 (all three configurations), then a review with you before the other five workloads.

Stop and report when:
- **Measurement:** a run lacks model, tokens or times where S1 showed them; Codex model or effort differs from the
  setting. The run is kept and marked invalid; no further runs until fixed.
- **Environment:** gold does not pass or empty patch does not fail; start hashes differ; the harness errors.
  Replace with the listed reserve only before that workload's first run.
- **Isolation:** `review-guard` exit 1, writes outside the worktree, or a leakage hit.
- **Resources:** Claude 5-hour above 60% used before a run (wait for reset); one run above 35 Claude 5-hour points
  or twice its wall cap (stop it, keep it as partial); phase totals above +25 Claude weekly or +30 Codex weekly
  points (pause and ask you).

## Sources
- FeatureBench paper: https://arxiv.org/html/2602.10975v1 ; site: https://libercoders.github.io/FeatureBench ; dataset card: https://huggingface.co/datasets/LiberCoders/FeatureBench/blob/main/README.md ; package: https://pypi.org/project/featurebench/0.2.1/
- SWE-bench Pro V2: https://labs.scale.com/blog/swe-bench-pro-v2 ; harness: https://github.com/scaleapi/SWE-bench_Pro-os
- Commit0: https://github.com/commit-0/commit0 ; paper: https://arxiv.org/html/2412.01769v1
- Task rows read through the Hugging Face dataset viewer API on 2026-12-10.

## Deviations during execution (details in HARNESS-CHANGES.md)
- SWE-bench Pro V2 scored with its V2 harness (Harbor, oracle and nop agents), not `swe_bench_pro_eval.py` (v1 only).
- Commit0 images from Docker Hub (`wentingzhao/<lib>:v0`), because `commit0 build` fails (uv not on PATH).
- FeatureBench: empty patches are rejected by `fb eval`, so a comment-only patch is the empty check; scoring
  on macOS needs `evals/fb/fb_eval_nogpu.py` (GPU request off). Images are about 29 GB each, one at a time.
- Cookiecutter needs a base wave (extensions, environment, utils, log, prompt) before parallel builders.
- The orchestrating lead runs headless (`claude -p`); lead tokens come from `modelUsage`, because the
  top-level `usage` undercounts after background waits.
- Codex memories turned off in `~/.codex/config.toml` for the experiment (backup kept).
- Disallowed for A and leads: Agent, Task, WebFetch, WebSearch, Workflow, advisor, and (from I2-A) scheduling
  tools. advisor stays listed (server-side); no run called it.
- Claude readings typed by Tim until S2-A, then read automatically with `claude-usage`.
- Order changed across workloads (small tasks first); order within each workload kept.
- Pause rules changed at Tim's request (5-hour, weekly and Codex thresholds).
- Runs wrapped in `caffeinate -i` and launched detached from I1-A on.
- Two invalid seaborn runs rerun with Tim's approval (I1-C-1 interrupted; I1-B-1 stopped at Tim's pause).
