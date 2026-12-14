# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-25 | install.sh, scripts/test-install.sh
T-26 | agents/, scripts/agent-run.py, scripts/test-agent-run.py, procedures/rescue.md, procedures/calling-agents.md
T-27 | skills/, docs/specs/SPEC-TEMPLATE.md, templates/project/docs/specs/SPEC-TEMPLATE.md, scripts/test-plan.py
