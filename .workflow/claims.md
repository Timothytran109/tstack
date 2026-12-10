# Claims: one line per task, format `TASK-ID | glob, glob`
# Lines starting with # are ignored. The git pre-commit hook reads this file.
# A directory ending in / matches everything under it. ALWAYS applies to every task.
# Example:
# T-12 | src/shop/**, tests/shop/**
ALWAYS | .workflow/HANDOFF.md, project-log/
T-2 | scripts/test-usage.py
T-3 | .workflow/LEAD.md, templates/project/.workflow/LEAD.md
T-4 | install.sh, SETUP.md
T-5 | scripts/route.py, scripts/test-route.py, README.md
T-6 | .workflow/LEAD.md, templates/project/.workflow/LEAD.md
T-7 | scripts/route.py, scripts/test-route.py, README.md
T-8 | scripts/test-install.sh
T-9 | install.sh, scripts/test-install.sh
T-10 | scripts/copilot-estimate.sh
T-13 | .workflow/TASKS.md, .workflow/LEAD.md, .workflow/log.csv, .workflow/runs.csv, .githooks/pre-commit, docs/specs/SPEC-TEMPLATE.md, AGENTS.md
T-14 | scripts/plan.py, scripts/test-plan.py, scripts/test-install.sh, templates/project/.workflow/TASKS.md, templates/project/project-log/tasks.md, SETUP.md, .workflow/log.csv, .workflow/runs.csv
T-15 | docs/specs/phase4-calibration.md, docs/phase4-results.md
T-16 | scripts/telemetry.py, scripts/test-telemetry.py
T-17 | scripts/usage.py, scripts/test-usage.py
T-18 | agents/claude/reviewer.md, agents/codex/reviewer.toml, scripts/review-guard.py, scripts/test-review-guard.py
T-19 | install.sh, scripts/test-install.sh, scripts/test-plan.py, templates/project/.workflow/runs.csv, templates/project/.workflow/log.csv
T-20 | scripts/plan.py, scripts/test-plan.py
T-21 | project-log/calibration/, scripts/test-calibration.py
T-22 | scripts/agent-run.py, scripts/test-agent-run.py
T-23 | .workflow/LEAD.md, templates/project/.workflow/LEAD.md, .workflow/TASKS.md, .workflow/log.csv, .workflow/runs.csv, AGENTS.md, templates/project/AGENTS.md, README.md, SETUP.md, docs/phase4-results.md, docs/specs/phase5-reliability.md, docs/decisions.md
T-24 | scripts/telemetry.py, scripts/test-telemetry.py
