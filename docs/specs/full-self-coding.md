# Spec: Full Self-Coding

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
A project mode for someone who is not a software engineer. The user describes the product in plain words, and
tstack plans, builds, checks and explains it to the best of its abilities. "Best" means better decisions and more
checking, not more features. It replaces the earlier "build boost" idea. Agreed in the claude.ai project on
2026-12-23.

## Acceptance criteria
1. The user turns the mode on or off once per project, in one place in that project. It is off by default, and
   nothing changes for projects without it.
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
<!-- The lead fills in this section and the ones below. -->

## Depends on
`build-skills.md` merged, so the playbooks can name the skills.

## Interfaces and contracts

## Tasks and claims

## Tests

## Threat model (critical only)
