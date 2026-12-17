# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-28 | roles/, scripts/gen-agents.py, scripts/test-gen-agents.py, agents/, install.sh, scripts/test-install.sh
T-29 | hooks/pre-commit, .githooks/pre-commit, scripts/test-hooks.sh
T-30 | scripts/agent-run.py, scripts/test-agent-run.py, scripts/review-guard.py, scripts/test-review-guard.py, scripts/telemetry.py, scripts/test-telemetry.py
T-31 | README.md, SETUP.md, procedures/calling-agents.md, procedures/review.md, procedures/playbooks/, docs/specs/SPEC-TEMPLATE.md, templates/project/docs/specs/SPEC-TEMPLATE.md, templates/project/AGENTS.md, scripts/test-plan.py
