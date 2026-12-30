# Project context: tstack (multi-agent workflow)

Last updated: 2026-12-23 (review, small-change and defect-count rules). Central file: read this first. Mark "(unverified)" = not checked against docs or a real run. Reasons for decisions are in [`docs/decisions.md`](decisions.md).

## Goal
A reusable engineering workflow for software and data engineering, from small fixes and scripts to complete end-to-end systems, using three subscriptions: Claude Pro, ChatGPT Edu (Codex) and GitHub Copilot.
- Quality first: correctness, simplicity, maintainability, security and reliability come before token use and speed. No AI slop.
- No overengineering: no unneeded abstractions, dependencies, features, agents, mandatory steps or restrictive instructions.
- Multi-agent work stays available and is used when it meaningfully improves the result, not by default. More allowance is acceptable for a real quality gain.
- Speed and allowance use are per-project preferences. If quality cannot be met with the available resources, pause and tell the user; never lower the standard silently.
- Take individual practices from Karpathy-style coding rules, Matt Pocock, Lauren Tan (pstack) and Garry Tan (gstack), not whole frameworks.
- Target machines: a Mac and a Windows desktop.

The original goal (spread three allowances, token efficiency first) was replaced on 2026-12-11 after a requirements interview with GPT.

## Requirements
Agreed requirements.

### Per-project settings
Set in the spec. The planning interview asks about a setting only when the request does not make it clear.
- **Maturity:** prototype, standard or production. Sets the quality bar, test depth and documentation. No production infrastructure on a prototype.
- **Check-in level** (involvement, authority, reporting), **pace** (speed or economy at equal quality), **learning** (on or off).
- **Team:** who works on each code task, from the lead alone to parallel builders with a reviewer each. Default: the lead decides. A team never removes a required review. Rules: [`calling-agents.md`](../procedures/calling-agents.md#team).
- **Models:** optional. Models named in a spec are binding; otherwise the engineer chooses. The lead follows them; the spec template has the field.
- Other preferences from the requirements interview (research depth, technology freedom, scope) use the defaults below and are recorded only when they differ.

### Engineering defaults
- **Scope:** the smallest complete change. Edit other files when correctness needs it and say why. Report unrelated problems separately; refactor more broadly only when the user asks.
- **Coding rules (Karpathy-style):** think before coding and state assumptions; keep it simple; change only what the task needs; work toward checks that can be verified.
- **Technology:** use existing tools where suitable; add a dependency only with a reason (compatibility, security, maintenance, license, cost).
- **Models:** the engineer picks model and effort per task with a one-line reason, and the user can override. Opus or Astra need the user's approval when under 30% is left in either window (5-hour or weekly). Tie-breaks go to Sol, because Claude's allowance is the scarcest. Haiku only for low-risk mechanical work.
- **Failure recovery:** after the same failure twice or about 2x the estimate, stop and call the rescue procedure once (other provider, Sonnet high or Sol high). Escalating to Opus or Astra follows the model rule above.
- **Changing requirements:** the engineer handles small deviations and records them in `docs/decisions.md`. Changes to acceptance criteria, constraints or non-goals go back to the user.
- **Planning approval:** explicit for substantial new projects, conditional for routine work, automatic only when the user authorizes it.

### Verification and review
- **Every task:** the lead runs the tests itself and checks the acceptance criteria; it never trusts a builder's report.
- **Real result:** passing tests alone is not done. Each spec names at least one check of the real thing (run the CLI on sample input, call the API, run the pipeline on fixture data and check the output, or drive the UI and look at a screenshot). The lead runs it and pastes the output. Scaled by maturity. Template field "Real-result check".
- **Bug fixes:** reproduce first, then show the same reproduction passing. "Inconclusive" is not a pass. Skipped steps are written down with a reason.
- **Independent review** by the other provider for critical zones, production maturity, weak tests, uncertain tasks, retries and code the lead wrote itself. Reviewers are read-only and never edit. If that provider is unavailable, a non-critical task gets a fresh session of the builder's provider, named in the verdict.
- **Either provider unavailable for a critical task:** the user chooses each time: the other provider does the job (model named in the report), or the work waits.
- **Small changes** (tier 0, text or a version number, one or two files): one task, no spec, review or probe. Steps: `procedures/playbooks/small-change.md`.
- **Probe pass:** once per feature, on the integrated feature branch, the other provider (or a fresh session of the same one, if the other is unavailable) tries to break the result (checklists for data, software and applications) and writes failing tests only. Off for prototypes. Reviewed after 3 to 5 features. Skill `probe`; `LEAD.md` says when.
- No multi-reviewer panel for now. Add one more plain read for critical or production work only if the log shows bugs getting past review.

### Operational permissions
| Action | Default |
|---|---|
| Branches, worktrees, edits within approved scope, tests, local development services, local commits | Autonomous |
| Push feature branches | Configurable per project |
| Merge into main | User approval |
| Development deployment | Configurable per project |
| Production deployment, destructive operations, extra spending | Explicit user approval |
| Anything touching real data or credentials | Never; fixtures and sample data only |

### Roles, skills and structure
- **Lead:** swappable, Claude (Opus or Sonnet) or Codex (Astra or Sol). It plans, picks builders and models, runs tests and checks, integrates verified checkpoints, and explains things itself.
- **Agents** only where isolation or permissions differ: one builder, one researcher (writes only to `docs/research/`) and one read-only reviewer per provider (`builder`, `researcher`, `reviewer`). The rescuer is the builder run with the instructions in `procedures/rescue.md`.
- **Skills** for jobs that happen only sometimes: `spec` (planning), `probe` and `data-engineering`, kept in the workflow repo and installed into Claude Code and Codex. Add a skill only for a recurring problem no current skill or rule covers; app-specific skills go in that project. Installed into `~/.claude/skills` and `~/.agents/skills`.
- **Copilot:** no routine role. The estimator, the explainer agent and the first-pass review are retired. The user opens Copilot directly to understand a codebase.
- **Usage-aware routing:** assign automatically when more than 30% is left after the estimated cost, with a one-line note; otherwise show the decision card. A running task always finishes. If a reading is unavailable, say "reading unavailable" and never assume a number.
- **Parallel work:** the heavier portion goes to the provider with more headroom, swapping only at about a 20-point gap. Each parallel task gets its own worktree and branch, an interface file written first, and claims with no overlap. The runner checks committed claims after every builder and rescuer run, including single tasks.
- **Critical tasks:** a listed zone folder, or anything hard to undo or notice (stored data, schemas, joins and totals, personal data, money, logins, secrets). The lead writes the spec and threat model, Sol high builds, Claude reviews.
- **Git:** one `feature/<name>` branch per feature, one `feat/<task-id>` branch per task. Commit only after tests pass, never on main. Both providers commit verified checkpoints on the assigned task branch. See [permissions](permissions.md) for the limits of enforcement.
- **Logging:** one row per task in `.workflow/log.csv` and one per agent run in `.workflow/runs.csv`, with `unavailable` for any figure that cannot be read. `defects_later` counts defects found after a task was archived; blank means nobody checked. No secrets or real data in logs.
- **Instructions stay short:** short human-written `AGENTS.md`; `LEAD.md` keeps the routing rules, and step procedures (logging, rescue, calling the other provider, context window) move into files the lead opens only when it reaches that step. `agent-run.py` gives Codex builders and reviewers their role instructions automatically.

### Planning
- `spec` skill (named `spec` because `plan` collides with Claude Code's `/plan` and a bundled Codex skill): skips the interview for small, clear tasks. Otherwise it runs Matt Pocock's `grilling` skill in rounds (numbered questions with recommended answers), looks up facts itself, and stops when the acceptance criteria are testable and no open question changes design, cost or risk. It checks that `grilling` is installed and stops with a clear message if not.
- One shared spec per feature at `docs/specs/<feature>.md` in the project's repo. Planning writes the user's sections (goal, acceptance criteria, real-result check, out of scope, constraints, maturity, run settings, assumptions, open questions). The lead writes the technical sections (relevant files, interfaces, tasks and claims, threat model) and never edits the user's sections without the user.
- Discussion can happen anywhere (claude.ai, a local session); its last step is an agent with repo access writing the spec. For substantial projects, the other provider reads the finished spec once.

## Current state
- Repo: github.com/Timothytran109/tstack (private), synced into the claude.ai project. `main` is at PR #49 (2026-12-20). All 13 test suites passed on 2026-12-22 (Linux, full history; `test-install.sh` needs git history and fails in a depth-1 clone).
- Phase 1 done: role agents, Copilot estimator and explainer, project templates, git hooks, `install.sh`, models-check, Claude settings snippet. Lead trials T-1 to T-3 in both lead directions.
- Phase 2 done: `scripts/claude-statusline.py`, `scripts/usage.py` (confirmed against Claude `/usage` and Codex `/status` on 2026-12-08), decision card and 30% rule in `scripts/route.py`. Costs come only from the log (median of at least 3 tasks per tier and provider), so the card shows until enough tasks are logged.
- Phase 3 done: on Commit0 tinydb and marshmallow, the workflow matched a single Sonnet agent's score at about 2 to 3 times the Claude allowance and far longer. Details: `docs/phase3-results.md`, `docs/phase3-results-marshmallow.md`.
- Reliability and adaptive execution (PR 24 to 26): `scripts/plan.py` picks each task's path (direct, single builder, parallel, dependency-aware); `install.sh update` syncs templates into installed projects.
- Phase 4 done (PR 27): the Copilot estimator's size tracked time no better than human sizes (0.67 vs 0.66), its tier barely varied, and no estimate changed a plan; "likely files" was accurate (96% recall). Details: `docs/phase4-results.md`. The estimator was retired on 2026-12-14.
- Phase 5 done (PR 28): `agent-run.py`, `review-guard.py`, `telemetry.py`, `usage.py --compare`, `plan.py --archive`, time and token columns in `log.csv` and `runs.csv`. Spec: `docs/specs/phase5-reliability.md`.
- Phase 7 done (PR 29): Sonnet alone solved 4 of 6 workloads and was fastest on all; Opus-led single and parallel builder setups solved 6 of 6 at 2 to 13 times the time. The two wins needed widened scope, so Opus vs Sonnet is a confound. No review fix changed a score. Details: `docs/phase7-results.md`.
- 2026-12-11 and 2026-12-14: requirements interview with GPT, then design reviews with Claude. Decisions are in `docs/decisions.md`.
- Rules updated (PR b, 2026-12-14): `AGENTS.md` and its template (Karpathy-style rules, smallest complete change, claims rule with "Outside claim"), `zone-AGENTS.md` (Claude-unavailable choice), `LEAD.md` reorganized (208 to 130 lines) with step procedures in `procedures/`, `agent-run.py` adds Codex role instructions, `route.py` lets Opus and Astra through automatically when both windows keep more than 30%. Installed projects need `install.sh update` and a hand merge of `AGENTS.md`.
- PR (c), 2026-12-14: spec template with owners, maturity, run settings, real-result check, assumptions and open questions; agents cut from 8 to 4 (`software-engineer` renamed `builder`; data engineer and rescuer agents removed; Copilot estimator retired); `skills/` (`spec`, `probe`, `data-engineering`) installed by `install.sh global`, which also backs up retired installed agents; `agent-run.py --role rescuer` sends the rescuer section of `procedures/rescue.md`. Spec: `docs/specs/planning-agents-skills.md`. Checked 2026-12-14: `codex exec` and `claude -p` load installed skills on their own; a Claude agent needs `Skill` in its `tools`.
- PR 35 (2026-12-17): file locking works on Windows (`msvcrt`) as well as Mac and Linux.
- PR 36 to 38 (2026-12-17 and 18): playbooks; the `correct` and `playwright-cli` skills; three roles generated from `roles/`; a guarded researcher; verify mode; lint and dependency hooks; criteria coverage in `plan.py`; `check-upstream.py`. Details: `docs/roles-research-results.md`.
- PR 41 (2026-12-20): `LEAD.md` cut from 1,888 to 907 words, with `docs/lead-rules.md` listing where each rule went. Real lead runs met the comparison's pass bar after a short "Every task" list was put back. Details: `docs/lead-trim-results.md`.
- PR 43 and 44 (2026-12-20): `plan.py --archive` refuses a task with no log rows, and a builder-path task the lead did itself without a logged `override:` reason.
- PR 46 (2026-12-20): builders on both providers commit their own checkpoints; Codex gets Git deny rules and a lead profile. Details: `docs/permissions.md`, `docs/permission-parity-results.md`.
- PR 49 (2026-12-20): Playwright CLI pinned to 0.1.27, built with a Codex lead in the desktop app.
- PR 53 (2026-12-23): `plan.py --archive` also refuses unreviewed lead code, a wrong `small:` mark, and a probe with missing defect counts. Details: `docs/review-small-defects-results.md`.
- Known gap: `scripts/copilot-estimate.sh` calls `copilot --agent estimator`, which `install.sh global` now retires; reinstall `agents/retired/estimator.agent.md` by hand to use it.
- Known gap: on Windows, `scripts/test-agent-run.py` (15 of 19 tests) and one test in `scripts/test-telemetry.py` fail because the tests assume Unix: the fake `codex` and `claude` are extensionless Python scripts Windows cannot run, and the telemetry test sets `HOME`, not `USERPROFILE`. The full suite passes in WSL. Untested: whether the real runner finds `codex` and `claude` on Windows when npm installs them as `.cmd` files.
- Install path: the installed `LEAD.md` and the procedures use `~/Projects/tstack/...` on every machine. A clone kept elsewhere needs a folder link at that path (`SETUP.md`, step 3). Tested on Linux with a symlink; the Windows junction is untested.
- Codex memories were turned off for Phase 7 on the Mac; the restore command is in `docs/phase7-results.md` (unverified whether restored).
- Not tested: the full setup and test command on real Windows (only file locking was checked there), rescuer and escalation, Codex helper at high effort, Claude review via `claude -p`, installed Claude agents called from Codex, PowerShell deny rules, per-call subagent effort (needs Claude Code 2.1.292+), `--deny-tool` flags in an interactive Copilot session.
- User's access: Claude Pro with Opus 5.5 but not Fable; ChatGPT Edu with GPT-6.2 Sol and Astra (and 6.1 Terra); GitHub Copilot with 200 AI credits a month (63 used on 2026-12-11). Matt Pocock's skills plugin is installed in Claude, not yet in Codex.

## Open questions
- Should Copilot build or review, so its credits are used? Untested.
- Does the user have Perplexity? Matters only for the deferred chatroom planner.
- Startup token cost per handoff (Codex 21.5k, Copilot 17.3k for a one-word reply; method not recorded): re-measure from the log.
- The runner checks committed ranges for both providers. See the [permission parity results](permission-parity-results.md).
- Codex ships built-in `worker` and `explorer` agents; are custom builder agents needed? Unverified.
- Review gate for `/Users/timothytran/Projects`: earlier reported enabled; unverified whether disabled.
- Why did Codex start on Luna while `config.toml` said Sol? Unexplained.
- First real project: "maybe", none chosen.

## Next steps
1. **Phase 6:** use the workflow on a real project; log every task.
2. Windows PC: the rename steps and the folder link from `SETUP.md`, then the full test command once, including the Codex
   rules and lead profile.
3. One Claude researcher run with live search (needs the user's approval in chat).
4. Check that Matt Pocock's plugin is installed in Codex (the `spec` skill needs `grilling`).
5. **Later:** hook hardening (the range check cannot see every change to shared Git data);
   test Copilot as builder or reviewer; try gstack `/qa-only` once on a real web or
   API project; research more skills (only for recurring problems) and Graphify (low priority); the
   chatroom planner; Phase 7B (Sol and Sonnet alone with the scope rule on seaborn and sphinx); review
   the probe after 3 to 5 features; the deferred lead checks (critical tasks at least tier 2, no
   Haiku for critical tasks, a cross-provider review for tier 2 own-provider tasks; see the
   [lead trim spec](specs/lead-trim.md)).
6. Check the README charts on GitHub, and the T-3 "allow" rules in `~/.codex/rules/default.rules`
   (both unverified).
7. Start a usage-tracking project with a ccusage chart.

## File index
Repo `Timothytran109/tstack` (branch `main`):
- `docs/project-context.md`: this file, the central summary. Keep it short; move a section to its own file when it grows long.
- `docs/decisions.md`: every decision with its reason, newest first.
- `README.md`: how-it-works charts, layout, install commands, rules in short. Overlaps this file's Requirements; keep it short.
- `SETUP.md`: per-machine setup for a person or an agent.
- `install.sh`: installs agents globally, adds templates and hooks to a project, and updates installed projects.
- `roles/*.md`: one source per role (builder, researcher, reviewer). `scripts/gen-agents.py` writes `agents/claude/*.md` and `agents/codex/*.toml` from them. Codex model IDs come from `config/models.env`.
- `skills/`: `spec`, `probe`, `data-engineering`, `correct`, `no-prose`, `playwright-cli`, `frontend-design`, `security-and-hardening`, `create-verification-skill` (one folder each with `SKILL.md`).
- `agents/retired/`: earlier explainers, the Copilot explainer and the Copilot estimator.
- `procedures/`: step procedures the lead opens only at that step (calling agents, review, logging, rescue with the rescuer's instructions, context window).
- `templates/project/`: AGENTS.md, CLAUDE.md, `.workflow/` (LEAD, claims, tasks, handoff, log, runs), `docs/` (spec template, decisions). `templates/zone-AGENTS.md`: rules for a critical zone folder; put a `CLAUDE.md` with the line `@AGENTS.md` next to the copy.
- `hooks/pre-commit`, `hooks/pre-push`: block commits and pushes to main; enforce claims, the `AGENTS.md` lint command, and critical tasks for dependency file changes.
- `config/models.env`: Codex model IDs. `config/claude-settings-snippet.json`: pins Sonnet and deny rules (untested syntax).
- Scripts, each with a `scripts/test-*` file: `usage.py` (allowance left), `claude-statusline.py`, `route.py` (decision card), `plan.py` (execution path, briefs, archive), `agent-run.py` (runs one agent in its worktree and logs it), `review-guard.py`, `telemetry.py`, `setup-claude-settings.py`, `models-check.sh`, `copilot-estimate.sh` (kept, no longer called by the workflow), `test-hooks.sh`, `test-install.sh`.
- `project-log/`: finished tasks and old handoffs.
- `.gitattributes` keeps LF line endings; `.gitignore` ignores model snapshots, backups, `.DS_Store`.

Historical records (describe what was true when written; not updated):
- `docs/phase3-results.md`, `docs/phase3-results-marshmallow.md`, `docs/phase4-results.md`, `docs/phase7-results.md`: phase results.
- `docs/workflow-audit.md`: audit of 2026-12-08.
- `docs/specs/*.md` other than `SPEC-TEMPLATE.md`: specs of finished work.
- `benchmarks/phase7/`: Phase 7 harness, prompts, run records and reports (paths are for the user's Mac).
- `benchmarks/khal-trash/`: ready-to-run team test on the khal calendar app, with the 2026-12-25 cloud results.
- `project-log/calibration/`: Phase 4 data and `analyze.py`.
