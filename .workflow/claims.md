# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-71 | docs/full-self-coding-results.md, docs/full-self-coding-reading-list.png
T-74 | scripts/test-route.py, scripts/test-plan.py
