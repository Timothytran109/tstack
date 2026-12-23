# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-67 | scripts/full_self_coding.py, scripts/route.py, scripts/test-route.py
T-68 | scripts/plan.py, scripts/test-plan.py
T-69 | templates/project/AGENTS.md, procedures/full-self-coding.md, SETUP.md, docs/lead-rules.md, docs/decisions.md
T-70 | .workflow/LEAD.md, templates/project/.workflow/LEAD.md
T-71 | docs/full-self-coding-results.md, docs/full-self-coding-reading-list.png
T-73 | skills/security-and-hardening/SKILL.md, skills/security-and-hardening/UPSTREAM.md
