# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-53 | docs/permission-parity-results.md
T-54 | scripts/agent-run.py, scripts/test-agent-run.py, roles/builder.md, agents/claude/builder.md, agents/codex/builder.toml, AGENTS.md, templates/project/AGENTS.md, procedures/calling-agents.md, procedures/rescue.md, README.md, scripts/test-gen-agents.py
T-55 | install.sh, config/codex*, scripts/test-install.sh, scripts/test-permissions.py, scripts/setup-codex-permissions.py, SETUP.md, docs/permissions.md
T-56 | docs/permission-parity-results.md, docs/decisions.md
