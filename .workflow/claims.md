# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-78 | scripts/plan.py, scripts/agent-run.py, scripts/test-plan.py, scripts/test-agent-run.py
T-79 | procedures/release.md, procedures/full-self-coding.md, procedures/playbooks/feature.md, .workflow/LEAD.md, templates/project/.workflow/LEAD.md, docs/lead-rules.md, docs/decisions.md, docs/project-context.md, docs/release-gate-results.md
T-80 | scripts/test-plan.py
