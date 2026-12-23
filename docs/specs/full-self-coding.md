# Spec: Full Self-Coding

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
A project mode for someone who is not a software engineer. The user describes the product in plain words, and
tstack plans, builds, checks and explains it to the best of its abilities. "Best" means better decisions and more
checking, not more features. It replaces the earlier "build boost" idea. Agreed in the claude.ai project on
2026-12-23.

## Acceptance criteria
1. The user turns the mode on or off with one committed line in the project's root `AGENTS.md`.
   A fresh clone has the same mode. It is off by default. Projects without the line behave as before.
2. The lead asks only product questions, in plain words, such as "Should people need an account?". It makes the
   technical choices itself and records each important one with its reason in `docs/decisions.md`.
3. The lead always stops and asks before spending money, using real data or passwords, deleting data, putting
   something online, or merging to `main`.
4. Planning and leading is always Opus or Astra. If one is low, the other takes over from the handoff files. If both
   are low, the work is saved and waits for a reset.
5. Sol builds at medium effort, including hard and critical tasks. The backup is Sonnet at medium effort. High
   effort is used only for a retry after a failed attempt.
6. Every code task gets an independent review by the other provider than the builder. Opus reviews Sol's work, with
   Sonnet as the backup for ordinary tasks. Astra or Sol reviews Sonnet's work.
7. Small text edits and lookups use Sol at low effort, with Haiku as the backup.
8. When a limit is low, ordinary tasks switch to the backup without asking, and the report names the change.
   Critical tasks wait for the reset. "Low" is the existing 30% rule.
9. Builders have no web access. Lookups go through the researcher, as today.
10. A new app starts from one default website setup or one default phone setup, each recorded with its reason. The
    phone setup is Expo. The lead departs from a default only for a stated reason.
11. Every finished feature ends with a plain report: what was built, screenshots or sample output, steps to try it,
    choices made, model switches, and known problems.
12. The mode's rules are in a file the lead opens only when the mode is on. `LEAD.md` grows by at most three lines.
13. The full test command passes, with tests for the model, effort and low-limit rules that a script can check.

## Real-result check
Turn the mode on in an empty test project and ask for a small web app, for example a reading list with an add form.
Keep the questions asked, the task log, the review verdicts, a screenshot and the final report. Every question must be
one a person who does not code can answer. Then repeat one ordinary and one critical task with a low reading passed to
`route.py`: the first switches model, the second waits.

## Out of scope
- Paying for anything, creating accounts, publishing or submitting to an app store without the user.
- Turning the mode on for work projects by default.
- New shared skills. The build skills have their own spec, `build-skills.md`.

## Constraints
- One mode, not a second workflow: branches, claims, hooks, verification, the probe and logging stay as they are.
- Works with a Claude or a Codex lead, on macOS and Windows.
- Fits a $20 Claude plan and ChatGPT Edu.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): approve the plan once, then report at the end
Pace (speed or economy at equal quality): economy
Learning (on or off): off
Web (cached or off): cached
Models (optional; named models are binding):

## Assumptions
- Medium effort is enough for building. On FrontierCode 2.0, Sol 6.2 scored 38.3% at medium and 39.7% at high in
  OpenAI's figures, and 41.4% and 40.2% in Artificial Analysis's. No figures were found for critical tasks alone.
- In this mode, a task that may be critical is treated as critical instead of asking the user, who cannot judge it.
- The existing rules this mode changes: Sol high for critical tasks, high effort at tier 2, the decision card for
  ordinary tasks, and Sonnet as the usual Claude reviewer. They stay as they are when the mode is off.

## Open questions
None for the user. The lead proposes the default website setup and records why.

## Relevant files
- [route.py](../../scripts/route.py) already finds the caller's Git project, reads both
  allowance windows, estimates costs by tier and sets the 30% threshold. Reuse those functions.
- [plan.py](../../scripts/plan.py) assigns paths, prints review requirements and checks
  `log.csv` and `runs.csv` before archival. [agent-run.py](../../scripts/agent-run.py)
  already accepts model and effort, disables builder search and records each run.
- Use the existing [feature playbook](../../procedures/playbooks/feature.md),
  [review](../../procedures/review.md) and [logging](../../procedures/logging.md)
  procedures. [test-lead-rules.py](../../scripts/test-lead-rules.py) checks both lead copies.

## Depends on
- [Build skills, PR #55](https://github.com/Timothytran109/tstack/pull/55) and
  [the source spec, PR #56](https://github.com/Timothytran109/tstack/pull/56) are merged and in this branch.
- [The build skills fixes, PR #57](https://github.com/Timothytran109/tstack/pull/57), must be in `main` and in
  this branch before any task starts. It changes the playbook, review and role rules used below, and files that
  T-69 and T-73 claim. This plan was checked against its commit 9802a60. Check again if it merges with changes.
- These are external prerequisites, so they have no local task ID.
- Run `install.sh global` from a checkout that has both PRs. The trial needs the three new skills and the new roles.

## Interfaces and contracts

### Project switch
Use one standalone line in the target project's root `AGENTS.md`:

```text
Full Self-Coding: on
```

Change `on` to `off` to disable it. Commit the change so another computer gets the
same choice. The project template shows the off value. Missing file or missing line
means off. Reject duplicate or invalid declarations with a clear correction. Use one
reader for the target project root in the planner and router. Accept LF and CRLF.
Ignore nested instructions, the tstack installation's own file and Git configuration.
No setup step on the second computer should be needed to restore the choice.

Both lead copies get the same startup check and conditional link, at most three new
lines each. Only when enabled, open `procedures/full-self-coding.md` before planning.
That file takes precedence over conflicting path, model, effort and check-in guidance.
Keep the ordinary workflow, hooks, approvals, review guards and CSV headers intact.
No new shared skill, dependency, launcher or provider credentials.

### Routing
Keep the existing `route.py --tier ... --pick ...` interface and off-mode output.
In mode, distinguish lead, builder, reviewer and researcher with `--role` (default builder).
Use `--pick` for the current lead provider, and `--builder-provider` for a review.
Explicitly identify a small text edit and a retry. Do not infer either from tier alone.
Return the selected provider, model, effort and reason or a wait with no runnable pick
in text and JSON. A wait must stop delegation. Use the existing runner for actual calls.

| Work | First choice | Backup or wait |
|---|---|---|
| Plan and lead | Current Opus or Astra session | Save handoff for the other model. If both are low, save and wait. |
| Code, including hard and critical | Sol medium | Sonnet medium for ordinary work only |
| Review a Sol build | Opus | Sonnet for ordinary work if Opus is unavailable and Claude has room |
| Review a Sonnet build | Astra | Sol if Astra is unavailable and Codex has room |
| Small text edit or research | Sol low | Haiku for ordinary work, using supported effort settings |

Use medium for reviews unless the provider requires its default. Only a documented
failed build permits a high-effort retry. Never use the builder's provider for code
review, even when the other provider is low. A backup on the same depleted provider
does not create capacity. When no eligible reviewer remains, wait before integrating.
Check critical build and review capacity before starting. Treat uncertain risk as critical.

Use the existing 30% boundary inclusively for either window. Use projected remaining
allowance when a relevant cost estimate exists, otherwise use the fresh reading and
label the cost unknown. This lets an empty project start. Never convert a stale or
missing reading to zero or assume capacity. Refresh, then use an eligible ordinary
backup with known capacity or wait. Record switches and reasons in the report and
handoff. Handoff transfers context, not a running session or account.

### Planning, review and safety
In mode, delegate implementation even for a one-file task. Keep dependency waves
and overlap checks. Use the existing small-change eligibility rules only for actual
text changes. Treat ambiguous changes as code. Require a successful independent
other-provider review and passing verdict before integrating or archiving code.
Use the recorded builder or rescuer and reviewer runs for the same task. A lead row,
`override:` or a failed verdict cannot substitute, except for the verification skill below.
Preserve the separate probe and research workflows. A probe keeps its own verdict rules.
Keep builder web access disabled and all live-search approvals.

Ask about product behavior in plain language. Explain and obtain explicit approval
before any action in criterion 3, even after plan approval. Record important choices
and departures from defaults in the target project's `docs/decisions.md`.

### Skills, roles and reviews after PRs #55 and #57
The mode uses the [feature playbook](../../procedures/playbooks/feature.md) and
[review procedure](../../procedures/review.md) as they are. The mode procedure links to them and states only
these points:

- **Builder skills.** Name up to three from the playbook table, or none. New UI gets `frontend-design`, with what
  the product is and who uses it. Sign-in, user input, personal data or an outside service gets
  `security-and-hardening`. The spec and `AGENTS.md` win over a skill.
- **Verification skill.** The lead makes `skills/verify-<app>/` itself when the app first works, because builders
  may not start the app. This is the one exception to "delegate implementation". Its log row says
  `override: must run the app`. `plan.py` accepts that row in mode only when every claimed path is under one
  `skills/verify-<app>/` folder. If the claim has any entry that does not end in `.md`, the provider that is not
  leading must review it. Every other `override:` is still refused for code.
- **Complexity findings.** The builder fixes confirmed ones once and the full tests run again. This is not a failed
  build, so it does not permit high effort, and it does not start another review. `PASS-WITH-NOTES` is a pass.
- **Codex reviews** go through `agent-run.py --role reviewer`, never `/codex:review`. Always pass the model and
  effort that `route.py` chose, because the reviewer role files default to high effort.
- **Unavailable provider.** The review procedure allows a same-provider review of an ordinary task and asks the user
  about a critical one. In mode, code waits in both cases. A probe may still use a fresh same-provider session.
- **Skills for one tool,** such as `expo/skills`, are not part of the phone default. If one is needed, the lead reads
  its files, says in plain words what it runs, installs or sends, and asks before copying it into the project.
- **New dependency.** The task is critical, so it waits when Codex or Claude is low. The simple site needs none.
- **Exposed secret.** The builder stops and reports where it is, never its value. The lead tells the user in plain
  words how to replace the key. No agent replaces keys or rewrites history.

### Website and phone defaults

Use one website setup that can grow with the product. Ask in plain words:
“Should people be able to sign in and see their saved information on another device?”

- **Simple site.** Use HTML, CSS and JavaScript. A reading list can stay in this
  browser on this device. Clearing browser data can remove it. Local use costs $0
  and needs no account, database service or build service.
- **Sign-in or shared data.** Keep the same pages and add only the needed parts of
  [Supabase](https://supabase.com/docs/guides/auth). It provides sign-in and a
  shared database together, so the app does not have to manage passwords itself.
  The owner needs a Supabase account for the hosted service. Visitors need accounts
  only if the product requires sign-in. The [free plan](https://supabase.com/pricing)
  costs $0 within its limits and pauses inactive projects after a week. Pro starts
  at $25 per month. Recheck prices before use. Website hosting and domain costs
  are separate. Get permission before creating an account, using a hosted service,
  spending money or publishing. Test access with sample users before any real data.

Use Expo for a phone app so one project can serve both mobile platforms. Keep these
defaults in the mode procedure. Record the actual choice and reason in each project.
Follow the merged playbook for skills. End with all six items in criterion 11.
Never claim a switch, review, screenshot or test without evidence.

## Tasks and claims
The exact file lists are in `.workflow/claims.md`. These tasks implement the mode
under the current workflow with the mode off. No listed critical-zone files change.

| Task | Depends on | Deliverable |
|---|---|---|
| T-67 | None | Root AGENTS.md switch, fresh-clone test, routing choices and limits |
| T-68 | T-67 | Planner, briefs, review requirements and archive tests |
| T-69 | None | Off-by-default project template, setup, mode procedure and website choice |
| T-70 | T-67, T-69 | Lead updates both startup instructions and checks parity |
| T-71 | T-68, T-70 | Reading-list trial, ordinary switch and critical wait with recorded output |
| T-73 | None | Wording fix in the `security-and-hardening` skill, listed in its `UPSTREAM.md` |

T-72 is skipped. A usage row from the PR #57 review already has that ID.

### T-73: wording fix
Tim asked for this on 2026-12-23. It is separate from the mode and follows the
[small-change playbook](../../procedures/playbooks/small-change.md). In `skills/security-and-hardening/SKILL.md`,
under "Headers, CORS, and responses":

- Now: "Strip sensitive fields (`passwordHash`, reset tokens) before any response."
- New: "A response returns only named public fields, never the whole record (`passwordHash` and reset tokens stay
  private)."

The rest of that line stays. In the skill's `UPSTREAM.md`, add this as the fourth local change and change both counts
from three to four. Do not edit `upstream/security-and-hardening/SKILL.md`, the untouched original. The task row does
not name this spec, because the probe would then expect a defect count that small changes do not have.

Run the usual independent probe after integration. Assign a test-only claim then.

## Tests
- Use temporary Git projects and synthetic usage files from `scripts/test-route.py`.
  Cover both lead providers, all role choices, tiers, first attempts, retries, exact
  30%, either window, missing history, stale readings, both low and reset recovery.
- T-67 adds a regression test in `scripts/test-route.py`. Commit an enabled root
  `AGENTS.md` in a disposable repository and clone it into a new directory with a
  clean home and no inherited Git settings. Run the real router from a subdirectory
  in both copies with identical synthetic readings. Require the same mode-specific
  choice. Commit the off value, clone again and require ordinary behavior. T-68
  checks planner agreement. Also cover missing, malformed and duplicate declarations,
  CRLF, a nested file, a linked worktree and an unrelated project.
- Exercise one-file code, text, mixed claims, critical tasks and failed or same-provider
  reviews. Verify archive refusal leaves files unchanged. Check lead parity and line growth.
- T-68 also covers the verification skill exception: accepted for one `skills/verify-<app>/` folder, refused for any
  other path, for a mixed claim, for another override reason, and for a non-Markdown file with no review. Check that
  `PASS-WITH-NOTES` passes and that a probe with verdict `none` still archives.
- T-71 installs into an empty disposable project, commits the on line and runs a
  real reading-list request with sample titles. Use no hosted service or real accounts.
  Add a title, reject blank input and capture the resulting UI using Playwright. Keep
  the actual questions, anonymized task log, verdicts, screenshot and plain report.
  Record the skills named in each builder prompt. Make the app's `skills/verify-<app>/` and archive that task.
  Run `route.py` twice with the same synthetic readings and an empty cost history.
  Set Codex to 30% remaining in the five-hour window and 80% weekly, and Claude
  to 80% in both windows. An ordinary tier 2 build must switch from Sol to Sonnet
  medium without asking. Repeat with `--critical`. It must wait with no runnable
  pick and no builder launch. Save both commands, readings, outputs and outcomes
  in `docs/full-self-coding-results.md`. These checks supplement the unit tests.
  Check the installed project with the mode off again. Run the full AGENTS.md command.
  Record operating systems actually tested. Do not infer a Windows pass from macOS.
- T-73: search the skill for the old wording and find none, compare the new line with the example in
  `references/hardening-patterns.md`, and run `python3 scripts/check-upstream.py`. The skill must still be compared
  with the untouched original. Run the full test command.

## Threat model (critical only)
The switch changes decisions, never permissions. An accidental project opt-in, low
allowance or mislabeled task must not bypass approvals or independent review.
Use the root declaration, conservative classification and refusal tests. Use synthetic
data for smoke checks and exclude credentials and session identifiers from evidence.
