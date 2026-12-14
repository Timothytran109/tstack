# Spec: planning, agents and skills (PR c)

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Finish the 2026-12-14 design: a spec template with the per-project settings, agents cut from 8 to 4
(one builder and one read-only reviewer per provider), and our own skills (`spec`, `probe`,
`data-engineering`) kept in this repo and installed into Claude Code and Codex.

## Acceptance criteria
T-25 (installer, critical zone):
1. `install.sh global` installs every folder `skills/<name>/` (one that has a `SKILL.md`) into
   `~/.claude/skills/<name>` and `~/.agents/skills/<name>`: a symlink to the repo folder, or a copy
   with `--copy` and on Windows (Git Bash), the same rule as agent files. Re-running reports
   "up to date"; an existing different entry is moved to `<name>.bak.<timestamp>`, never overwritten.
2. `install.sh global` installs agents from `agents/claude/*.md` and `agents/codex/*.toml` only (after
   T-26 that is `builder` and `reviewer`), and Copilot agents from `agents/copilot/*.md` (after T-26
   that is `explainer` only).
3. `install.sh global` moves these retired installed files to `<file>.bak.<timestamp>` when present:
   `~/.claude/agents/{software-engineer,data-engineer,rescuer}.md`,
   `~/.codex/agents/{software-engineer,data-engineer,rescuer}.toml`,
   `~/.copilot/agents/estimator.agent.md`. It reports each one; a missing file is not an error.
4. `--dry-run` changes nothing (the existing "global dry run leaves HOME empty" check still passes,
   and a new one covers a HOME that has retired agents and existing skills).
5. The usage text at the top of `install.sh` names skills.

T-26 (agents and agent-run.py):
6. `agents/claude/` holds `builder.md` and `reviewer.md`; `agents/codex/` holds `builder.toml` and
   `reviewer.toml`. `builder` is today's `software-engineer` renamed (name, description, text that
   names it). The Claude `builder.md` adds `Skill` to its `tools` (without it an agent with a `tools`
   list cannot load skills; checked 2026-12-14). The reviewer gets no `Skill`. The data and rescuer
   agent files are deleted (their content moves, see 7 and 8).
   `agents/copilot/estimator.agent.md` moves to `agents/retired/`.
7. `procedures/rescue.md` has a section `## Rescuer instructions` holding only the rescuer's own rules
   (diagnose first, reproduce, minimal fix inside the claim, never commit for Codex, options when the
   spec is wrong, `ESCALATE: Opus|Astra`, end with a Diagnosis section and the Task Report). The
   lead's steps stay in the other sections.
8. `agent-run.py --role rescuer` runs the builder agent (Codex: `builder` instructions; Claude:
   `--agent builder`) and puts the text of that section, and nothing else from `rescue.md`, at the
   start of the prompt. If the section is missing or empty, it exits non-zero with a clear message.
9. `agent-run.py` defaults: Codex builder uses `agents/codex/builder.toml`. No `--skill` option: the
   lead names the skill in the prompt (see "Interfaces and contracts"). `--agent data-engineer` is
   gone from the procedures.
10. `procedures/calling-agents.md` and `procedures/rescue.md` match the new names and calls.

T-27 (skills and spec template):
11. `skills/spec/SKILL.md`: the planning skill described in `docs/project-context.md` (Planning).
    Skips the interview for small, clear tasks. Otherwise runs the `grilling` skill in rounds
    (numbered questions, each with a recommended answer), looks facts up itself, stops when the
    acceptance criteria are testable and no open question changes design, cost or risk. It first checks
    that a `grilling` skill is available and, if not, stops with: install Matt Pocock's skills plugin.
    It writes only the user's sections of `docs/specs/<feature>.md` from the template. It asks about a
    setting (maturity, check-in level, pace, learning, models) only when the request leaves it unclear.
    Planning approval: explicit for substantial new projects, conditional for routine work.
12. `skills/probe/SKILL.md`: once per feature, on the integrated feature branch, the other provider
    tries to break the result and writes failing tests only, never fixes. Checklists for data,
    software and applications. Off for prototypes. Output: the failing tests plus a short report
    (what was tried, what failed, what held).
13. `skills/data-engineering/SKILL.md`: today's data-engineer rules (no real data or credentials,
    reversible migrations, idempotent replay-safe loads, flag contract changes, validate a normal run, a
    failure or retry path and a downstream contract edge, report row counts or sample output).
14. Each `SKILL.md` has `name` (equal to its folder name) and `description` frontmatter, which both
    Claude Code and Codex read. `spec` sets `disable-model-invocation: true` (run only when asked).
    Each is short and written for an agent.
15. `docs/specs/SPEC-TEMPLATE.md` and `templates/project/docs/specs/SPEC-TEMPLATE.md` are identical
    and have, marked by owner: user's sections Goal, Acceptance criteria, Real-result check, Out of
    scope, Constraints, Maturity, Run settings (check-in level, pace, learning, models), Assumptions,
    Open questions; lead's sections Relevant files, Depends on, Interfaces and contracts, Tasks and
    claims (folders and critical zones), Tests, Threat model (critical only). `plan.py --brief` still
    finds Acceptance criteria, Relevant files, Depends on and Tests.

## Real-result check
- T-25: run `install.sh global` with a temporary HOME that holds retired agents and one existing
  different skill entry; show the tree of installed skills and agents, the `.bak` files, then a second
  run reporting "up to date". Then a `--dry-run` on a fresh temporary HOME leaves it empty.
- T-26: run `agent-run.py` for a rescuer with a stub `codex`/`claude` on PATH and show the prompt it
  received starts with the rescuer instructions and contains none of the lead's steps.
- T-27: `plan.py --brief` on a task whose spec uses the new template shows no `missing` line; in a
  fresh Claude Code session `/spec` appears and its skill reports `grilling` present.

## Out of scope
Phase 6 rollout to real projects; the hardcoded `~/Projects/Multiagent-workflow` path; Copilot roles;
changes to hooks; `install.sh update` behavior for projects (template files already update through it).

## Constraints
No new dependencies. Keep instructions short. `install.sh` must keep working in Git Bash on Windows
(copies there).

## Maturity
standard

## Run settings
Check-in level: lead decides within the plan the user approved on 2026-12-14; merge needs the user.
Pace: quality first. Learning: off. Models: critical task Sol high builds, Claude reviews; others
by the lead's rules.

## Assumptions
- Claude Code reads user skills from `~/.claude/skills/<name>/SKILL.md` and follows symlinks
  (code.claude.com/docs/en/skills, checked 2026-12-14).
- Codex reads user skills from `~/.agents/skills/<name>/SKILL.md` and follows symlinks
  (developers.openai.com/codex/skills, checked 2026-12-14). Codex 0.174.0 on the Mac.
- Matt Pocock's skill is named `grilling` (Claude plugin `mattpocock-skills`).

## Open questions
None that change design, cost or risk.

## Relevant files
`install.sh`, `scripts/test-install.sh`, `scripts/agent-run.py`, `scripts/test-agent-run.py`,
`procedures/rescue.md`, `procedures/calling-agents.md`, `agents/`, `docs/project-context.md`
(Requirements and Planning), `docs/decisions.md` (2026-12-14 entries), `scripts/plan.py`
(`spec_sections`, `brief`), `scripts/test-plan.py`.

## Depends on
None. The three tasks run in parallel with no shared files.

## Interfaces and contracts
- Skill folder: `skills/<name>/SKILL.md` with YAML frontmatter `name`, `description`; extra files
  allowed. The installer treats each folder as one unit.
- Rescuer instructions: the text between `## Rescuer instructions` and the next `## ` heading (or end
  of file) in `procedures/rescue.md`. T-26 writes the section and the reader.
- Skills in headless runs: both CLIs load installed skills on their own, so the lead asks for one in
  the prompt ("use the data-engineering skill"; Codex also accepts `$data-engineering`). Checked
  2026-12-14 in a scratch repo with project-level skills: `codex exec` (0.174.0) used the skill when
  asked implicitly and with `$name`; `claude -p` (2.1.347) did, also with `--agent`, but only when the
  agent's `tools` list includes `Skill`. User-level folders are assumed to behave the same; the T-27
  real-result check confirms it after install.

## Tasks and claims
- T-25 (critical, tier 2): `install.sh`, `scripts/test-install.sh`.
- T-26 (tier 2): `agents/**`, `scripts/agent-run.py`, `scripts/test-agent-run.py`,
  `procedures/rescue.md`, `procedures/calling-agents.md`.
- T-27 (tier 1): `skills/**`, `docs/specs/SPEC-TEMPLATE.md`,
  `templates/project/docs/specs/SPEC-TEMPLATE.md`, `scripts/test-plan.py`.
- Lead, after merge: `README.md`, `SETUP.md`, `docs/project-context.md`, `docs/decisions.md`,
  `.workflow/HANDOFF.md`.
Critical zone: `install.sh`.

## Tests
- T-25: `scripts/test-install.sh` gains checks for criteria 1 to 4, all with a temporary HOME.
- T-26: `scripts/test-agent-run.py` covers the builder default, the rescuer prompt (section only), and
  the missing-section error.
- T-27: `scripts/test-plan.py` checks both templates are identical and hold the new headings.

## Threat model (critical only)
- Installer overwrites a user's own skill or agent: every replacement goes to `.bak.<timestamp>`; test
  with an existing different entry.
- Installer deletes or moves a file it does not own: only the exact retired paths in criterion 3 are
  touched; test that an unrelated agent file stays.
- Dry run writes to HOME: covered by the empty-HOME check.
- A symlink in HOME redirects writes (e.g. `~/.agents/skills` itself a link): `mkdir -p` and `ln -s`
  follow links as today for agents; no new risk beyond the existing agent install. Note it in the
  review.
