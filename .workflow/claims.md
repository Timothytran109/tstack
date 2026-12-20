# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-43 | scripts/plan.py, scripts/test-plan.py
T-44 | scripts/agent-run.py, scripts/test-agent-run.py
T-45 | .workflow/LEAD.md, templates/project/.workflow/LEAD.md, procedures/logging.md, docs/lead-rules.md, docs/decisions.md
T-46 | docs/log-row-check-results.md
