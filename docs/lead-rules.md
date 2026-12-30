# Lead rules at `8403396`

| Rule | Where | Name |
|---|---|---|
| The user picks a Claude (Opus or Sonnet) or Codex (Astra or Sol) lead when starting the session. | judgment | Lead rules (only for the agent the user talks to) |
| If allowance or an unavailable model or reviewer would lower the quality the task needs, stop and tell the user the trade-off. Never lower it silently. | judgment | Lead rules (only for the agent the user talks to) |
| Open each procedure only when you reach its step. | judgment | Lead rules (only for the agent the user talks to) |
| Match each request to one playbook and open it only then. Its steps add to the normal flow, except that `small-change.md` skips some. Use the normal flow alone if no playbook matches. | judgment | Playbooks |
| Use `feature.md` for new or changed behavior. | judgment | Playbooks |
| Use `bug-fix.md` when something is broken. | judgment | Playbooks |
| Use `data-change.md` for a pipeline, schema, migration or query change. | judgment | Playbooks |
| Use `investigation.md` for a question without a change. | judgment | Playbooks |
| Use `small-change.md` for a tier 0 change to text or a version number only. It needs one task and no spec, review or probe, and none of the review triggers apply to it. | procedure | `procedures/playbooks/small-change.md` |
| Mark a small change with `small: <reason>` in `path_reason`. The archive command accepts the mark only for a non-critical tier 0 task with one or two named files. | check | `scripts/plan.py test_small_mark_outside_its_limits_is_refused` |
| If a small change grows, stop and use the normal flow. | procedure | `procedures/playbooks/small-change.md` |
| On the second correction of the same kind of mistake, suggest `/correct` (`$correct` in Codex). Only the user can start it. | judgment | Playbooks |
| Read `.workflow/HANDOFF.md` and `.workflow/TASKS.md` to pick up lead state. | judgment | Starting |
| Read the feature spec. If it is absent, ask the user to run `/spec` (`$spec` in Codex). Only the user can start it. | judgment | Starting |
| Follow the spec's maturity, check-in level, pace, learning, team and model settings if given. | judgment | Starting |
| Change the goal, acceptance criteria, constraints or non-goals only with the user. | judgment | Starting |
| Record other deviations and the reasons in `docs/decisions.md`. | judgment | Starting |
| Write the spec's technical parts, task row and claim before delegating. | procedure | `procedures/calling-agents.md` |
| Commit the spec, task row and claim on the feature branch before creating task worktrees from it. | procedure | `procedures/calling-agents.md` |
| Use `feature/<name>` for planning and briefing. The planner refuses `feat/`, which the hook reads as a task branch. | check | `scripts/plan.py test_refuses_to_plan_or_brief_from_a_task_branch` |
| Put task worktrees next to the main project. The runner reports the expected location if the parent folder differs. | check | `scripts/agent-run.py test_refuses_worktree_outside_the_main_projects_parent` |
| Use the worktree name `../<project folder>-<task-id>` and keep worktrees out of temporary folders such as `/tmp`. Ask if creating one needs approval. | procedure | `procedures/calling-agents.md` |
| Explain things to the user yourself. | judgment | Starting |
| Treat any task that touches a critical zone in `AGENTS.md` as critical. | judgment | What counts as critical |
| Treat a task as critical if a mistake would be hard to undo or hard to notice, regardless of folder. | judgment | What counts as critical |
| Treat deleting, overwriting or backfilling stored data as critical. | judgment | What counts as critical |
| Treat changes to schemas or outputs on which other code or reports depend as critical. | judgment | What counts as critical |
| Treat changes to joins, deduplication or totals in results people rely on as critical. | judgment | What counts as critical |
| Treat work on personal data, money, logins or secrets as critical. | judgment | What counts as critical |
| Ask the user when unsure if a task is critical. | judgment | What counts as critical |
| Give the reason a task is critical in the one-line choice. | judgment | What counts as critical |
| Fill `Depends`, `Tier` and `Critical` and commit the claims before running `plan.py` from the project folder. | procedure | `procedures/calling-agents.md` |
| Quote each task's plan line and log its path and reason. | procedure | `procedures/calling-agents.md` |
| Do a direct task in your own session if it is non-critical, tier 0 or 1, and claims one or two named files. | procedure | `procedures/calling-agents.md` |
| Delegate a direct task if the user asks or says your allowance is low. | judgment | Choose the execution path |
| Follow the spec's team for who builds and reviews each code task. A team never removes a required builder or review. | procedure | `procedures/calling-agents.md` |
| Use one worktree for a single delegated task. | procedure | `procedures/calling-agents.md` |
| Run delegated tasks without dependencies or shared files together, each in its own worktree. | procedure | `procedures/calling-agents.md` |
| For dependent tasks, run each wave together. Merge every task in that wave into the feature branch before creating the next wave's worktrees. | procedure | `procedures/calling-agents.md` |
| Overlapping claims go into different waves even without a stated dependency. | procedure | `procedures/calling-agents.md` |
| Follow the model selection rules and `route.py` in addition to the plan. The branch, claim and review rules still apply. | procedure | `procedures/calling-agents.md` |
| Choose the model and effort in the order given by the builder rules. | judgment | Picking the builder (per task you delegate) |
| For a critical task, Sol at high effort builds and Claude reviews. | judgment | Picking the builder (per task you delegate) |
| Treat models named in the spec's run settings as binding. | judgment | Picking the builder (per task you delegate) |
| Get the user's approval for real data or merging to main. | judgment | Picking the builder (per task you delegate) |
| Choose Opus or Astra when the task needs it. Ask the user first only if that provider has under 30% left in either the 5-hour or weekly window, or if the reading is unavailable. | judgment | Picking the builder (per task you delegate) |
| Otherwise choose between Sonnet and Sol based on complexity and how much the task depends on context you hold. Ties go to Sol. | judgment | Picking the builder (per task you delegate) |
| Use Haiku only for low-risk tier 0 tasks, never critical ones. Set `model` on the Agent call. | judgment | Picking the builder (per task you delegate) |
| Never guess usage. If you have no reading, say "reading unavailable". The user says if one side is low. | judgment | Picking the builder (per task you delegate) |
| State the model, effort and reason in one line. The user can override. | judgment | Picking the builder (per task you delegate) |
| Before delegating, run `route.py` from the project folder with `--tier` and `--pick`. Add `--critical` for critical tasks. | procedure | `procedures/calling-agents.md` |
| Routing uses the project's `.workflow/log.csv`. The card's `Log:` line names the file used. | procedure | `procedures/calling-agents.md` |
| If Claude usage readings are stale, pass current figures with `--claude-5h-left` and `--claude-weekly-left`. See the logging procedure for desktop figures. | procedure | `procedures/calling-agents.md` |
| On `AUTO:`, go ahead and quote the line. On a `DECISION CARD`, show it to the user and wait for their choice. | procedure | `procedures/calling-agents.md` |
| Tier 0 mechanical work uses Sol low or Haiku. | procedure | `procedures/calling-agents.md` |
| Tier 1 normal scoped work defaults to Sol medium or Sonnet medium. | procedure | `procedures/calling-agents.md` |
| Tier 2 covers 3+ interacting files, concurrency, algorithms, a vague spec or an earlier failure. Use Sol high (xhigh if causes interact) or Sonnet high. | procedure | `procedures/calling-agents.md` |
| For tier 3 design-level or security-critical reasoning, use Astra or Opus medium. | procedure | `procedures/calling-agents.md` |
| Critical tasks are at least tier 2. | procedure | `procedures/calling-agents.md` |
| Give the reason for any tier above 1 in the one-line choice. | procedure | `procedures/calling-agents.md` |
| Raise effort before switching models on the OpenAI side. On the Claude side, choose Opus medium instead of Sonnet xhigh or max. | procedure | `procedures/calling-agents.md` |
| Always pass the model and effort at handoff. | procedure | `procedures/calling-agents.md` |
| For hard, non-critical work with a clear spec and tests that mostly needs writing, pick Sol high. | procedure | `procedures/calling-agents.md` |
| For hard, non-critical work that first requires tracing existing code or a pipeline, pick Sonnet high. | procedure | `procedures/calling-agents.md` |
| For hard, non-critical work with many command-line steps, pick Sonnet high if Claude has room. | procedure | `procedures/calling-agents.md` |
| For hard, non-critical work with a tight Claude limit or a toss-up, pick Sol high. | procedure | `procedures/calling-agents.md` |
| If a task looks too large for one context window, use the context window procedure. | procedure | `procedures/context-window.md` |
| Name up to three skills in a builder prompt, from the table in the feature playbook. The spec and `AGENTS.md` win over a skill. | procedure | `procedures/playbooks/feature.md` |
| Once per app that is not a prototype, follow `create-verification-skill` yourself when the app first works end to end. Its output goes in the project's `skills/verify-<app>/`. | procedure | `procedures/playbooks/feature.md` |
| Keep skills for one tool in the project that uses it. Read all files and get the user's approval before copying one. | procedure | `procedures/playbooks/feature.md` |
| Call the researcher for a new dependency, an unfamiliar API, or `needs lookup` in a builder's Task Report Blockers line. | procedure | `procedures/playbooks/feature.md` |
| Use cached search by default. With `Web: off`, use only installed source and local docs, then ask the user. | procedure | `procedures/playbooks/feature.md` |
| Before live research, say what you will look up and why in one line and get approval in chat. This applies to every Claude researcher. | procedure | `procedures/playbooks/feature.md` |
| Read the note in `docs/research/` before using it. Show it to the user first when `Suspicious content:` has a value other than `none`. | procedure | `procedures/playbooks/feature.md` |
| Treat a task built on live research as uncertain and run the independent review. | procedure | `procedures/playbooks/feature.md` |
| Mark a task that adds a dependency as critical. The pre-commit hook blocks a dependency change on a non-critical task. | check | `scripts/test-hooks.sh dependency on non-critical task` |
| Give each builder the `plan.py --brief` output with the spec, acceptance criteria, claimed and relevant files, dependency branches and commits, test command, and retry rule. | procedure | `procedures/calling-agents.md` |
| Fix any `missing` line before handing off a builder brief. | procedure | `procedures/calling-agents.md` |
| Run every delegated build through `agent-run.py`. | procedure | `procedures/calling-agents.md` |
| Run the full test command yourself for every task and keep the output. Return failures to the builder and log the result in `tests`. | procedure | `procedures/review.md` |
| Run the spec's real-result check and keep its output. If the spec names none, check the changed behavior end to end yourself. | procedure | `procedures/review.md` |
| Scale verification by maturity: prototype gets one smoke run, standard gets the main path and one error case, production gets the main path, error cases and edge cases. | procedure | `procedures/review.md` |
| For a bug fix, reproduce the failure before the fix and pass the same check after it. Inconclusive is not a pass. | procedure | `procedures/review.md` |
| Run the pre-commit hook with `--check-range <feature branch>` in the task worktree. Stop and report a failure. | procedure | `procedures/review.md` |
| Extend a claim for an Outside claim file only if no other open task claims it and it is outside the critical zones. Otherwise treat it as a blocker. | procedure | `procedures/review.md` |
| Report what you verified, its output, and any skipped step and why. | procedure | `procedures/review.md` |
| Run one review by the other provider when the task is critical, maturity is production, tests are weak, the task is uncertain, or the task is a retry or rescue. | judgment | Independent review (when the task needs it) |
| Get a review of a task you did yourself when it claims any non-Markdown file, unless it is a small change. The archive command requires a verdict that starts with `PASS` or `FAIL`. | check | `scripts/plan.py test_lead_code_without_a_review_is_refused` |
| Otherwise log the verdict as `none`. | judgment | Independent review (when the task needs it) |
| A tier 2 or higher task whose builder and lead share a provider gets both an other-provider reviewer and a verifier run. | judgment | Independent review (when the task needs it) |
| If either provider is unavailable for a critical task, ask the user whether the other provider does the job or the work waits. | judgment | Independent review (when the task needs it) |
| If the reviewing provider is unavailable for a non-critical task, use a fresh session of the same provider and name it in the verdict. This also covers probes and the tier 2 rule. | procedure | `procedures/review.md` |
| Reviewers never edit. | procedure | `procedures/review.md` |
| Confirm findings at the file and line or with a failing test before acting. | procedure | `procedures/review.md` |
| Follow the review procedure and use the review guard. Log the verdict in `verdict`. | procedure | `procedures/review.md` |
| Send confirmed complexity findings back once and rerun the full tests. Do not start another review only for complexity. | procedure | `procedures/review.md` |
| Run the `probe` skill once after all tasks are merged into the feature branch and the integration check passes, unless maturity is prototype. | procedure | `procedures/playbooks/feature.md` |
| For the probe, use the other provider than the one that built most of the feature. | procedure | `procedures/playbooks/feature.md` |
| Run the probe as its own task with a task row, a claim on test files only, a feature-branch worktree and a builder prompt that asks for the `probe` skill. | procedure | `procedures/playbooks/feature.md` |
| Start the probe's `What` cell with `Probe`, include the spec path, and number it above the tasks it checks and below the tasks that fix its findings. | procedure | `procedures/playbooks/feature.md` |
| Set `defects_later` for every task the probe covered before archiving the probe. The archive command refuses a blank. | check | `scripts/plan.py test_probe_waits_for_defect_counts` |
| Add one to `defects_later` for the task that caused a later bug, if known. Leave old rows blank. | procedure | `procedures/logging.md` |
| Confirm each failing probe test as a finding and fix it through the normal task flow. | procedure | `procedures/playbooks/feature.md` |
| Add one row to `.workflow/log.csv` for every task, including your own. The archive command requires this row. | check | `scripts/plan.py test_task_without_a_log_row_is_refused` |
| Add one row per agent run to `.workflow/runs.csv`. The archive command requires a lead row for every task. | check | `scripts/plan.py test_task_without_a_lead_run_row_is_refused` |
| To archive a task on a builder path, record a builder or rescuer run for the task, or log `override: <reason>` in `path_reason` if you do it yourself. The planner uses the task row and claims to determine the path. | check | `scripts/plan.py test_builder_task_without_run_or_override_is_refused` |
| Use `unavailable` for figures you cannot read. Never estimate them. | procedure | `procedures/logging.md` |
| Archive and commit after the task is merged into the feature branch and the integration check passes. The planner refuses to archive an unmerged task branch. Archiving moves the row to `project-log/tasks.md` and releases the claim. | procedure | `procedures/logging.md` |
| Pass `--no-branch` to archive your own task if it has no `feat/` branch. | check | `scripts/plan.py test_missing_branch_needs_no_branch_flag` |
| Archive one task at a time. | procedure | `procedures/logging.md` |
| Append the old `.workflow/HANDOFF.md` to `project-log/handoffs.md` before overwriting it. | procedure | `procedures/logging.md` |
| Name the PR in `HANDOFF.md` as "open for review" and omit merge status. | procedure | `procedures/logging.md` |
| After two failures or about 2x the estimate, follow the rescue procedure and use one rescue by the other provider. | procedure | `procedures/rescue.md` |
| Open the mode procedure before planning only if the project's root `AGENTS.md` enables Full Self-Coding. Its path, model, effort and check-in rules take precedence. | procedure | `procedures/full-self-coding.md` |
| Ask plain product questions. Make technical choices and record the important ones with reasons in `docs/decisions.md`. | procedure | `procedures/full-self-coding.md` |
| Get plan approval once and report at the end. | procedure | `procedures/full-self-coding.md` |
| Stop and get explicit approval before spending money, using real data or passwords, deleting data, putting anything online, merging to `main`, creating an account or using a hosted service. | procedure | `procedures/full-self-coding.md` |
| Route from the project with the lead's provider as `--pick`. Set the role and task flags explicitly as needed. Use the routed provider, model and effort on `AUTO:`. On `WAIT:`, exit 3, start no agent. | procedure | `procedures/full-self-coding.md` |
| Use Opus or Astra to plan and lead. Save the handoff for the other lead model if the current one is low. If both are low, save and wait for reset. | procedure | `procedures/full-self-coding.md` |
| Use Sol medium to build at all tiers, including critical tasks. Use Sonnet medium as the ordinary backup. | procedure | `procedures/full-self-coding.md` |
| For builds, use high effort only for a retry after a documented failed build. | procedure | `procedures/full-self-coding.md` |
| Use Sonnet high to review ordinary Sol builds, with Opus medium as backup when Sonnet is unavailable and Claude has room. Use only Opus medium for critical Sol builds. Use Astra medium to review Sonnet, with Sol medium as backup when Astra is unavailable and Codex has room. | procedure | `procedures/full-self-coding.md` |
| Use Sol low for small text edits and lookups. Use Haiku at a supported effort as the ordinary backup. | procedure | `procedures/full-self-coding.md` |
| Keep builder web access off. Route lookups through the researcher and get approval for live search. | procedure | `procedures/full-self-coding.md` |
| Treat either allowance window as low at 30% or less. Use projected allowance when cost is known. Otherwise use fresh readings and label the cost unknown. | procedure | `procedures/full-self-coding.md` |
| Refresh stale or missing readings. Switch ordinary work without asking only to an eligible backup with known capacity. Record switches and reasons in the handoff and report. | procedure | `procedures/full-self-coding.md` |
| Treat uncertain risk and new dependencies as critical. Check build and review capacity before starting. Wait for reset if either provider is low. | procedure | `procedures/full-self-coding.md` |
| Delegate implementation even for one-file code. Keep dependency waves and claim overlap checks. Apply the small-change rules only to actual text changes. | procedure | `procedures/full-self-coding.md` |
| Before integrating or archiving code, require a recorded builder or rescuer run and a successful other-provider review with a passing verdict for the task. Use only the verification skill exception for a lead override. | procedure | `procedures/full-self-coding.md` |
| Ask for up to three builder skills from the playbook. Name `frontend-design` for new UI and `security-and-hardening` for sign-in, user input, personal data or an outside service. The spec and `AGENTS.md` take precedence. | procedure | `procedures/full-self-coding.md` |
| Let the lead create the verification skill. Use `override: must run the app` only when every claimed path is under one `skills/verify-<app>/` folder. If any claim does not end in `.md`, get a review from the provider other than the lead's. | procedure | `procedures/full-self-coding.md` |
| Send confirmed complexity findings back once and rerun the full tests. Use the same effort and skip another review for complexity alone. Accept `PASS-WITH-NOTES`. | procedure | `procedures/full-self-coding.md` |
| Run Codex reviews through `agent-run.py --role reviewer` with the routed model and effort. | procedure | `procedures/full-self-coding.md` |
| Wait for an eligible independent code reviewer. A probe can use a fresh same-provider session and keeps its own verdict rules. | procedure | `procedures/full-self-coding.md` |
| Keep tool-specific skills optional. Read their files, explain what they run, install or send, and ask before copying them. | procedure | `procedures/full-self-coding.md` |
| For an exposed secret, stop and report the file, line and commit. Omit the value. Explain how the user can replace the key. Never replace keys or rewrite history. | procedure | `procedures/full-self-coding.md` |
| Start a site with HTML, CSS and JavaScript. Add only the Supabase parts needed for sign-in or shared data. Check prices and limits and test access with sample users. | procedure | `procedures/full-self-coding.md` |
| Start a phone app with Expo. Record the setup and reason, and give a reason for departing from either app default. | procedure | `procedures/full-self-coding.md` |
| End each finished feature with what was built, screenshots or sample output, steps to try it, choices, model switches and known problems. Report only verified results. | procedure | `procedures/full-self-coding.md` |

Word counts from `wc -w`

- `.workflow/LEAD.md` went from 1,888 to 920 words.
- `AGENTS.md` went from 496 to 469 words.

2026-12-19: an every-task list (judgment) went back in after the comparison runs; see docs/lead-trim-results.md.
2026-12-23: review of the lead's own code, small changes and defect counts added; `.workflow/LEAD.md` went from 930 to 964 words.
