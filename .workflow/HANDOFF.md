# Multi-agent workflow handoff

## Current state

PR (c), planning, agents and skills, is built on `feature/planning-agents-skills` and open as a PR to
`main` (not merged; Tim approves the merge). Spec: [docs/specs/planning-agents-skills.md](../docs/specs/planning-agents-skills.md).
Phases 4, 5 and 7 and PRs (a) and (b) are merged; see `docs/project-context.md`.

What PR (c) changes:
- Spec template: user's sections (goal, acceptance criteria, real-result check, out of scope,
  constraints, maturity, run settings, assumptions, open questions) and lead's sections, marked by owner.
- Agents 8 to 4: `builder` (was `software-engineer`; the Claude one has `Skill` in its tools) and
  `reviewer` per provider. The data-engineer agents became the `data-engineering` skill; the rescuer
  agents became the `## Rescuer instructions` section of `procedures/rescue.md`, which
  `agent-run.py --role rescuer` sends with the builder. The Copilot estimator is in `agents/retired/`.
- `skills/`: `spec` (planning; not `plan`, which collides in both tools), `probe`, `data-engineering`.
  `install.sh global` links them into `~/.claude/skills` and `~/.agents/skills` (copies on Windows),
  and backs up retired installed agents to `.bak.<timestamp>`.
- `LEAD.md`: run `spec` when a feature has no spec; a probe pass once per feature.

## Next steps
1. Tim reviews and merges the PR.
2. Tim installs Matt Pocock's skills plugin in Codex (`$spec` stops with "install Matt Pocock's skills
   plugin" until then), then runs `install.sh global` from `main`.
3. Phase 6, real-project evaluation:
   - Run `install.sh update <project>` on each real project, commit the migrated `log.csv` and
     `runs.csv`, merge `LEAD.md.new` and the spec template by hand where edited, and copy the new
     `AGENTS.md` sections from the template.
   - Decide with Tim how many tasks and which projects. Do not expand the Phase 4 calibration set.

## Known limitations (verified 2026-12-14 unless dated)
- `claude -p` builders run through `agent-run.py` cannot run Bash test commands without approval
  (T-27's builder wrote files but could not test or commit; the lead did). Codex builders were not
  affected.
- `codex exec` waits on stdin when started from a background shell; pass `</dev/null`.
- Skills loading in headless runs was checked with project-level skills only; user-level folders are
  assumed to behave the same (`/spec` was checked in both CLIs at project level).
- `scripts/copilot-estimate.sh` needs the retired estimator agent.
- Task ID T-25 was used twice (2026-12-10 and 2026-12-14); rows are told apart by date. Check
  `project-log/tasks.md` before picking the next ID.
- From 2026-12-10: Claude Agent-tool subagents report one token total; a Claude builder started with
  the Agent tool and `isolation: worktree` gets a worktree from the default branch; the review guard
  detects changes but does not prevent them; Codex session logs are not a documented format;
  `plan.py --archive` is not safe to run twice at once; Claude readings from `usage.py` go stale
  outside a terminal Claude Code session.

## Context for the next lead
- Read AGENTS.md and LEAD.md before acting. Get Tim's approval before merging to `main`.
- Task worktrees `../Multiagent-workflow-T-25` to `-T-27` (and older `-T-16` to `-T-24`) can be
  removed after the PR merges.
