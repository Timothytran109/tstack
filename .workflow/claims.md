# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-33 | hooks/pre-commit, .githooks/pre-commit, scripts/test-hooks.sh
T-34 | scripts/gen-agents.py, scripts/test-gen-agents.py, agents/codex/, scripts/agent-run.py, scripts/test-agent-run.py
