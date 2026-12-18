# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-35 | scripts/plan.py, scripts/test-plan.py
T-36 | scripts/agent-run.py, scripts/test-agent-run.py
T-37 | skills/no-prose/
T-38 | .workflow/LEAD.md, templates/project/.workflow/LEAD.md, procedures/, AGENTS.md, templates/project/AGENTS.md, docs/lead-rules.md, scripts/test-lead-rules.py, scripts/test-plan.py, scripts/test-install.sh
