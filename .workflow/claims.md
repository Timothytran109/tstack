# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-76 | benchmarks/khal-trash/**, README.md, docs/project-context.md
T-77 | scripts/builder-guard.py, scripts/test-builder-guard.py, scripts/agent-run.py, scripts/test-agent-run.py, scripts/gen-agents.py, scripts/test-gen-agents.py, roles/builder.md, agents/claude/builder.md, procedures/calling-agents.md, AGENTS.md, docs/decisions.md
