# Project context: Multi-agent workflow

Last updated: 2026-12-11 (Phases 4, 5 and 7 merged). Central file: read this first. Mark "(unverified)" = not checked against docs or a real run.

## Goal
Build a multi-agent coding workflow that spreads three allowances sensibly: Claude Pro ($20) and ChatGPT Edu (Codex, about $20 capacity), either of which can lead or build, and free GitHub Copilot as a read-only estimator and cheap first-pass reviewer. Token efficiency matters throughout. The user hits the Claude limit a few times a week. Target machines: a desktop and a Mac; the setup must work on Mac or Windows.

## Requirements
- Roles exist as pairs on the Claude side and the Codex side: software-engineer, data-engineer, reviewer, rescuer. Explanations: a read-only Copilot explainer for both leads; the lead explains itself if that fails (user, 2026-12-07). Retired explainers are in `agents/retired/`. Copilot also has a read-only estimator.
- The lead is swappable: Claude (Opus or Sonnet) or Codex (Astra or Sol). Opus or Astra as lead is approved once at session start. The lead picks Sonnet or Sol per task (Haiku only for low-risk mechanical, non-critical work) and says why in one line; the user can override. Ties go to Sol. It never guesses usage.
- Usage-aware routing: assign automatically when more than 30% is left after the task's estimated cost, with a one-line note (agent, model, effort, estimated cost). Below that, show a decision card: each option with estimated cost, what is left per window (5-hour and weekly for Claude and Codex, month for Copilot), and a "wait for reset" option with reset times.
- A running task always finishes. If a limit is hit mid-task, ask: switch provider or wait. If a usage reading is unavailable, say "reading unavailable" and never assume a number. Weekly usage is a warning only.
- Always needs the user's approval: Opus, Astra, anything touching real data, and merging to main. Opus planning is approved once per feature.
- Parallel work: the heavier portion goes to the provider with more headroom (left minus estimated cost), swapping only when the gap is about 20 points or more; default is complex work to Claude. Risk zones and approvals override balancing. Each parallel task works in its own git worktree and branch, lists its files in a claims file with no overlap, and an interface file is written first.
- Critical tasks: the lead writes the spec and threat model, Sol at high builds, Claude reviews whoever leads; if Claude is unavailable the merge waits. Critical means a listed zone folder, or hard to undo or notice (full definition in the repo's template `LEAD.md`). Not only payments and auth; data work counts.
- Context window: Copilot gives a rough size (small, medium, large). The lead keeps `auto` unless the task is large and cannot be split, then asks the user. The user changes their own session; settings files are never edited by the lead. Suggest `/clear` after handoff.
- Git: one `feature/<name>` branch per feature (never `feat/...`), one `feat/<task-id>` branch per task. Commits happen after tests pass, only on branches, never to main; Codex helpers do not commit, the lead does. Hooks enforce this.
- Review: a different provider reviews, as a read-only report (reviewers never rewrite code). Claude reviewing Codex's work is preferred. If Sonnet builds, a Codex model reviews. Copilot does a cheap first pass only. The rescuer (other provider) is called once per task after two failures or about 2x the estimate, on Sonnet high or Sol high. It runs again on Opus or Astra only if it reports ESCALATE and the user approves.
- Logging: one row per task in `.workflow/log.csv`, written by the lead for now (a router script later), with `unavailable` for numbers it cannot read. Also a ccusage cross-check, a short retro per feature, and a wrap-up `summary.md` per project. No secrets or real data in logs.
- Repo structure for token efficiency: short root AGENTS.md (30-60 lines, only what cannot be inferred from code), CLAUDE.md that imports it, per-zone AGENTS.md, one spec per feature, HANDOFF overwritten per task, small files, few agents and MCP servers.

## Decisions (with reasons)
- Lead picks the builder (replaces "Codex builds all non-critical work"). Reason: the lead can judge complexity and context. Tie-break to Sol because Claude's allowance is scarcest.
- Tier ladder. Tier 0 Sol low / Haiku for mechanical work; tier 1 (default) Sol medium / Sonnet medium; tier 2 Sol high (xhigh if causes interact) / Sonnet high; tier 3 Astra / Opus medium, needs approval. Raise effort before switching model on the OpenAI side; on the Claude side go to Opus medium instead of pushing Sonnet to xhigh or max.
- Hybrid routing: hard rules (zones, approvals) first; Copilot reads the repo and supplies labels (size, difficulty, relative cost) and can only raise the ladder's tier, never lower it; usage then filters affordable options. Copilot's labels are checked against the log before being trusted.
- The lead may choose Sonnet high or Sol high itself. Sol high for a clear spec or when Claude is tight; Sonnet high when it must trace existing code or run many command-line steps. Evidence is weak (no coding test with both at high effort found), so revisit with own tasks.
- Lead commits for Codex: its sandbox protects `.git`, including a worktree's Git folder, and the plugin runs with approval policy `never`. Widening `writable_roots` would let Codex alter hooks or move `main`; a test command was given, not run.
- Reviewers never commit.
- The lead picks builder effort per task (medium default, high for harder work). Codex builder files set no effort, because a file value would override the lead's request.
- GPT-6 Luna is dropped: it is not in the user's Codex plan (user, 2026-12-07). The old Codex explainer is in `agents/retired/`.
- No rule requiring approval before building critical tasks (user declined, 2026-12-07).
- Coordination files live in `.workflow/`, not `.agents/`, because Codex's default sandbox keeps `.agents` and `.git` read-only and blocks network. Approve `claude -p` when asked; do not open the sandbox. Side effect: Codex builders can now write the claims file, so only the hook and instructions guard it.
- Write the role prompts ourselves as short prompts; use only built-in agents and the official Codex plugin commands as-is. Reason: public libraries are mostly generic, give reviewers write access, and add context overhead to every session.
- Enforce rules in git hooks, not prompts. Reason: prompts are not guarantees, and one hook covers Claude, Codex and Copilot.
- Codex reviewers are read-only by how Codex is launched (`/codex:review`, `/codex:rescue` without `--write`, or `codex --sandbox read-only`), because `sandbox_mode` inside a Codex agent file does not override the parent session (per current docs).
- The Codex plugin cannot target a named Codex custom agent (per its repo files). Paste a role's instructions into the task text. Keep the plugin's review gate off, because OpenAI's README warns it can drain usage.
- Pin Claude Code's default model to Sonnet. Reason: the docs say Pro defaults to Opus 5.5.
- Model IDs for Codex agents live in `config/models.env` and are written into the TOML files at install time; Claude agents use the aliases `sonnet`, `opus`, `haiku`. Pin full model names during a project so log comparisons stay valid; update between projects.
- Free tools chosen: ccusage, git hooks plus gitleaks/Semgrep later, each CLI's native guardrails, Worktrunk (optional), Playwright CLI and Stripe CLI only when needed. Skipped: big agent libraries, Context7 (security flaw), the plugin's review gate.
- Hooks only run in a worktree if `.githooks` is committed (found in testing), so commit the project install on main before creating worktrees.
- File handling for this project: this file is the central document, read first; every fact lives in one file only; new `.md` files are named by topic (not chat or date) and listed in the File index with one line each; stale or overlapping files get merged or deleted. Reason: the user's standing instruction, and it keeps token use low.
- The lead keeps small tasks (not critical, tier 0 or 1, a clear change to one or two files) unless the user asks it to delegate or its allowance is low. Reason: each handoff has a large fixed startup cost.
- The lead runs the full tests before review and confirms each finding at file and line, or with a failing test, before acting.
- Audit items deferred until the log has data: cutting roles, shrinking `LEAD.md`, changing review direction. The single-agent experiment waits for real tasks; start with 4 to 6.
- The push deny rule also matches branches like `maintenance`; left as is because it errs on the safe side.
- Plan in the claude.ai project, build in a local Claude Code session, hand off with the lead prompt. Claude Code Projects not used for now (uses the plan faster; cloud threads lack the Mac's setup).
- Copilot usage is not automated for now: `/usage` shows it, and the SDK route would add a dependency for the smallest role. Revisit if credits often run out.
- Log what each task costs (time, and change in percent left per window, from `scripts/usage.py`) before building the decision card. Gather 4 to 6 tasks first. T-1 has no figures. The logging rule is untested.
- Build in phases: 1 basics, 2 usage readers and the card, 3 first real project (logged, static rules), 4 Copilot estimator and calibration, 5 operational reliability, 6 real-project evaluation (next), 7 controlled efficiency benchmark (done before 6).
- Codex builds and reviews go through `scripts/agent-run.py`, not `/codex:rescue` (Phase 5). Reason: the plugin's forwarder never passes `--cwd`, so Codex ran in the lead's checkout instead of the task worktree.
- The Claude reviewer has only Read, Grep and Glob, and `scripts/review-guard.py` checks the worktree before and after each review (Phase 5). Reason: a prompt rule alone did not stop edits, and a subagent's `permissionMode` is overridden by the parent's.
- Do not expand the Copilot calibration set until builder tokens are recorded and real tasks are used (Phase 4 result).

## Current state
- Repo: github.com/Timothytran109/Multiagent-workflow (private). `main` includes the audit (PR #5), the audit fixes (PR #6), this file (PR #7), the Claude status line (PR #8), the workflow installed in this repo (PR #10) and the usage reader (PR #11).
- Phase 2 step 1 done (2026-12-08, user's Mac). Claude: `scripts/claude-statusline.py` is switched on and saved both windows to `~/.claude/usage/claude-limits.json`. Codex: all 7 session logs held 5-hour and weekly `rate_limits` (CLI 0.174.0, `edu_plus`; undocumented format); readings go stale until Codex runs again. Copilot: `/usage` (CLI 1.0.123) showed 59 of 200 AI credits used, reset in 23 days.
- Usage reader built (T-1, 2026-12-08): `python3 scripts/usage.py`, spec `docs/specs/usage-reader.md`. First real workflow task: Claude led, Codex Sol medium built, Claude reviewed (PASS-WITH-NOTES). The user ran it and confirmed the numbers match Claude `/usage` and Codex `/status` (2026-12-08). Open follow-up: no test that a non-`token_count` event is ignored.
- Audit: `docs/workflow-audit.md` (2026-12-08). Fixes in PR #6: pre-commit handles names with spaces or non-ASCII characters and checks the old path of moved files; `scripts/test-hooks.sh` (13 of 13 passed on the Mac checkout, run in a Linux VM); log template; new lead rules. The new lead rules are untested with a real agent. Existing projects keep old copies until updated.
- Phase 1 is done: role agents, Copilot estimator and explainer, project templates, git hooks, `install.sh`, models-check, Claude settings snippet. Both lead directions completed a trial.
- Trial T-1 (`~/Projects/workflow-trial`): Codex Sol low built, 2 tests pass, Claude review PASS (per handoff). Found that Codex cannot commit in a worktree; fixed in dc213f5.
- Trial T-2 (`~/Projects/workflow-test`, new rules): lead called it critical, chose Sol high, waited for approval as asked; 10 tests pass (rerun in a VM). Sol high and review PASS are from the lead's records only. Merged into `feature/customer-dedup` (c9f9a94); its `main` is 8d8be23.
- Trial T-3 (Codex Sol lead, `feature/codex-lead`): Claude Sonnet built via `claude -p` (with a substitute agent passed through `--agents`, which outranks the installed `software-engineer`, so that agent was not tested), Codex reviewed, Copilot explainer ran (per Codex's report); 17 tests pass (rerun in a VM). Code on `feat/T-3` (66caa63), not merged. Phase 1 counted as done; rescuer, escalation, Claude review via `claude -p` and desktop setup remain untested.
- README Mermaid charts (including architecture): not render-tested. The approval pause in T-2 came from the prompt; `LEAD.md` does not require approval before building.
- Mac: Copilot CLI 1.0.123, Codex CLI 0.174.0, review gate off, Codex default Sol medium (user confirmed). Estimator passed one small test.
- Usage (ccusage, 2026-12-07 14:39): the largest Claude session was about 95% cache reads. Review cost alone is not measured.
- Decision card and 30% rule built (T-5, 2026-12-08): `python3 scripts/route.py`, spec `docs/specs/decision-card.md`. Costs come only from the log (median of at least 3 tasks per tier and provider), so it shows a card until enough tasks are logged. Readings older than 15 minutes are not used; typed Claude figures count as current.
- Phase 3 first run done (2026-12-08): Commit0 tinydb built by one Sonnet agent and by the workflow; both 201/201. The single agent used 4 points of the Claude 5-hour window in 2 minutes; the workflow used 11 Claude points and 14 Codex points in 13 minutes. Details: `docs/phase3-results.md`.
- Phase 3 second run done (2026-12-09): Commit0 marshmallow (1229 tests, max score 1227), Sonnet lead. Both arms scored the maximum. Single agent: 7 min, +7 Claude 5-hour points. Workflow: 29 min, +15 Claude points, +4 Codex weekly points. Tier 2 review found one real defect again; tier 0 to 1 reviews found one low defect in 8 reviews over two runs. Library and lead model both changed, so the lead's effect is not isolated. Details: `docs/phase3-results-marshmallow.md`.
- Reliability and adaptive execution (PR 24 to 26, 2026-12-09): `scripts/plan.py` picks each task's path (direct, single builder, parallel, dependency-aware) from `TASKS.md` and `claims.md`; `install.sh update` syncs templates into installed projects. Spec `docs/specs/reliability-adaptive.md`.
- Phase 4 done (PR 27, 2026-12-10): 12 tasks, Codex Sol builders. Copilot size vs elapsed time Spearman 0.67, human sizes 0.66; Copilot added nothing beyond the human sizes; tier was nearly constant; builder tokens unavailable; "Likely files" 96% recall. Not expanded. Details: `docs/phase4-results.md`.
- Phase 5 done (PR 28, 2026-12-10): `agent-run.py`, `review-guard.py`, `telemetry.py`, `usage.py --compare`, `plan.py --archive`, new time and token columns in `log.csv` and `runs.csv` (migrated by `install.sh update`). The reviewer's write block is only partly verified (the tool limit showed; no write was attempted). Spec `docs/specs/phase5-reliability.md`; handoff for Phase 6 in `.workflow/HANDOFF.md`.
- Phase 7 done (PR 29, 2026-12-11): 16 runs on 6 workloads. A (Sonnet medium alone) solved 4 of 6 and was fastest on every workload; it failed the two FeatureBench tasks (seaborn 41/52, sphinx 28/35) because it stopped at the given interface. B (Opus lead, one Codex Sol builder, Sonnet reviewer) and C (2 to 3 parallel builders) solved 6 of 6 at 2 to 13 times A's time, because the Opus leads widened the scope. Opus vs Sonnet is a confound. C beat B only on seaborn. No review fix changed a score. Details: `docs/phase7-results.md`, harness in `benchmarks/phase7/`.
- Not built: Copilot usage reading. An earlier router sketch is not in the repo and does not match the design.
- Not tested: real Windows, desktop setup, rescuer and escalation, Codex helper at high effort, `--model` in a real handoff, Claude lead calling the Copilot explainer, `claude -p` review call, installed Claude agents called from Codex, PowerShell deny rules, per-call subagent effort (needs Claude Code 2.1.292+).
- This file lives in the repo at `docs/project-context.md`; that copy is the master.
- User's access: Claude Pro with Opus 5.5 but not Fable; ChatGPT Edu with GPT-6.2 Sol and Astra (and 6.1 Terra); Copilot Free.

## Open questions
- What OS is the desktop? Unconfirmed; the setup now targets both.
- Review gate for `/Users/timothytran/Projects`: an earlier report said enabled; unverified whether disabled (it is per folder).
- Startup token cost per handoff (Codex 21.5k, Copilot 17.3k for a one-word reply; how it was measured is not recorded): re-measure from the log.
- Can a script read Copilot usage without extra dependencies? `/usage` shows it interactively.
- How much does the Claude-to-Codex handoff cost per task in Claude usage? Measure on the first project.
- Can claims be enforced on the Codex side as well as the Claude side (hooks)? Unverified.
- Codex ships built-in `worker` and `explorer` agents; are custom builder agents even needed? Unverified.
- Should tier 0 to 1 tasks skip review? Weak support from two runs (10 reviews); not decided. Next test: no tier 1 reviews, tier 2 reviews kept.
- Why did Codex start on Luna while `config.toml` said Sol? Unexplained.
- First real project, each project's definition of done, and permission settings: deferred by the user.

## Next steps
1. Phase 6: run the workflow on real tasks from the user's own projects, with sizes from the user and every delegated run through `agent-run.py`. Before that, run `install.sh global` and `install.sh update <project>` and merge `LEAD.md.new` by hand. This also logs the 3 rows per tier and provider that route.py needs.
2. Phase 7 follow-ups: run A with Opus medium, and A with Sonnet plus one "restore missing dependencies" instruction, on seaborn and sphinx; repeat B and C there. Find workloads that do not hit the score ceiling.
3. Set up the desktop with `SETUP.md`.
4. Check the README charts; move the T-3 "allow" rules in `~/.codex/rules/default.rules` aside if not done (both unverified).
5. Start a usage-tracking project with a ccusage chart (ccusage shows usage, not allowance left).

## File index
Repo `Timothytran109/Multiagent-workflow` (branch `main`):
- `docs/project-context.md`: this file, the central summary. Keep it short; move a section to its own file when it grows long.
- `docs/specs/usage-reader.md`: spec for the Phase 2 usage reader.
- `docs/specs/decision-card.md`: spec for the decision card and 30% rule. `docs/specs/install-dry-run.md`: spec for honest dry-run output.
- `docs/phase3-results.md`: Phase 3 run 1 (tinydb), single agent vs workflow.
- `docs/phase3-results-marshmallow.md`: Phase 3 run 2 (marshmallow, Sonnet lead), same comparison.
- `docs/workflow-audit.md`: audit of 2026-12-08 with evidence and a proposed experiment (historical; its status table predates Phases 4 to 7).
- `docs/phase4-results.md`: Phase 4 Copilot estimator calibration. Data and `analyze.py` in `project-log/calibration/`.
- `docs/phase7-results.md`: Phase 7 benchmark (A, B, C on 6 workloads).
- `docs/specs/reliability-adaptive.md`, `docs/specs/phase4-calibration.md`, `docs/specs/phase5-reliability.md`, `docs/specs/phase7-benchmark.md`: specs and protocols for those phases. Other specs in `docs/specs/` cover single features (install update, claims hardening, Copilot estimate check).
- `benchmarks/phase7/`: Phase 7 harness, frozen prompts, run records and reports (paths are for the user's Mac).
- `README.md`: how-it-works charts, layout, install commands, rules in short, not built yet, unverified. Overlaps this file's Requirements; keep it short.
- `install.sh`: installs agents globally, adds templates and hooks to a project.
- `agents/claude/*.md`: software-engineer, data-engineer, reviewer, rescuer (Claude definitions).
- `agents/codex/*.toml`: the same four roles for Codex; model IDs filled from `config/models.env`.
- `agents/copilot/*.agent.md`: read-only estimator and first-pass reviewer; read-only explainer.
- `templates/project/`: AGENTS.md, CLAUDE.md, `.workflow/` (LEAD, claims, tasks, handoff, log), `docs/` (spec template, decisions).
- `templates/zone-AGENTS.md`: rules for a critical zone folder (payments, auth).
- `hooks/pre-commit`, `hooks/pre-push`: block commits and pushes to main; enforce claims.
- `config/models.env`: Codex model IDs. `config/claude-settings-snippet.json`: pins Sonnet and deny rules (untested syntax).
- `scripts/models-check.sh`: biweekly model catalog check. `scripts/copilot-estimate.sh`: Copilot estimator wrapper (flags checked against CLI 1.0.123; one end-to-end run, 0.37 AI credits, 2026-12-08).
- `scripts/test-hooks.sh`: tests both git hooks.
- `scripts/claude-statusline.py`, `scripts/test-statusline.py`: save Claude usage limits, and their tests.
- `scripts/usage.py`, `scripts/test-usage.py`: report Claude and Codex allowance left, and their tests.
- `scripts/route.py`, `scripts/test-route.py`: decision card and 30% rule, and their tests.
- `scripts/test-install.sh`: checks that `install.sh --dry-run` changes nothing and reports nothing as done.
- `scripts/plan.py`: execution path per task, and `--archive` for merged tasks. `scripts/agent-run.py`: runs one Codex or Claude agent in its task worktree and logs a `runs.csv` row. `scripts/review-guard.py`: detects reviewer changes. `scripts/telemetry.py`: Codex session tokens and per-task timing. Each has a `scripts/test-*.py`.
- `project-log/`: finished tasks.
- `SETUP.md`: per-machine setup for a person or an agent.
- `scripts/setup-claude-settings.py`: merges our Claude settings; `--auto-context` resets window sizes.
- `.gitattributes`: keeps LF line endings.
- `.gitignore`: ignores model snapshots, backups, `.DS_Store`.

Outside the repo (unverified retention):
- Earlier router sketch in my cloud workspace (`route.js`, `statusline.js`, `setup-router.sh`, `parts/`): superseded; consider deleting or rebuilding for Phase 2.

Suggested new files when they grow: `docs/design.md` (routing rules, tier ladder, parallel-work rules, kept out of this file once long), `docs/research-notes.md` (model benchmarks and tool findings, which change on their own schedule).
