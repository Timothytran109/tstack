# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-63 | .workflow/LEAD.md, templates/project/AGENTS.md, templates/project/.workflow/LEAD.md, AGENTS.md, templates/zone-AGENTS.md, procedures/review.md, procedures/logging.md, procedures/playbooks/feature.md, procedures/playbooks/bug-fix.md, procedures/playbooks/small-change.md, docs/lead-rules.md, docs/decisions.md, docs/project-context.md, README.md, docs/review-small-defects-results.md, docs/specs/review-small-defects.md
T-65 | scripts/plan.py, scripts/test-plan.py
