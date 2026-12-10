# Tasks (move finished tasks to project-log/, keep this file short)

Depends: task IDs that must merge first, comma-separated, or empty. Tier: 0 to 3. Critical: yes or no.
`plan.py` reads this table and `claims.md` to pick each task's execution path.

| ID | What | Depends | Tier | Critical | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|---------|------|----------|-------------------------------|---------|------|-----------|
| T-15 | Phase 4 calibration records and protocol (docs/specs/phase4-calibration.md) |  | 1 | no | claude (lead; own task) | docs/specs/ project-log/ | none | spec Done when |
| T-16 | Telemetry library and CLI (docs/specs/phase5-reliability.md T-16) |  | 2 | yes | codex gpt-6.2-sol high; claude reviewer | scripts/ | none (schema) | spec T-16 |
| T-17 | usage.py --compare same-window rule (spec T-17) |  | 1 | no | claude opus 5.5 (lead; own task); codex reviewer | scripts/ | none | spec T-17 |
| T-18 | Reviewer isolation and review guard (spec T-18) |  | 2 | yes | codex gpt-6.2-sol high; claude reviewer | agents/ scripts/ | none (hard to notice) | spec T-18 |
| T-19 | Installer metadata exclusion and runs.csv migration (spec T-19) |  | 2 | yes | codex gpt-6.2-sol high; claude reviewer | install.sh scripts/ templates/ | install.sh | spec T-19 |
| T-20 | plan.py --archive (spec T-20) |  | 1 | no | claude sonnet medium; codex reviewer | scripts/ | none | spec T-20 |
| T-21 | Calibration analysis portability (spec T-21) |  | 1 | no | claude opus 5.5 (lead; own task); codex reviewer | project-log/calibration/ scripts/ | none | spec T-21 |
| T-22 | Execution boundary agent-run.py (spec T-22) | T-16, T-18, T-19 | 2 | yes | codex gpt-6.2-sol high; claude reviewer | scripts/ | none (hard to notice) | spec T-22 |
| T-23 | Docs and wiring (spec T-23) | T-16, T-17, T-18, T-19, T-20, T-21, T-22 | 1 | no | claude opus 5.5 (lead; own task); codex reviewer | .workflow/ docs/ templates/ README SETUP AGENTS | none | spec T-23 |
| T-24 | telemetry.py record-run: total-only token figures from tools that report no categories (spec T-24) | T-16 | 1 | no | claude opus 5.5 (lead; own task); codex reviewer | scripts/ | none | spec T-24 |
