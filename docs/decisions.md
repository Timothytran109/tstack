# Decisions (why, not what; one short entry each)

Newest first. "(superseded)" marks an entry a later one replaced. The current requirements are in [`project-context.md`](project-context.md).

## 2026-12-29: a team setting in the spec
- The spec's run settings have a `Team` line with five choices, from the lead alone to parallel builders with a reviewer each. The default is `lead decides`. tplan lists the choices.
- Why: the user wants to pick the team when planning. Required reviews stay on for every choice, so a small team cannot lower the quality of risky work. The scripts do not check the setting; the lead follows it.

## 2026-12-28: Sonnet reviews ordinary work in Full Self-Coding
- Sonnet high now reviews ordinary Sol builds, with Opus medium as the backup. Opus medium still reviews critical ones, with no backup. This replaces decision 6 in [the spec](specs/full-self-coding.md) for Sol builds.
- Why: the user prefers it, and an Opus lead already uses the Claude allowance. High is the reviewer role's default effort. Sonnet and Opus were not compared as reviewers.

## 2026-12-28: a guard for the Claude builder
- Sol's review of PR 61 found that only the builder's instructions kept it out of the main checkout. A live test confirmed it: a builder started with the Agent tool edited a file there.
- `scripts/builder-guard.py` now runs before each builder edit and command, from the `hooks` entry in the agent file. Claude Code runs that entry for the installed agent in `~/.claude/agents`, but skips it for a project's own copy until the user trusts that folder. `isolation: worktree` stays off, because it blocks the lead's worktree. `onFailure: block` needs Claude Code 2.1.295 or later; before that, a guard that cannot start lets the call through.
- The guard does not read a whole shell command. Direct Agent starts stay allowed, because the guard covers them.

## 2026-12-28: fixes from the Mac khal test
- The Claude builder no longer sets `isolation: worktree`. The lead already makes a worktree per task, and the setting gave the builder a second one and blocked edits in the lead's. The lead now always gives the path, and the builder checks the folder and branch before editing.
- Builder `maxTurns` is 80, was 40: a builder hit the limit in the middle of a normal task.
- The review guard's verify step runs right after the reviewer, before any fix. Later it cannot tell a reviewer's change from a fix.
- khal's three macOS date-format failures are skipped by exact name in the test file, on macOS only. `--deselect` matches prefixes and had dropped a fourth, passing test.

## 2026-12-28: folder rules, no app map, no Graphify
- Folder rules added. In a small test on beets, helpers followed a folder's rule in 0 of 2 jobs before and 2 of 2 after. Codex was not tested.
- No app map by default: no measurable benefit in 3 Claude-only cloud tests. Revisit if sessions in a large or private project get lost.
- No Graphify: independent tests show little or no saving.

## 2026-12-23: Full Self-Coding

- Keep the switch in the project's root `AGENTS.md` so a fresh clone gets the same choice. Start with `Full Self-Coding: off` so each project opts in.
- Start websites with HTML, CSS and JavaScript. A simple site can save data in the browser with no build service, account or database service. Add Supabase for sign-in or shared data so the app can keep the same pages and use managed sign-in and storage.
- Start phone apps with Expo so one project can serve Android and iOS.

## 2026-12-23: build skills
- Three more copied skills: `frontend-design`, `security-and-hardening`, `create-verification-skill`. This is a trial that goes past the 2026-12-14 rule (add a skill only for a recurring problem), Tim's choice: they cover UI, security and app checks, which no skill here covered. None has strong test evidence, so the spec has a comparison with and without each one; one that does not help is removed.
- Playbooks name up to three skills per task. SkillsBench (arXiv 2602.12670) found small, focused sets work better than large ones, and agents pick badly from large collections (arXiv 2604.04323).
- No simplifying skill. The reviewer flags duplicated code, unused code and empty layers, and the builder fixes them once. The review already runs in a fresh session, and refactoring by a model can break edge cases (arXiv 2602.21833), so the tests run again. `ce-simplify-code` was rejected because it starts its own agents.
- Skills for one tool (Expo, dbt, Airflow, a host) stay in the project that uses it. `api-and-interface-design` and `shipping-and-launch` were not added: most personal apps have no public API, and the launch checklist assumes a team.
- `create-verification-skill` writes to the project's `skills/` folder, not to `.claude/skills` or `.agents/skills`, so both providers follow one copy. The lead follows the skill itself, because it must start the app and a Claude builder may run only the tests and a few Git commands.
- After the Codex review of PR #55: agents report an exposed secret and never rotate it. `security-and-hardening` is changed to say so, because it is also installed for sessions without the builder role; an untouched original in `upstream/`, which is not installed, keeps the update check working. Its API response example now names the public fields. Task reviews always use `agent-run.py`, because `/codex:review` does not get the reviewer instructions.
- Spec: [build-skills.md](specs/build-skills.md).

## 2026-12-23: review lead code, small changes, defect counts
- The lead's own code gets an independent review, and `plan.py --archive` refuses the task without a verdict. Reviews of 7 lead tasks had 3 FAILs, and the 12 tasks the lead did itself since 2026-12-14 had none. Small sample. A check, because leads skipped steps that were only written down. Markdown-only tasks are exempt, even when agents follow the file as instructions.
- If the reviewing provider is unavailable, a non-critical task gets a fresh session of the same provider, named in the verdict. Waiting would stall the work, and no review at all is worse. For a critical task the user chooses, now also when Sol is missing as builder.
- Small changes (tier 0, text or a version number, one or two files) skip the spec, review and probe. The Playwright version update took 3 tasks, a spec, a probe and 147 changed lines. `plan.py` checks the tier, critical flag and claim. Whether logic changed stays the lead's judgment.
- `defects_later` is filled in after each probe and each later bug, so the log can show whether the workflow improves quality. The probe is found by its `What` cell and task numbers, which needs no new column. Old rows stay blank: guessed values would hide that nobody checked.
- Spec: [review-small-defects.md](specs/review-small-defects.md). Results: [review-small-defects-results.md](review-small-defects-results.md).

## 2026-12-22: install path
- A clone kept outside `~/Projects/tstack` gets a folder link at that path (`SETUP.md`, step 3). Writing the real path into `LEAD.md` at install time was rejected: projects commit `LEAD.md`, so one machine's path would break the others, and `install.sh update` would see each copy as edited. An environment variable would lengthen every command and break the Markdown links.

## 2026-12-20: permission parity

- The [Mac spike](permission-parity-results.md) showed that a Codex builder can commit with just the two Git write roots added to the workspace sandbox. Builders on both providers now commit tested checkpoints. Lead-only commits would lose checkpoints. A Git wrapper for the lead would leave builders unable to commit and would duplicate approval handling.
- This replaces the earlier lead-only commit guidance. Auto-review handles eligible lead approvals. It retains the sandbox. Codex Git rules cover common prefixes. An opt-in lead profile adds environment file restrictions without replacing an existing sandbox configuration.
- The runner checks the committed range from the lead checkout after builds and rescues. Shared Git metadata remains writable, so the range check cannot isolate hostile builders. See [permission limits](permissions.md).
- Keep global installation conservative. A different existing tstack policy stops installation for manual reconciliation. A backup and automatic replacement could silently remove a local restriction.
- The two critical builds ran under the previous runner, so the lead committed those changes. The smoke project tested the new checkpoint flow. The installer verifier could only verify the installer branch. The runner had its own verifier, and the lead ran the combined suite.

## 2026-12-20: visible path override
- The lead can handle a builder-path task directly if it records `override: <reason>` in `path_reason`. The archive check uses the planned path so the decision stays visible in the log. Handoffs name the PR as "open for review" and omit merge status because it can change after the handoff is written.

## 2026-12-18: rename to tstack
- 2026-12-18: The repo and its folder are renamed `tstack` (from `Multiagent-workflow`), Tim's choice. Live files point to `~/Projects/tstack`; old reports, logs, specs and the Phase 7 harness keep the old name as history.

## 2026-12-18: criteria coverage, bug section, researcher effort, upstream check
- 2026-12-18: `plan.py` names acceptance criteria that no task's `Done when` cell cites (open or finished tasks of the same spec), in the plan and as a `missing` line in `--brief`. A check instead of a `LEAD.md` rule: the lead already fixes `missing` lines before handoff, so no new instruction. Inspired by Spec Kit's `/analyze`.
- 2026-12-18: Spec template gains an optional `Bug` section (current, expected, unchanged), from Kiro's bugfix specs. Its guidance sits in an HTML comment, so an unfilled section stays out of the brief; the bug-fix playbook points to it. EARS-style criteria were not adopted: more spec-skill instructions for a modest gain.
- 2026-12-18: Researcher effort is low by default (the smoke test's notes at low were complete and correct); the lead raises it to medium for comparisons or unclear questions. Researchers prefer official English docs for the installed version (the cached index returned translated pages).
- 2026-12-18: `scripts/check-upstream.py` reports when a copied skill's upstream changed, from a `- Check:` line in its `UPSTREAM.md`. It never updates anything: copies stay pinned until a reviewed PR.

## 2026-12-17: roles, researcher, guards and hooks
- 2026-12-17: Agent files are generated from `roles/<role>.md` by `scripts/gen-agents.py`, with `[claude]` and `[codex]` line markers for text that differs between tools. One source per role; a test fails when a committed agent file drifts from it.
- 2026-12-17: The researcher writes only under `docs/research/` and runs no commands. Codex researcher runs use cached search by default; Claude has no cached search, so a Claude researcher run needs `--live`, which the lead uses only after the user approves in chat. Every other Codex role runs with web search disabled. The guard after a researcher run rejects any change outside `docs/research/`, the same snapshot approach as the review guard.
- 2026-12-17: The verifier is the builder agent with verify instructions first, run inside the review guard. No new agent file: a fourth role would duplicate the builder's permissions.
- 2026-12-17: The pre-commit hook reads `AGENTS.md` from the index, so lint and `deps:` match what is being committed. A `<placeholder>` lint value skips lint with a warning, so a fresh install can still make its first commit (lead's choice; the spec covered only a command and `none`).
- 2026-12-17: A dependency file change passes only on `feat/<task-id>` when that task's row in `.workflow/TASKS.md` at `HEAD` is critical. `HEAD`, not the index, so a builder cannot mark its own task critical in the same commit. Merge commits pass, which leaves a forged merge (`git merge --no-commit` plus a staged dependency file) as a residual risk; the lead's merge review is the control.
- 2026-12-18: Probe pass (Claude Sonnet high) found 3 defects. Fixed: the hook's lint step treated an environment prefix (`CI=1 ruff`) as the tool name; the generator wrote role text into a TOML basic string unescaped, so Codex agent files now use literal strings (`'''`) and the generator refuses a body containing `'''`. Accepted on the lead's recommendation (Tim asked for it and has not objected): the researcher guard ignores git-ignored files, like the review guard. Ignored files cannot enter a commit, the Codex sandbox keeps writes in the worktree, a Claude researcher has no shell, and checking ignored files would hash folders such as `.venv` on every run.
- 2026-12-17: The lead fixed a pre-existing test failure in T-30's claim: `errno.EDEADLOCK` does not exist in macOS Python 3.9, so `test-telemetry.py` failed on the Mac and the test command could never pass there.

## 2026-12-17: Windows file locking
- 2026-12-17: `agent-run.py` and `telemetry.py` imported `fcntl`, which Windows Python lacks, so neither could start on Windows. A shared `telemetry.exclusive_lock` now uses `fcntl.flock` on Mac and Linux and `msvcrt.locking` on Windows. No package was added: the scripts use only the standard library, and `filelock` or a copied single file would add setup for two lock sites. The Windows version locks one imaginary byte far past the end of the file (a locked range blocks other programs from reading it) and retries, because `msvcrt.locking` gives up after about 10 seconds. Checked on Windows with Python 3.12.10: a second process waited 13 seconds and then got the lock, and the file stayed readable while locked.

## 2026-12-14: fixes after PR (c)
- 2026-12-14: Claude builders and rescuers run through `agent-run.py` may run only the project's test command: each part of the `Commands: test` line in `AGENTS.md`, with any arguments. They could not run tests at all, which also broke the probe pass on the Claude side. Narrower than allowing all shell commands, which would make Claude builders less restricted than sandboxed Codex builders. (User's choice.) The runner tells them not to commit; the lead commits, as for Codex.
- 2026-12-14: The lead asks the user to run `/spec` instead of starting it. The skill is user-only (`disable-model-invocation`), and Claude Code blocks a model call to it unless the user's message names it.
- 2026-12-14: `spec` checks for `grilling` only when it is about to interview, so small tasks work without the plugin.
- 2026-12-14: `plan.py` refuses a task ID already in `project-log/tasks.md`; T-25 had been reused.

## 2026-12-14: planning, agents and skills (PR c)
- 2026-12-14: The planning skill is named `spec`, not `plan`. A Claude Code user skill named `plan` replaces the built-in `/plan` (plan mode), and Codex bundles its own `plan` skill, so both would show. `spec` also names what it writes. (User's choice.)
- 2026-12-14: The builder agent is renamed from `software-engineer` to `builder`, matching `--role builder` now that one builder serves all task kinds. `install.sh global` backs up the retired installed agents. (User's choice.)
- 2026-12-14: No `--skill` option in `agent-run.py`: `codex exec` and `claude -p` load installed skills on their own when the prompt asks for one (checked in a scratch repo). A Claude agent with a `tools` list needs `Skill` in it, so the builder gets it; the reviewer does not.
- 2026-12-14: The rescuer's own instructions are a section of `procedures/rescue.md`, and `agent-run.py --role rescuer` sends only that section with the builder agent. One copy of the text, and the rescuer never sees the lead's steps. (User's choice.)
- 2026-12-14: Codex user skills install into `~/.agents/skills`, the folder the current Codex docs name; Claude skills into `~/.claude/skills`. Both are symlinks to the repo, copies on Windows, like agent files.

## 2026-12-14: rules update (PR b)
- 2026-12-14: Step procedures live in `procedures/` of the workflow repo, not in project templates. `install.sh update` copies a new template file once and never refreshes it, while the lead already reads scripts from the workflow repo, so procedures stay current with every pull.
- 2026-12-14: A single builder that needs an unclaimed file outside the critical zones edits it and lists it under "Outside claim"; the lead extends the claim before committing. The hook (a critical zone) is unchanged and still blocks unclaimed files, so enforcement stays real.
- 2026-12-14: `route.py` routes Opus and Astra automatically when both windows keep more than 30% after the estimated cost; a low or unavailable weekly reading or cost shows the card. Implements the 2026-12-11 model rule, which `route.py` still treated as "always ask".

## 2026-12-14: design review (Claude, with a `grilling` interview)
- 2026-12-14: Specs name models optionally; named models are binding, otherwise the engineer chooses. Keeps the 2026-12-11 default and lets the user take control on a project, for example to save Claude allowance.
- 2026-12-14: The planning interview runs in rounds (numbered questions, each with a recommended answer). The user can accept recommendations in bulk, so it takes fewer turns than one question at a time.
- 2026-12-14: Claims are enforced only when tasks run in parallel; a single agent may edit other files that correctness needs and says why. The hard stop blocked fixes the task needed (requirement 13); critical-zone files stay protected.
- 2026-12-14: The lead never calls the Copilot explainer; it explains things itself, and the user opens Copilot directly for codebase questions. The lead already holds the context, and a direct session keeps follow-up questions and costs no Claude tokens.
- 2026-12-14: One shared spec per feature in the project's repo: planning writes the user's sections, the lead writes the technical sections and never edits the user's without them. The planner knows the intent, the lead knows the code, and git shows any change.
- 2026-12-14: The chatroom planner (Opus, Astra, maybe Perplexity) waits. It is a project of its own, and AI-to-AI debate has not been shown to beat one cross-provider read of the spec.
- 2026-12-14: Agents only where isolation or permissions differ: one builder and one read-only reviewer per provider. The data engineer becomes a skill and the rescuer a procedure file. Follows "build skills, not agents" (Anthropic, Barry Zhang and Mahesh Murag) while keeping worktree isolation and a reviewer that cannot edit.
- 2026-12-14: Rescue is a procedure file, not a skill. The same instructions in two places would drift.
- 2026-12-14: Matt Pocock's other skills stay installed and available on demand; the workflow rules win any conflict. None run unless called.
- 2026-12-14: Our own skills live in the workflow repo and `install.sh` installs them into Claude Code and Codex. A Codex lead needs `/plan` too.
- 2026-12-14: Matt Pocock's plugin is installed in Codex as well (the user's choice over a pinned copy of `grilling`). `/plan` checks that `grilling` exists and stops with a clear message if not, so a rename fails loudly.
- 2026-12-14: `agent-run.py` adds the role instructions to Codex builder and reviewer runs. `codex exec` does not load Codex agent files, so a Sol reviewer otherwise ran without its rules; a script is reliable where a reminder in `LEAD.md` is not.
- 2026-12-14: `LEAD.md` keeps the routing rules; step procedures move into files the lead opens only when it reaches that step. Superpowers and pstack organize the same kind of work this way. No fixed line target: cross-provider routing needs its rules.
- 2026-12-14: The Copilot estimator and its first-pass review are retired from the workflow; the script stays. In Phase 4 no estimate changed a plan, and file-finding would save the lead only a small, hard-to-measure share of its tokens.
- 2026-12-14: Every spec names at least one check of the real result, and the lead pastes its output; passing tests alone is not done. Scaled by maturity. Tests can pass while the real result is wrong.
- 2026-12-14: A probe pass per feature: the other provider tries to break the integrated result and writes failing tests only. Off for prototypes; reviewed after 3 to 5 features against `defects_later`. Finds bugs nobody predicted, across data, software and applications, with no new install. gstack `/qa-only` is to be tried once on a real web or API project first.
- 2026-12-14: Karpathy-style coding rules plus "smallest complete change" go in `AGENTS.md`. Phase 7's Sonnet failures came from stopping at the given interface, so the rule says complete, not just small.
- 2026-12-14: pstack's verification habits are adopted: reproduce first, "inconclusive" is not a pass, skipped steps are written down. poteto-mode itself is not, because it is a second orchestrator.
- 2026-12-14: No multi-reviewer panel for now. gstack's own preregistered test found the panel did not beat two plain reads plus a second-model reviewer, which is close to the existing cross-provider review.
- 2026-12-14: Add a skill only for a recurring problem that no current skill or rule covers; app-specific skills go in that project. Many skills raise the chance of picking the wrong one.
- 2026-12-14: The changes ship as three PRs: (a) records, (b) rules, (c) planning, agents and skills. (a) and (b) by a single agent; (c) through the workflow because `install.sh` is a critical zone, and it tests the new rules.

## 2026-12-11: requirements interview (GPT) and review (Claude)
- 2026-12-11: The goal is quality first, replacing token efficiency first. Spend more allowance only for a meaningful quality gain; if quality cannot be met, pause and say so. From the user's interview with GPT.
- 2026-12-11: Per-project settings are reduced to maturity, check-in level, pace and learning; the rest are inferred. Eighteen independent settings would turn every interview into a form.
- 2026-12-11: Every task gets baseline verification by the lead; independent review is added for critical zones, production maturity, weak tests, uncertain tasks and retries. No separate validator agent. Reviews found real defects on harder tasks and almost none on easy ones (Phases 3 and 7).
- 2026-12-11: If Claude is unavailable for a critical review, the user chooses between a Codex review and waiting. Replaces "the merge waits". (Widened 2026-12-23 to a missing Sol builder.)
- 2026-12-11: The engineer chooses Opus or Astra with a one-line reason the user can override; approval is needed when under 30% is left in either window, weekly included. Replaces approval every time, and makes a low weekly reading more than a warning for these two models.
- 2026-12-11: Planning is an on-demand skill whose output is the extended spec template, not a separate planner agent. A skill keeps the conversation context and needs no handoff.
- 2026-12-11: Copilot allowance is 200 AI credits a month (63 used on 2026-12-11); measure a build's cost before giving Copilot a bigger role.
- 2026-12-11: Operational permissions: local work and commits are autonomous; merging to main, production deployment, destructive operations and extra spending need approval; pushing and development deployment are configurable.

## Before 2026-12-11 (moved from `project-context.md`; dates not recorded per entry)
- Lead picks the builder (replaces "Codex builds all non-critical work"). The lead can judge complexity and context. Tie-break to Sol because Claude's allowance is scarcest.
- Tier ladder: tier 0 Sol low / Haiku for mechanical work; tier 1 (default) Sol medium / Sonnet medium; tier 2 Sol high (xhigh if causes interact) / Sonnet high; tier 3 Astra / Opus medium. Raise effort before switching model on the OpenAI side; on the Claude side go to Opus medium instead of pushing Sonnet to xhigh or max. (Tier 3 approval superseded 2026-12-11.)
- Hybrid routing: hard rules first; Copilot labels can only raise the tier; usage then filters options. (Copilot labels superseded 2026-12-14.)
- The lead may choose Sonnet high or Sol high itself: Sol high for a clear spec or when Claude is tight, Sonnet high to trace existing code or run many command-line steps. Evidence is weak; revisit with own tasks.
- The lead commits for Codex: its sandbox protects `.git`, including a worktree's Git folder. Widening `writable_roots` would let Codex alter hooks or move `main`.
- Reviewers never commit.
- The lead picks builder effort per task; Codex builder files set no effort, because a file value would override the lead's request.
- GPT-6 Luna is dropped: not in the user's Codex plan.
- No rule requiring approval before building critical tasks (user declined).
- Coordination files live in `.workflow/`, not `.agents/`, because Codex's default sandbox keeps `.agents` and `.git` read-only.
- Write the role prompts ourselves as short prompts. Public libraries are mostly generic, give reviewers write access, and add context to every session. (Refined 2026-12-14: individual external skills may be adopted.)
- Enforce rules in git hooks, not prompts. Prompts are not guarantees, and one hook covers every agent.
- Codex reviewers are read-only by how Codex is launched, because `sandbox_mode` in a Codex agent file does not override the parent session.
- The Codex plugin cannot target a named Codex custom agent, so role instructions must be in the task text. (Automated in `agent-run.py`, 2026-12-14.)
- Keep the Codex plugin's review gate off: OpenAI's README warns it can drain usage.
- Pin Claude Code's default model to Sonnet: Pro defaults to Opus 5.5.
- Codex model IDs live in `config/models.env` and are written at install time; Claude agents use aliases. Pin full model names during a project so log comparisons stay valid.
- Free tools: ccusage, git hooks (gitleaks and Semgrep later), each CLI's guardrails, Worktrunk (optional), Playwright CLI and Stripe CLI only when needed. Skipped: Context7 (security flaw) and the plugin's review gate.
- Commit the project install on main before creating worktrees: hooks run in a worktree only if `.githooks` is committed.
- File handling: `project-context.md` is read first; every fact lives in one file; new `.md` files are named by topic and listed in the file index; stale or overlapping files are merged or deleted. The user's standing instruction; keeps token use low.
- The lead keeps small tasks (not critical, tier 0 or 1, one or two files) unless the user asks it to delegate or its allowance is low. Each handoff has a large fixed startup cost.
- The lead runs the full tests before review and confirms each finding at file and line, or with a failing test, before acting.
- The push deny rule also matches branches like `maintenance`; left as is because it errs on the safe side.
- Plan in the claude.ai project, build in a local Claude Code session. (Refined 2026-12-14: discussion can happen anywhere; the spec is written into the repo.)
- Copilot usage is not read by a script: `/usage` shows it, and the SDK route would add a dependency.
- Log what each task costs before trusting the decision card; gather at least 3 tasks per tier and provider.
- Build in phases: 1 basics, 2 usage readers and card, 3 first comparisons, 4 Copilot calibration, 5 reliability, 6 real-project evaluation, 7 controlled benchmark.
- Codex builds and reviews go through `scripts/agent-run.py`, not `/codex:rescue`: the plugin's forwarder ran Codex in the lead's checkout instead of the task worktree.
- The Claude reviewer has only Read, Grep and Glob, and `review-guard.py` checks the worktree before and after each review: a prompt rule alone did not stop edits.
- Do not expand the Copilot calibration set until builder tokens are recorded and real tasks are used (Phase 4).
- 2026-12-17: Playbooks: a short routing table in `LEAD.md` points to one playbook per kind of request in `procedures/playbooks/` (feature, bug fix, data change, investigation), opened only when matched. Steps are added to the normal flow; none are replaced. pstack's `poteto-mode` playbooks were used as models, not installed.
- 2026-12-17: Copied two external skills, each with its license and `UPSTREAM.md`: pstack `correct` (user-invoked only, in both tools) and Microsoft's `playwright-cli` 0.1.26. Skipped pstack `arena`, `swarm` and `interrogate`: they start their own agents outside `route.py`, worktrees, claims and `agent-run.py`. `interrogate` stays a candidate for a production-only review panel.
- 2026-12-17: Search before assuming: one line in `AGENTS.md` (reuse what exists; check an API's installed source or docs, or report the assumption), and the playbooks name Matt Pocock's `research` skill for outside questions. Context7 stays skipped (earlier security decision), pending a re-check.
- 2026-12-18: LEAD.md trim (spec `docs/specs/lead-trim.md`): `LEAD.md` went from 1,888 to 818 words and `AGENTS.md` from 496 to 469. Rules that code enforces with a what-to-do error were cut to pointers: `plan.py` refuses a `feat/` branch, `agent-run.py` refuses a worktree outside the project's parent folder and a builder brief with a `missing` line. Step detail moved to `calling-agents.md`, `review.md`, `logging.md` and the feature playbook. `docs/lead-rules.md` lists where each old rule went, and `test-lead-rules.py` checks its names, the two `LEAD.md` copies and the procedure anchors. The "fix any `missing` line" sentence stays in `calling-agents.md` because a Claude Agent-tool builder or a Codex lead's own builder skips `agent-run.py`.
- 2026-12-18: A brief's `missing` line is one of `plan.py`'s exact markers, not any line with the word: the spec itself says "missing" in its criteria, and a substring match refused its own brief. Lead deviation, technical part of the spec.
- 2026-12-18: T-36 and T-38 review fix rounds were checked by the lead against the confirmed findings (diff, full tests, `--check-range`) instead of a second Claude review, to save Claude's 5-hour window; both first reviews were PASS-WITH-NOTES with no high findings.
- 2026-12-19: Tim chose to put a 4-line "Every task" list back into `LEAD.md` after the first comparison missed its pass bar (one run skipped `plan.py`, used a `feat/` branch, and skipped logging and archiving). 2026-12-20: its item 4 now names tasks the lead did itself, because two reruns skipped log rows for direct tasks. The comparison then met the bar. `LEAD.md` is 907 words.
- 2026-12-20: The probe found that reading the brief's text cannot tell `plan.py`'s `missing` markers from spec prose. `plan.py --brief <task-id> --check` now computes the missing fields from its inputs, and `agent-run.py` uses it. A `<TEST_CMD>` placeholder now counts as missing. Open, low: an uncaught exception in `plan.py` also exits 1, so `agent-run.py` would show "builder brief is incomplete:" with no lines.
- 2026-12-20: Logging was the step leads skipped most often in the `LEAD.md` trim comparison. `plan.py --archive` now refuses a task without a row in `.workflow/log.csv` or a lead row in `.workflow/runs.csv`. Rows with `unavailable` for all figures count. There is no flag to skip the check. Already archived tasks still report `already archived; nothing changed`.
