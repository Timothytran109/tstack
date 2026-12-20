# Spec: LEAD.md trim

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Shrink `LEAD.md`, the biggest always-loaded file, by deleting prose that code already enforces,
turning three more rules into checks, and moving step detail into the procedures that open on demand.
Prove the lead behaves no worse on a smoke task. Planned in the claude.ai project on 2026-12-18,
using pstack `no-prose` and `principle-encode-lessons-in-structure` ("if the fix is structural, only
use the structural fix").

## Acceptance criteria
Rule table:
1. `docs/lead-rules.md` lists every rule in `LEAD.md` as of commit `8403396`, one row each:
   rule, then where it went: `check` (script and test name), `procedure` (file), or `judgment`
   (stays in `LEAD.md`). It also records the word counts of `LEAD.md` and `AGENTS.md` before and after.
2. A test fails when a script, test or procedure named in the table does not exist.

New checks (each has a test that fails on a real violation, written and seen failing before the
matching prose is removed):
3. `plan.py` refuses to plan or brief from a `feat/` branch. The message says to use a
   `feature/<name>` branch.
4. `agent-run.py` refuses a task worktree whose parent folder is not the project's parent folder
   (for example a worktree in `/tmp`). The message names the expected location
   `../<project folder>-<task-id>`.
5. `agent-run.py --role builder` refuses to start when `plan.py --brief <task-id>` has a `missing`
   line. The message lists those lines.

LEAD.md:
6. No rule in `LEAD.md` repeats something code already enforces with an error message that says what
   to do. Each such rule is deleted or cut to a pointer (for example "run `plan.py`; it refuses X").
7. Every section that is not `judgment` in the rule table is at most a trigger and a pointer to a
   procedure, playbook or script. The effort tables, research rules, probe pass and finishing steps
   move to procedures (suggested: `calling-agents.md`, `feature.md`, `logging.md`).
8. `.workflow/LEAD.md` and `templates/project/.workflow/LEAD.md` differ only in script and procedure
   paths. A test checks this.
9. The existing text checks in `test-plan.py` and `test-install.sh` still pass; text that moved is
   found in the procedures, not deleted.

AGENTS.md:
10. In `AGENTS.md` and `templates/project/AGENTS.md`, the test command is written once (the Commands
    line). The Branches rule points to it instead of repeating it.

no-prose:
11. pstack `no-prose` is copied to `skills/no-prose/` with `LICENSE` and `UPSTREAM.md` (Source,
    Commit, License, Local changes, `- Check:` line, Update), in the same form as `skills/correct/`.
    It runs only when the user asks: `disable-model-invocation: true` and `agents/openai.yaml` with
    `allow_implicit_invocation: false`. `check-upstream.py` reports it.

General:
12. The full test command passes. `docs/decisions.md` has an entry for the trim.

## Real-result check
1. Trigger each new check (criteria 3 to 5) on a smoke project and keep the refusal output.
2. Before and after comparison on one smoke task, in a fresh smoke project made from `main`. The task
   has two subtasks, so the lead runs `plan.py`, `route.py`, a handoff, verification and archiving.
   - Runs: old `LEAD.md` (commit `8403396`) 2 times and new `LEAD.md` 2 times with a Claude lead;
     the new `LEAD.md` 1 time with a Codex lead.
   - Checklist, fixed before the runs: ran `plan.py` and quoted each task's line; ran `route.py`
     before each delegation; worktrees next to the project on `feat/<task-id>`; handed off a brief
     with no `missing` line; ran the full tests itself; ran the real-result check; ran
     `--check-range`; wrote the `log.csv` and `runs.csv` rows; archived each task.
   - Pass bar: the new `LEAD.md` scores no worse than the old one on every checklist item, summed over
     its 2 Claude runs. Any item the Codex run misses is recorded with the reason.
   - One blinded Codex judge pass over the 4 Claude transcripts, with the condition labels removed.
   Save the scorecard and the judge's notes in `docs/lead-trim-results.md`.

## Out of scope
- The other four check ideas (critical tasks at least tier 2, no Haiku for critical tasks, a log row
  before archiving, a cross-provider review for tier 2 own-provider tasks). Decide after the comparison.
- Any change in `hooks/`, `.githooks/`, `install.sh` or settings files.
- Changing routing rules, thresholds, tiers or review conditions. This trims wording; behavior stays.
- Rewriting procedures beyond adding the text that moves into them.
- Other `AGENTS.md` rules.
- pstack's full ablation (3 conditions, 3 runs each, a third-vendor judge).

## Constraints
- No new dependencies.
- The checks live in `scripts/`, so no task touches a critical zone.
- Copied skills stay pinned; `no-prose` updates only through a reviewed PR.
- Pasted shell commands for the user have no `#` comments (zsh).
- Comparison runs use cached search only.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): check in before the comparison runs (they use
allowance) and with the scorecard.
Pace (speed or economy at equal quality): economy.
Learning (on or off): off
Web (cached or off): cached
With `off`, the researcher uses only installed source and local docs, then asks the user.
Models (optional; named models are binding):

## Assumptions
- About 700 to 900 words is reachable for `LEAD.md`. A guess, not a target; criteria 6 and 7 decide.
- `install.sh update` gives projects the new `LEAD.md`, since it replaces `.workflow/LEAD.md`.
- pstack `no-prose` at commit `2fe20ae5594afb9531310e2757d2b9b07d931124` (checked 2026-12-18) is
  MIT, like `correct`.

## Open questions
None.

## Relevant files
- T-35: `scripts/plan.py` (`main`, `project_root`), `scripts/test-plan.py` (fixtures in `BriefTest`).
- T-36: `scripts/agent-run.py` (`worktree_for`, `main`), `scripts/test-agent-run.py` (`setUp` makes
  `main/`, `lead/` and `feat/T-22` worktrees under one temp folder), `scripts/plan.py --brief` output.
- T-37: `skills/correct/` (form to copy: `UPSTREAM.md`, `LICENSE`, `agents/openai.yaml`),
  `scripts/check-upstream.py`, `scripts/test-check-upstream.py`. Upstream files are copied for you to
  `~/Projects/.lead-trim-upstream/` from commit `2fe20ae5594afb9531310e2757d2b9b07d931124`.
- T-38: `.workflow/LEAD.md` at `8403396`, `templates/project/.workflow/LEAD.md`, `procedures/*.md`,
  `procedures/playbooks/*.md`, `AGENTS.md`, `templates/project/AGENTS.md`, the LEAD.md text checks in
  `scripts/test-plan.py` (around line 392) and `scripts/test-install.sh` (`lead_scripts_exist`,
  `lead_procedures_exist`), and the checks T-35 and T-36 add with their error messages.

## Depends on
- T-38 depends on T-35 and T-36: their refusals must exist before the matching prose is cut.

## Interfaces and contracts
- `plan.py`: when the current branch of the project (`git symbolic-ref --short HEAD`) starts with
  `feat/`, every mode except `--archive` exits 2 with
  `plan.py: branch feat/<x> is a task branch; plan and brief from a feature/<name> branch`.
  A detached HEAD or no git is allowed (unchanged behavior). `--archive` is unchanged.
- `agent-run.py`: after `worktree_for` resolves `root` and `caller`, the main project folder is the
  parent of `git rev-parse --path-format=absolute --git-common-dir` of the caller. If
  `root.parent` is not that folder's parent, exit 2 naming
  `<that parent>/<project folder>-<task-id>` as the expected location. Applies to every role.
- `agent-run.py --role builder`: runs `plan.py --brief <task-id> --root <caller>` (the copy next to
  agent-run.py). A `missing` line is one of plan.py's markers, not spec text that uses the word:
  a line that is exactly `missing` (an empty section), or a line that starts with a brief label
  (`Spec`, `Relevant files (read these first)`, `Tests`, `Spec tests`, `Criteria coverage`) followed
  by `: missing`, `: run \`missing`, or containing `(missing: `. If any such line exists, or plan.py
  exits non-zero, exit 2 and print those lines (or plan.py's error). Other roles are unchanged.
  Spec text that merely mentions the word (this spec does) must not trigger the refusal.
- Probe fix (T-42, 2026-12-20): reading the brief text cannot tell plan.py's markers from spec prose
  (a spec line that is exactly `missing`, or a section starting `missing: ...`). `plan.py --brief
  <task-id> --check` computes the missing fields from its inputs, not from the printed text, prints one
  line per missing field in the same form the brief uses, and exits 1 if there are any (0 if none, 2 on
  a plan error). `agent-run.py --role builder` runs that instead of parsing the brief.
- `docs/lead-rules.md`: one Markdown table, columns `Rule | Where | Name`. `Where` is `check`,
  `procedure` or `judgment`. `Name` for `check` is `scripts/<file> <test name>`, for `procedure` a path
  under `procedures/`, for `judgment` the LEAD.md section. Word counts in a short list under the table.
- `scripts/test-lead-rules.py` checks criteria 2 and 8 and is added to the test command.

## Tasks and claims
| Task | Claims | Critical zone |
|---|---|---|
| T-35 plan.py feat/ refusal (criterion 3) | `scripts/plan.py`, `scripts/test-plan.py` | none |
| T-36 agent-run.py location and brief checks (criteria 4, 5) | `scripts/agent-run.py`, `scripts/test-agent-run.py` | none |
| T-37 copy pstack no-prose (criterion 11) | `skills/no-prose/**` | none |
| T-38 trim LEAD.md and AGENTS.md, rule table (criteria 1, 2, 6-10) | LEAD.md (both), `procedures/**`, `AGENTS.md` (both), `docs/lead-rules.md`, `scripts/test-lead-rules.py`, `scripts/test-plan.py`, `scripts/test-install.sh` | none |
Lead: `docs/decisions.md`, `docs/lead-trim-results.md`, criterion 12, real-result check.

## Tests
- T-35: new `test-plan.py` case runs plan.py and `--brief` on a `feat/T-1` branch: exit 2, message names
  `feature/<name>`; a `feature/x` branch still plans.
- T-36: new `test-agent-run.py` cases: a worktree outside the project's parent folder is refused with
  the expected path; a builder whose brief has a `missing` line is refused and the line is printed; a
  complete brief starts the agent. Existing fixtures get a TASKS.md, claims and spec.
- T-37: `test-check-upstream.py` already checks every `skills/*/UPSTREAM.md` (around line 85); it
  must pass with `no-prose` added.
- T-38: `test-lead-rules.py` (criteria 2, 8); updated text checks in `test-plan.py` and
  `test-install.sh` find moved text in procedures.

## Threat model (critical only)
What could go wrong, and which check catches it.
