# Spec: build skills

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Help builders make better apps, UI, pipelines and features by giving them a few well-chosen skills per task.
Keep code simple through the existing review. Agreed in the claude.ai project on 2026-12-23.

## Acceptance criteria
1. `frontend-design`, `security-and-hardening` and `create-verification-skill` are in `skills/`, copied from a
   named upstream commit, each with its license and an `UPSTREAM.md` that lists any local change and that
   `check-upstream.py` can check.
2. `install.sh global` installs all three into Claude Code and Codex.
3. The feature playbook says which skill fits which task, limits a builder to three, and covers `tdd`,
   `codebase-design` and `prototype` from Matt Pocock's plugin. The bug-fix and data playbooks point to it.
4. The feature playbook says when to create an app's verification skill and where it goes.
5. Skills for one tool stay in the project that uses it, and the user approves each one first.
6. Reviewers on both providers flag duplicated code, unused code and layers that add nothing, and nothing
   else about style. The builder gets one round to fix them, and the full tests run again.
7. The `data-engineering` skill stops a run on zero rows, on an unexpected column change and on a failed
   quality check.
8. The full test command passes.

## Real-result check
- Run `install.sh global` with an empty home folder and list the installed skills.
- After the merge, on the first real project: do the comparison under "Tests".

## Out of scope
- The Full Self-Coding mode (its own spec).
- A simplifying, deployment, API or phone-app skill in tstack.
- Changes to scripts, hooks or `install.sh`.

## Constraints
- Copied skills must allow copying, start no agents of their own and work in Claude Code and Codex.
- `LEAD.md` does not grow: the new rules go in files the lead opens only when needed.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): done directly in the claude.ai project as one PR
Pace (speed or economy at equal quality): economy
Learning (on or off): off
Web (cached or off): cached
Models (optional; named models are binding):

## Assumptions
- The skills help on this workflow. No strong evidence exists, so the comparison below decides.

## Open questions
None.

## Relevant files
`procedures/playbooks/feature.md`, `procedures/review.md`, `roles/reviewer.md`, `skills/`

## Tests
- Existing suites, including `test-gen-agents.py` (generated agents match `roles/`), `test-lead-rules.py` and
  `test-install.sh`.
- Comparison, after the merge. For each new skill, and for the complexity check, build two or three small real
  tasks with it and without it, from the same starting commit, with the same model and effort. Compare the tests,
  the review findings, lines added and tokens; for UI, also screenshots. The reviewer is not told which is which.
  Remove a skill that does not clearly help. With so few runs, treat the result as a hint, not proof.
