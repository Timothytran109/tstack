# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-47 | scripts/test-plan.py, scripts/test-agent-run.py
T-48 | scripts/agent-run.py, scripts/test-agent-run.py
