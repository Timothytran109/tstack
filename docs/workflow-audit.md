# Workflow audit (2026-12-08)

Read-only audit. No code or config was changed. Labels: **[F]** fact (from a file or source), **[I]** inference, **[O]** opinion.

Limits you should know:
- `project-context.md` was not found anywhere on this machine, so I did not read it.
- arxiv.org and developers.openai.com could not be opened from this session. Sources S7 to S12 rest on search result summaries, not on the papers or pages. Treat them as leads to check.
- I did not run any hook, script or agent. "Untested" below means: no test file in the repo and no run record I can trust.

## 1. What exists

Status key: **U** implemented but untested, **D** documented only, **N** not built. Nothing earns "tested" under your rule: the only run records (SETUP.md "run on one Mac 2026-12-07", the `claude -p` build call "worked once", the Copilot explainer "tried once") are the repo's own notes, and the build call used a substitute agent, not the installed one. [F]

| Part | What it is | Status | File |
|---|---|---|---|
| Roles | Builder (software, data), reviewer, rescuer on Claude and Codex; Copilot estimator and explainer | U | `agents/` |
| Routing | Tiers 0 to 3, lead picks builder and effort, Sol vs Sonnet table, critical-task rule | D (prose the lead model must follow) | `templates/project/.workflow/LEAD.md` |
| Usage routing, 30% rule | Not built | N | `README.md` |
| Handoff | `HANDOFF.md` overwritten per task, Task Report format, spec template | U | `templates/project/` |
| Shared state | `claims.md`, `TASKS.md`, `docs/specs/`, `decisions.md` | U | `templates/project/` |
| Review | Reviewer from the other provider. Claude reviewer has `Bash`, so "never edits" is an instruction only. Codex reviewer is read-only only if launched that way | D | `agents/*/reviewer.*` |
| Escalation | Rescue after 2 failures or about 2x estimate, `ESCALATE:` text, approval for Opus, Astra, real data, merge | D | `LEAD.md`, rescuer files |
| Guardrails | `pre-commit` (main block, claims check), `pre-push`, Claude deny rules | U (PowerShell rules unverified) | `hooks/`, `config/` |
| Bridges | Claude to Codex plugin (cannot target a named agent); Codex to Claude with `claude -p` (review call untested) | U | `LEAD.md` |
| Estimator | Copilot size and tier guess | U (script header says untested) | `scripts/copilot-estimate.sh` |
| Logging, evaluation | None | N | `README.md` "Not built yet" |

Startup token cost, from file sizes at about 4 characters per token. [I] A lead reads `LEAD.md` (6,858 bytes), `AGENTS.md` (1,397) and state files (about 700): roughly 2,200 tokens. A helper reads `AGENTS.md` plus its role file: roughly 600. This is small. The unmeasured cost is the traffic between agents, not the startup.

## 2. Sources (12)

| # | Source | Date | Type | Coding? | Opened? |
|---|---|---|---|---|---|
| S1 | Anthropic, multi-agent research system | 13 Jun 2025 | Vendor blog | No (research). Has one coding caveat | Yes |
| S2 | Claude blog, building multi-agent systems: when and how | 23 Jan 2026 | Vendor blog | Partly, coding examples | Yes |
| S3 | Anthropic, effective harnesses for long-running agents | 26 Nov 2025 | Vendor blog | Yes | Yes |
| S4 | Anthropic, harness design for long-running apps | 24 Mar 2026 | Vendor blog | Yes (building apps) | Yes |
| S5 | Anthropic, effective context engineering | 29 Sep 2025 | Vendor blog | General | Yes |
| S6 | Anthropic, Building Effective Agents | 19 Dec 2024 | Vendor blog (page notes tooling has changed) | General, coding examples | Yes |
| S7 | Cemri et al., Why Do Multi-Agent LLM Systems Fail? (arXiv 2503.13657, v3 Oct 2025) | 2025 | Preprint, listed as NeurIPS 2025 poster | Unknown from what I saw | No, search summary only |
| S8 | Tran and Kiela, single agents vs multi-agent at equal thinking tokens (arXiv 2604.02460) | 2 Apr 2026 | Preprint | No (multi-hop reasoning) | No, search summary only |
| S9 | Gloaguen et al., Evaluating AGENTS.md (arXiv 2602.11988) | 12 Feb 2026 | Preprint, listed at ICLR 2026 | Yes | No, search summary only |
| S10 | Panickssery et al., LLM evaluators favor their own generations (arXiv 2404.13076) | 2024 | Peer reviewed (NeurIPS 2024 oral) | No (summarization) | No, search summary only |
| S11 | Roytburg et al., Are LLM Evaluators Really Narcissists? (arXiv 2601.22548) | 2026 | Preprint | No | No, search summary only |
| S12 | OpenAI Codex docs: subagents, best practices | Undated in results | Vendor docs | Yes | No, search summary only |

## 3. Comparison

| Design choice | What the evidence says | Source | Fit | Confidence |
|---|---|---|---|---|
| Single agent as baseline | Start with the simplest approach. Teams built elaborate multi-agent systems, then found better prompting on one agent matched them. Multi-agent used about 3 to 10x the tokens of single agent. At equal thinking tokens a single agent matched or beat multi-agent on multi-hop reasoning (not coding). Your repo has no single-agent arm. | S2, S6, S8 | Contradicted (default is multi, never compared) | Medium |
| Split by role vs by context | Splitting coding by problem type (write, test, review) is "often counterproductive" because each handoff loses context. Splitting by context is "usually effective". A planner, implementer, tester, reviewer test spent more tokens on coordination than on work. MAST found role and orchestration fixes were not enough. Your software vs data split is by domain (fine). Reviewer and rescuer are role splits. | S2, S7 | Mixed | Medium |
| Swappable lead, lead picks builder | Routing easy work to cheaper models is a named pattern, and Anthropic put effort rules in prompts. Early failure: spawning 50 subagents for a simple query. I found no evidence on swapping leads mid-project or on how well a model routes itself. | S6, S1 | Mixed (routing yes, swapping no evidence) | Low |
| Cross-provider review | A separate evaluator is a "strong lever" but still lenient, and needed tuning. Self-preference is real in summarization. A later paper says a judge's own errors confound it. No study I found compares cross-provider with same-provider review for code. | S4, S10, S11 | Mixed (separate reviewer supported, cross-provider no evidence) | Low |
| Parallel worktrees, claims, interface files | Good boundaries are separate components with clean interfaces. Bad ones are tight coupling and shared state. Most coding has fewer parallel tasks than research. Parallel runs often take longer overall. Your spec template has an "Interfaces and contracts" section and claims are by folder. Your flow chart runs one task at a time. | S1, S2 | Mixed | Medium |
| Handoff files and context size | Progress file plus git log plus a feature list works for coding across sessions. Notes suit work with clear milestones. A fresh context with a handoff helped weaker models, and a reset adds cost. Human-written context files slightly helped, LLM-written ones hurt. Yours are human-written and short. | S3, S4, S5, S9 | Supported | Medium |
| Startup token cost per handoff | No source gives a number. Advice is the smallest set of high-signal tokens. Context files raised cost by over 20% in S9 (repo files, not lead rules). Your measured startup is about 2,200 tokens (lead) and 600 (helper). | S5, S9 | Supported (small), but total traffic unmeasured | Medium |
| Escalation rules, approval gates | Bounded retries match Anthropic's verifier example (3 attempts). Verifiers declare victory early after one or two tests. Human review stays crucial. I found nothing on approval fatigue. | S2, S6 | Mixed (retries yes, gates no evidence) | Low |
| Hooks vs prompt rules | No study found. S9 reports agents follow context-file instructions, and extra requirements raise cost and tended to lower success. S3 itself guards its feature file by prompt. [I] Hooks run outside the model, so they cost no context and cannot be talked around, but yours can be bypassed (env vars, `core.hooksPath`). | S9, S3 | No direct evidence (supported by inference) | Low |
| Logging and evaluation | Start with about 20 test queries. Use one LLM judge call, plus human testing. Tune the evaluator against human judgment. You log nothing. | S1, S4 | Contradicted (absent) | High |

Cost context [F]: S1 says multi-agent used about 15x the tokens of chat (baseline is chat, not single agent). S4 reports one app built solo in 20 min for $9 and with the full harness in 6 hr for $200. I did not capture how the output quality differed. These are single-author vendor experiments on research and app building, not controlled coding benchmarks.

## 4. Recommendations (ranked by value for effort)

**1. Log every task and add a single-agent arm.**
- Problem: no data says the design beats one agent. [F]
- Evidence: S2, S8, S1 (start small, about 20 cases).
- Change: one line per task in `.workflow/log.csv`: task, tier, builder, provider tokens used, minutes, retries, review verdict, defects found after merge, your interventions.
- Cost: 15 minutes to set up, about 1 minute per task.
- Measure: after 20 tasks, tokens and interventions per provider. This also shows how your three allowances actually spread.

**2. Move safety outside the model.**
- Problem: hooks are bypassable and the builder's test report is self-reported. The Claude reviewer has `Bash`. [F]
- Evidence: S2 and S4 (verifiers stop early, evaluators are lenient). No study on hooks. This rests on inference.
- Change: turn on GitHub branch protection for `main`. Have the lead run the full test command itself before review. Limit the reviewer to read-only git commands. Add a "were tests weakened?" check.
- Cost: about 1 hour.
- Measure: defects the reviewer catches vs defects you find later.

**3. Shrink `LEAD.md`.**
- Problem: about 115 lines of tier and tie-break rules depend on the lead following them, with no check.
- Evidence: S9 (extra requirements cost more, partial fit), S4 (strip parts that are not load-bearing), S2.
- Change: keep the critical-task rule and a default (Sonnet or Sol at medium, reviewer from the other provider). Collapse the rest to "hard: high effort" and "hardest: ask me".
- Cost: negative, it saves tokens.
- Measure: routing mistakes you correct, and lead tokens per task, before and after.

**4. Test the hooks.**
- Problem: they are the only hard guard and have no tests. My reading found a filename word-splitting risk in `pre-commit` and a deny rule (`git push * main*`) that also matches names like `maintenance`. Not run, so unconfirmed.
- Change: a small shell test of about 8 cases (main commit, outside-claim file, filename with a space, push to main).
- Cost: about 1 hour.
- Measure: all cases pass in CI.

**5. Pilot the Codex to Claude review bridge.**
- Problem: the `claude -p` review call is untested, and cross-provider review has no direct evidence.
- Change: run it on 5 real tasks. Count approval prompts, failures and defects found.
- Cost: about 1 hour plus token use.
- Measure: if same-provider fresh-context review finds the same defects, drop the bridge.

**Remove or simplify** [O]
- Fold `data-engineer` into the builder with data rules in the spec (S2: split by context).
- Cut Haiku tier 0 and the Sonnet-high vs Sol-high table.
- Park the Copilot estimator until the log shows size estimates change decisions.
- Delete `agents/retired/`.

**Keep**
- The claims and hooks idea, the critical-task definition, human merge approval, short human-written `AGENTS.md` (S9), overwritten `HANDOFF.md` with fresh context (S3, S4), a separate reviewer (S4), bounded retries, and the honest "Unverified" lists.

## Experiment: your workflow vs one well-prompted agent

- **Tasks:** 12 to 20 real tasks from your backlog: about 6 small, 6 medium (3 or more files), 3 or 4 critical. Same base commit, separate worktrees.
- **Arm A:** your workflow as written. **Arm B:** one agent (Sonnet or Sol, your normal pick), same spec, same `AGENTS.md`, told to run the full tests and self-review against a checklist. No helpers. **Arm C (optional, 6 tasks):** arm A but with a same-provider fresh-context reviewer.
- **Order:** alternate which arm goes first. Write held-out tests before running.
- **Metrics:** held-out tests passed, defects found in a blind review of both diffs (hide the arm label), tokens per provider, minutes, your interventions (each approval, correction or restart), and "safe to merge?" yes or no.
- **Caveat:** one person and a small number of tasks. Read it as descriptive, not statistical.
- **Drop rules (thresholds are my choice, set them before you start):**
  - If B passes as many held-out tests as A with no more defects, and A costs more than 1.5x the tokens or interventions, drop the multi-agent parts for non-critical work.
  - If review finds nothing B's tests or self-review missed across the non-critical tasks, drop review there and keep it for critical work.
  - If the cross-provider reviewer finds nothing arm C's reviewer misses, drop the bridge.
  - If the rescuer runs fewer than 3 times in 20 tasks, fold it away.
  - If more than half of arm A's tokens go to the lead, handoffs and review rather than building, simplify.
