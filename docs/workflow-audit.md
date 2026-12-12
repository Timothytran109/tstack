# Workflow audit (2026-12-08, revision 2)

> Historical record. The status table below predates the decision card, Phases 4, 5 and 7. For the current state, read [project-context.md](project-context.md).

Read-only audit. No code or config was changed. Tags: **[F]** fact (from a file, a run or a source), **[I]** inference, **[O]** opinion.

Terms: *lead* is the agent you talk to. *Builder* writes the code. *Handoff* is one agent passing a task to another process. *Token* is the unit the providers meter. *Worktree* is a second working folder for the same git repo, on its own branch.

Limits:
- I read `project-context.md` (2026-12-07), the repo on branch `claude/vigilant-fermi-vjhdyd`, and the 13 sources below, plus one paper (PACE, [arXiv 2611.17610](https://arxiv.org/pdf/2611.17610)) cited once. S1 to S6 were read by the earlier draft session; I re-checked S2 today. Papers were read as abstract or HTML summaries, not in full.
- I ran the git hooks once in a scratch repo (`/tmp`). I ran no agent, CLI or install script.
- Your trial results come from `project-context.md`. Where it says "per handoff" or "per Codex's report", I treat the claim as unverified.

## 1. What exists

| Part | What it is | Status | File |
|---|---|---|---|
| Roles | Builders (software, data), reviewer, rescuer on Claude and Codex; Copilot estimator and explainer | Builders: tested for output only (T-2 and T-3 test suites rerun in a VM). Which agent and effort ran is self-reported; T-3 used a substitute agent. Reviewer, rescuer: untested | `agents/` |
| Routing | Tiers 0 to 3, lead picks builder and effort, Sonnet-high vs Sol-high table, critical-task rule | Documented only (prose the lead must follow). T-2's lead called a task critical (lead's own record) | `templates/project/.workflow/LEAD.md` |
| Usage routing, 30% rule, decision card | Not built | Documented only | `README.md` "Not built yet" |
| Handoff | `HANDOFF.md` overwritten per task, spec template | Implemented, used in trials | `templates/project/.workflow/`, `docs/specs/` |
| Shared state | `claims.md`, `TASKS.md`, `decisions.md` | Implemented but untested beyond the hook check | `templates/project/` |
| Review | Other provider reviews, read-only report. Claude reviewer has `Bash`, so "never edits" is a prompt rule. Codex reviewer is read-only only by launch mode | Review PASS verdicts are self-reported; `claude -p` review call untested | `agents/*/reviewer.*`, `LEAD.md` |
| Escalation, approvals | Rescue after 2 failures or about 2x estimate, `ESCALATE:`, approval for Opus, Astra, real data, merge | Documented only (rescuer and escalation never run) | `LEAD.md`, `agents/*/rescuer.*` |
| Guardrails | `pre-commit` (main block, claims), `pre-push` (main block), Claude deny rules | Hooks: tested by me, see below. Deny rules: untested syntax | `hooks/`, `config/claude-settings-snippet.json` |
| Estimator | Copilot size and tier guess | One small test passed (context file); wrapper script flags untested | `agents/copilot/estimator.agent.md`, `scripts/copilot-estimate.sh` |
| Logging, evaluation | None | Not built | `README.md` |

Hook run [F]: a commit on `main` was blocked; a file outside the claim was blocked; a nested file inside `src/**` was allowed. `SKIP_CLAIMS=1` and `git commit --no-verify` both got through (expected, but the deny rule for `--no-verify` covers Claude only). A file named `src/my file.txt`, inside the claim, was wrongly **blocked**, because `for f in $(git diff ...)` splits names at spaces. That bug fails safe. `pre-push` was not run.

Startup cost [F]: `project-context.md` records 21.5k tokens for a Codex handoff and 17.3k for a Copilot handoff that returned one word. How it was measured is not recorded. The repo's own files a helper reads are about 600 tokens (file size at about 4 characters per token) [I]. So about 95% of each handoff's startup is the CLI's own system prompt and tools, which you cannot shrink [I]. My earlier draft called startup "small". That was wrong.

## 2. Sources

| # | Source | Date | Type | Coding? |
|---|---|---|---|---|
| S1 | Anthropic, [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system) | 2025-06-13 | Vendor blog | No (research). Says most coding has fewer parallel parts |
| S2 | Claude, [Building multi-agent systems: when and how](https://claude.com/blog/building-multi-agent-systems-when-and-how-to-use-them) | 2026-01-23 | Vendor blog | Partly, coding examples |
| S3 | Anthropic, [Effective harnesses for long-running agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) | 2025-11-26 | Vendor blog | Yes |
| S4 | Anthropic, [Harness design for long-running apps](https://www.anthropic.com/engineering/harness-design-long-running-apps) | 2026-03-24 | Vendor blog | Yes (app building) |
| S5 | Anthropic, [Effective context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) | 2025-09-29 | Vendor blog | General |
| S6 | Anthropic, [Building effective agents](https://www.anthropic.com/engineering/building-effective-agents) | 2024-12-19 | Vendor blog | General, coding examples |
| S7 | Cemri et al., [Why do multi-agent LLM systems fail?](https://arxiv.org/abs/2503.13657) (1,600+ traces, 7 frameworks) | 2025-03, v3 2025-10 | Preprint (NeurIPS 2025 poster per search listing) | Partly (coding, math, general) |
| S8 | Tran and Kiela, [Single agents outperform multi-agent at equal thinking tokens](https://arxiv.org/abs/2604.02460) | 2026-04 | Preprint | No (multi-hop reasoning) |
| S9 | Gloaguen et al., [Evaluating AGENTS.md](https://arxiv.org/abs/2602.11988) | 2026-02, v3 2026-09 | Preprint (ICLR 2026 listing) | Yes (SWE-bench) |
| S10 | Kim et al., [Towards a science of scaling agent systems](https://arxiv.org/abs/2512.08296) (260 configurations) | 2025-12, v3 2026-04 | Preprint | Unclear from the abstract; a later paper says it includes SWE-bench Verified |
| S11 | Xiang et al., [Cross-model LLM code review: Claude reviewing Codex or vice versa?](https://arxiv.org/pdf/2607.21656) | 2026 | Workshop paper (Agentic SE at KDD 2026) | Yes (116 LiveCodeBench problems) |
| S12 | Song, [When does a second model help? Cross-model review](https://arxiv.org/pdf/2610.01471) (900 sessions) | 2026-10 | Preprint, single author | Partly (10 of 30 artifacts are code) |
| S13 | OpenAI, [Codex subagents docs](https://learn.chatgpt.com/docs/agent-configuration/subagents) | Undated (current) | Vendor docs | Yes |

Evidence quality [O]: no peer-reviewed study tests a workflow like yours on coding. S1 to S6 and S13 are vendor advice from single teams. S11 and S12 are small and use older models (Opus 4.7, GPT-5.5, GPT-5.4).

## 3. Comparison

| Design choice | What the evidence says | Source | Fit | Confidence |
|---|---|---|---|---|
| Single agent as the baseline | Start simple; add agents only when they measurably help. Multi-agent uses about 3 to 10x the tokens of one agent. At equal reasoning tokens, one agent matched or beat multi-agent (not coding). Multi-agent gains vanish against sampled or budget-matched baselines in an audit of 9 studies (PACE, read once, not counted). Your design defaults to multi-agent and has never been compared. | S2, S6, S8 | Contradicted | Medium |
| Split by role (software, data, reviewer, rescuer) vs by context | Splitting by type of work causes "constant coordination overhead"; a planner, implementer, tester, reviewer setup spent more tokens on coordination than work. Split by context instead. A separate verifier is the exception that "consistently works well". Software vs data is a domain split (closer to context). Rescuer starts cold on a failed task. | S2, S7 | Mixed (reviewer supported; rescuer and data split not) | Medium |
| Swappable lead, lead picks builder | Routing by difficulty is a named pattern. Nothing tests a model routing work to another provider's model, or swapping leads. | S6 | No evidence | Low |
| Cross-provider review | Claude reviewing Codex code raised pass rate 71.6% to 89.7% (Codex self-review: 84.5%). Codex reviewing Claude code lowered it 91.4% to 82.8% (13 regressions). The two orders were not significantly different after correction. In S12, same-model fresh review did slightly better on code. In both, reviewers revised or scored work; yours only report. | S11, S12, S2 | Mixed: Claude reviews Codex supported; Codex reviews Claude contradicted | Low |
| Parallel worktrees, claims, interface files | Parallel work helps when parts are independent with clean interfaces. Parallel code edits "create conflicts and increase coordination overhead". Most coding has fewer parallel parts than research. Your claims hook works (tested). | S1, S2, S13 | Mixed | Medium |
| Handoff files and context size | A progress file plus git log works across sessions. Fresh context plus a handoff file helped. Human-written context files raised success about 4% and cost up to 19%; LLM-written ones lowered success and raised cost 20 to 23%. Your files are short and human-written. | S3, S4, S9 | Supported | Medium |
| Startup token cost per handoff | 17k to 22k tokens per handoff recorded, about 95% fixed CLI overhead. Each subagent "does its own model and tool work". No source gives a break-even size. | S13, S2, S5 | Contradicted for small tasks | Medium |
| Escalation rules, approval gates | Bounded retries fit Anthropic's examples. Verifiers "mark outputs as passing without thorough testing". Systems without a central verifier spread errors more. Nothing on approval fatigue for one user. | S2, S10, S6 | Mixed | Low |
| Hooks vs prompt rules | No study compares them. Agents follow context-file rules well, but rules add cost. Codex custom-agent instructions "don't create a separate read-only sandbox", so prompt-only limits are not enforced. Hooks cost no context but can be bypassed. | S9, S13 | Supported by inference | Low |
| Logging and evaluation | Start with about 20 real test cases; tune evaluators against human judgment. You log nothing yet. | S1, S4 | Contradicted (absent) | High |

## 4. Recommendations (ranked by value for effort)

**1. Log every task, and run the single-agent experiment below.**
Problem: nothing shows the design beats one agent [F]. Evidence: S1, S2, S8. Change: one row per task in `.workflow/log.csv`: task, tier, builder, reviewer, tokens per provider, minutes, retries, verdict, defects found later, your interventions. Cost: 15 minutes setup, 1 minute per task. Measure: the experiment.

**2. Keep small tasks in the lead's session.**
Problem: a handoff costs 17k to 22k tokens before any work [F], so tier 0 and small tier 1 tasks likely cost more delegated than done in place [I]. Evidence: recorded startup cost, S2, S13. Change: hand off only when the task is large, needs isolation, or the lead's allowance is low. Cost: one line in `LEAD.md`. Measure: tokens per small task, before and after, from the log.

**3. Make review asymmetric and evidence-based.**
Problem: you plan Codex to review Sonnet's work, which S11 found harmful in its setting; verdicts are self-reported. Evidence: S11, S12, S2. Change: the lead runs the full test command itself before review. Keep Claude reviewing Codex. For Claude-built non-critical work, try a fresh-context Claude review or none, and act on a Codex finding only with file:line proof or a failing test. Cost: small. Measure: defects found per review, and false findings, by direction.

**4. Fix and test the guardrails.**
Problem: the hooks are the only hard guard. They block filenames with spaces and can be bypassed [F]. `git push * main*` also matches branches like `maintenance` [I, not run]. Change: a hook test script of about 8 cases; quote filenames. Server-side branch protection needs GitHub Pro for a private repo (GitHub docs). Cost: about 1 hour. Measure: all cases pass.

**5. Shrink `LEAD.md`.**
Problem: about 115 lines of tier and tie-break rules nobody checks; the lead reads them every session. Evidence: S9 (extra rules raise cost), S4 (strip parts that are not load-bearing). Change: keep the critical-task rule, approvals and one default; replace the rest with "hard: high effort; hardest: ask me". Cost: saves tokens. Measure: routing corrections you make, per 20 tasks.

**Remove or simplify** [O]: fold `data-engineer` into the builder with data rules in the spec; drop Haiku tier 0 and the Sonnet-high vs Sol-high table; park the Copilot estimator and explainer until the log shows they change decisions (each costs 17k tokens per call); consider Codex's built-in `worker` instead of custom Codex builders (S13); delete `agents/retired/`.

**Keep**: claims plus hooks, the critical-task definition, human approval for merges and the expensive models, short human-written `AGENTS.md` (S9), overwritten `HANDOFF.md` with fresh context (S3), Claude reviewing Codex work (S11), the one-rescue limit, read-only launch for Codex reviewers (S13), and your "Unverified" lists.

## 5. Experiment: your workflow vs one well-prompted agent

- **Tasks:** 12 to 20 real backlog tasks: about 6 small, 6 medium (3 or more files), 3 or 4 critical. Same base commit, separate worktrees. Write held-out tests (tests the agents never see) before running.
- **Arm A:** your workflow as written. **Arm B:** one agent (Sonnet or Sol, your normal pick), same spec and `AGENTS.md`, told to run the full tests and self-check against the spec. **Arm C (optional, 6 tasks):** arm A with a same-provider fresh-context reviewer.
- **Order:** alternate which arm runs first.
- **Metrics:** held-out tests passed; defects found in a blind review of both diffs (hide the arm); tokens per provider (ccusage and Codex logs); wall-clock minutes; your interventions (each approval, correction or restart); "safe to merge" yes or no.
- **Caveat:** one person and few tasks, so read results as descriptive, not statistical.
- **Drop rules (thresholds are my choice; fix them before you start):**
  - B passes as many held-out tests as A with no more defects, and A costs over 1.5x the tokens or interventions: drop multi-agent for non-critical work.
  - Review finds nothing that B's tests or self-check missed on non-critical tasks: drop review there; keep it for critical work.
  - Arm C's reviewer finds what the cross-provider reviewer finds: drop the `claude -p` review bridge.
  - The rescuer runs fewer than 3 times in 20 tasks: fold it into "lead retries once at higher effort".
  - Over half of arm A's tokens go to lead, handoffs and review rather than building: simplify further.
