# Multiagent workflow

Claude is a thin lead. Codex builds most tasks. Copilot estimates and does cheap first-pass review.
Each role exists on both the Claude and Codex side so a task can switch providers unchanged.

## Layout
- `agents/claude/` software-engineer, data-engineer, reviewer, rescuer, explainer (Markdown)
- `agents/codex/` the same five roles (TOML, model IDs filled from `config/models.env`)
- `agents/copilot/` read-only estimator and first-pass reviewer
- `templates/project/` AGENTS.md, CLAUDE.md, claims, tasks, handoff, spec template
- `hooks/` git hooks: no commits or pushes to main, commits stay inside the task's claim
- `config/` model IDs, Claude settings snippet (pin Sonnet, deny `--no-verify` and `.env` reads)
- `scripts/` models-check, copilot-estimate (untested)

## Use
```
./install.sh global            # agents into ~/.claude, ~/.codex, ~/.copilot
./install.sh project ~/code/x  # templates and hooks into a project (needs git init)
./scripts/models-check.sh      # every ~2 weeks
```
After `project`, commit `.githooks/`, `.agents/` and `AGENTS.md` on main (`ALLOW_MAIN=1 git commit`)
before creating worktrees. Hooks only run in a worktree if they are committed.
On Windows use Git Bash and `./install.sh global --copy`.

## Rules in short
- One feature branch per feature; one `feat/<task-id>` branch per task. Agents never touch main.
- Each task lists its files in `.agents/claims.md`; the pre-commit hook enforces it.
- Opus, Astra and real data always need your approval. Merging needs your approval.
- Codex reviewers are read-only by how Codex is launched (`sandbox_mode` in the agent file is ignored).

## Not built yet
Phase 2: usage readers (Claude statusline, Codex session logs), the decision card, the 30% rule.
Phase 4: Copilot estimator calibration from the per-task log.

## Unverified
Whether `/codex:rescue` can target a named Codex agent (research says no; paste role text into the task).
Copilot flags in `scripts/copilot-estimate.sh`. Astra's exact model ID (see `codex debug models`).
