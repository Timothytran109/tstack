# Finished tasks

| ID | What | Owner (provider/model/effort) | Folders | Zone | Done when |
|----|------|-------------------------------|---------|------|-----------|
| T-1 | Usage reader (docs/specs/usage-reader.md) | Codex / gpt-6.2-sol / medium | scripts/usage.py, scripts/test-usage.py, README.md | not critical | Spec "Done when" |
| T-2 | Test that usage.py ignores non-token_count events | claude opus 5.5 (lead; own task) | scripts/ | none | test-usage.py has the case and the full test command passes |
| T-3 | Fix HANDOFF.md and the test commands claude -p may run in LEAD.md | claude opus 5.5 (lead; own task) | .workflow/ templates/project/.workflow/ | none | handoff current; builder and reviewer lines list the three test commands |
| T-4 | Honest dry-run output in install.sh (docs/specs/install-dry-run.md) | codex gpt-6.2-sol high; claude reviewer | install.sh SETUP.md | critical (install.sh) | spec Done when |
| T-5 | Decision card and 30% rule (docs/specs/decision-card.md) | codex gpt-6.2-sol high; claude reviewer | scripts/ README.md | not critical | spec Done when |
| T-6 | LEAD.md: read live Claude usage from the desktop app | claude opus 5.5 (lead; own task) | .workflow/ templates/project/.workflow/ | none | both LEAD.md files say how to read and log it |
| T-7 | route.py: label desktop-app usage figures and take their reset time (decision-card.md rules 9-11) | codex gpt-6.2-sol medium; claude reviewer | scripts/ README.md | not critical | spec rule 11 |
| T-8 | Automated test for the install.sh dry run (docs/specs/install-dry-run-test.md) | codex gpt-6.2-sol medium; claude reviewer | scripts/ | not critical | spec Done when |
| T-9 | Dry run reports the .gitattributes line once (docs/specs/install-dry-run-once.md) | codex gpt-6.2-sol high; claude reviewer | install.sh scripts/ | critical (install.sh) | spec Done when |
| T-10 | Check copilot-estimate.sh against Copilot CLI 1.0.123 (docs/specs/copilot-estimate-check.md) | codex gpt-6.2-sol medium; claude reviewer | scripts/ | not critical | spec Done when |
| T-13 | Adopt PR #24 in this repository | Codex (lead) | .workflow/ .githooks/ docs/specs/ project-log/ AGENTS.md | critical (.githooks/) | The installed hook matches its source, the live task table works with the planner, and all six suites pass |
| T-14 | Fix the post-merge reliability audit findings | Codex (lead) | scripts/ templates/project/ SETUP.md | not critical | Four audit cases covered and all six test suites pass |
| T-15 | Phase 4 calibration records and protocol (docs/specs/phase4-calibration.md) | claude (lead; own task) | docs/specs/ project-log/ | none | spec Done when |
| T-16 | Telemetry library and CLI (docs/specs/phase5-reliability.md T-16) | codex gpt-6.2-sol high; claude reviewer | scripts/ | none (schema) | spec T-16 |
| T-17 | usage.py --compare same-window rule (spec T-17) | claude opus 5.5 (lead; own task); codex reviewer | scripts/ | none | spec T-17 |
| T-18 | Reviewer isolation and review guard (spec T-18) | codex gpt-6.2-sol high; claude reviewer | agents/ scripts/ | none (hard to notice) | spec T-18 |
| T-19 | Installer metadata exclusion and runs.csv migration (spec T-19) | codex gpt-6.2-sol high; claude reviewer | install.sh scripts/ templates/ | install.sh | spec T-19 |
| T-20 | plan.py --archive (spec T-20) | claude sonnet medium; codex reviewer | scripts/ | none | spec T-20 |
| T-21 | Calibration analysis portability (spec T-21) | claude opus 5.5 (lead; own task); codex reviewer | project-log/calibration/ scripts/ | none | spec T-21 |
| T-22 | Execution boundary agent-run.py (spec T-22) | codex gpt-6.2-sol high; claude reviewer | scripts/ | none (hard to notice) | spec T-22 |
| T-23 | Docs and wiring (spec T-23) | claude opus 5.5 (lead; own task); codex reviewer | .workflow/ docs/ templates/ README SETUP AGENTS | none | spec T-23 |
| T-24 | telemetry.py record-run: total-only token figures from tools that report no categories (spec T-24) | claude opus 5.5 (lead; own task); codex reviewer | scripts/ | none | spec T-24 |
| T-25 | agent-run.py must not write scripts/__pycache__ in the workflow checkout (found in final test run) | claude opus 5.5 (lead; own task) | scripts/ | none | test-agent-run.py checks no bytecode is written |
| T-25 | (2026-12-14; ID reused) install.sh installs skills, backs up retired agents (docs/specs/planning-agents-skills.md) | codex/gpt-6.2-sol/high; claude sonnet reviewer | install.sh, scripts/ | install.sh | criteria 1-5, real-result check |
| T-26 | agents cut to builder + reviewer, rescuer instructions in rescue.md (docs/specs/planning-agents-skills.md) | codex/gpt-6.2-sol/high; claude sonnet reviewer | agents/, scripts/, procedures/ | none | criteria 6-10 |
| T-27 | spec, probe, data-engineering skills and new spec template (docs/specs/planning-agents-skills.md) | claude/sonnet/medium | skills/, docs/specs/, templates/ | none | criteria 11-15 |
| T-28 | Roles, generator, researcher agent, retire Copilot (docs/specs/roles-research-guards.md) | codex/gpt-6.2-sol/high | roles agents scripts install.sh | install.sh | test-gen-agents and test-install pass |
| T-29 | Pre-commit lint and dependency rules (docs/specs/roles-research-guards.md) | codex/gpt-6.2-sol/high | hooks .githooks scripts | hooks | test-hooks pass |
| T-30 | agent-run researcher, verifier, web_search (docs/specs/roles-research-guards.md) | codex/gpt-6.2-sol/high | scripts | none | test-agent-run and test-review-guard pass |
| T-31 | Docs for roles and rules (docs/specs/roles-research-guards.md) | codex/gpt-6.2-sol/medium | docs procedures templates | none | test-plan pass |
| T-32 | Probe pass on roles, researcher, guards (docs/specs/roles-research-guards.md) | claude/sonnet/high | scripts | none | failing tests for real defects, or none found |
| T-33 | Hook lint: skip env assignments before the tool name, probe finding (docs/specs/roles-research-guards.md) | codex/gpt-6.2-sol/high | hooks scripts | hooks | probe test passes |
| T-34 | gen-agents: valid TOML for any role body, probe finding (docs/specs/roles-research-guards.md) | codex/gpt-6.2-sol/medium | scripts agents | none | probe test passes |
| T-35 | plan.py refuses a feat/ branch (docs/specs/lead-trim.md) |  | scripts | none | criterion 3; full tests pass |
| T-36 | agent-run.py worktree location and builder brief checks (docs/specs/lead-trim.md) |  | scripts | none | criteria 4, 5; full tests pass |
| T-38 | Trim LEAD.md and AGENTS.md with a rule table (docs/specs/lead-trim.md) |  | .workflow templates procedures docs scripts | none | criteria 1, 2, 6-10, 12; full tests pass |
| T-37 | Copy pstack no-prose skill (docs/specs/lead-trim.md) |  | skills | none | criterion 11; full tests pass |
| T-39 | Put an every-task list back into LEAD.md after the comparison (docs/specs/lead-trim.md) |  | .workflow templates docs | none | criteria 6, 7; full tests pass; rerun of the 2 new Claude runs |
| T-40 | Probe pass on the LEAD.md trim feature (docs/specs/lead-trim.md) |  | scripts | none | criteria 3-5, 8 probed; failing tests for real defects, or none found |
| T-41 | Every-task list: logging and archive apply to direct tasks too (docs/specs/lead-trim.md) |  | .workflow templates docs | none | criteria 6, 7; full tests pass; rerun of the 2 new Claude runs |
| T-42 | Brief missing check from plan.py inputs, probe finding (docs/specs/lead-trim.md) |  | scripts | none | criterion 5; T-40 probe tests pass; full tests pass |
| T-43 | Archive refuses a task with no log rows (docs/specs/log-row-check.md) | claude opus (lead) | scripts | none | criteria 1-5; full tests pass |
| T-44 | agent-run.py shows plan.py stderr on a crash (docs/specs/log-row-check.md) | claude opus (lead) | scripts | none | criterion 7; full tests pass |
| T-45 | Name the archive refusal in LEAD.md, logging.md, lead-rules.md; decision entry (docs/specs/log-row-check.md) | per plan.py | .workflow templates procedures docs | none | criteria 6, 8; full tests pass |
| T-46 | Real-result check and delegation smoke test results (docs/specs/log-row-check.md) | claude opus (lead) | docs | none | criterion 8; real-result checks 1 and 2 |
| T-47 | Probe pass on the log-row check feature (docs/specs/log-row-check.md) | codex sol medium | scripts | none | criteria 1-5, 7 probed; failing tests for real defects, or none found |
| T-48 | agent-run.py: probe finding, planner crash after stdout text (docs/specs/log-row-check.md) | claude opus (lead) | scripts | none | criterion 7; T-47 probe test passes; full tests pass |
| T-49 | Check builder paths at archive (docs/specs/path-override.md) | Codex lead | scripts | none | criteria 1-4, 7 |
| T-51 | Record archive smoke results (docs/specs/path-override.md) | Codex lead | docs | none | criteria 1-3, 7 and real-result check |
| T-50 | Document path overrides and handoff wording (docs/specs/path-override.md) | codex sol medium | docs, procedures, .workflow, templates | none | criteria 5-7 |
| T-52 | Probe visible path override (docs/specs/path-override.md) | claude sonnet medium | scripts | none | all criteria probed, retain only failing defect tests |
| T-53 | Test Codex Git permissions in a disposable linked worktree (docs/specs/permission-parity.md) | Codex lead | docs | none | criterion 1 and stop for Tim |
| T-54 | Builder checkpoints and trusted range checks (docs/specs/permission-parity.md) | codex sol high | scripts/agent-run.py | permissions | criteria 2-4, 9, 10 |
| T-55 | Install Codex deny rules and document permissions (docs/specs/permission-parity.md) | codex sol high | install.sh | permissions | criteria 5-8, 10 |
| T-56 | Record integration evidence and decisions (docs/specs/permission-parity.md) | Codex lead | docs/permission-parity-results.md | none | criteria 1-10 and smoke results |
| T-57 | Clarify review findings and checkpoint scope (docs/specs/permission-parity.md) | Codex lead | docs | none | criteria 3, 6, 8 |
| T-58 | Probe integrated permission parity (docs/specs/permission-parity.md) | claude sonnet medium | scripts | none | all criteria probed using fixtures only |
| T-59 | Refresh Playwright CLI pin (docs/specs/playwright-cli-0.1.27.md) | Codex lead | skills, SETUP.md | none | criteria 1-2 |
| T-60 | Record desktop approval observation (docs/specs/playwright-cli-0.1.27.md) | Codex lead | docs | none | criterion 2 and observed permission results |
| T-61 | Probe Playwright pin consistency (docs/specs/playwright-cli-0.1.27.md) | claude sonnet medium | scripts | none | all criteria probed |
| T-62 | Review, small-change and defect-count checks in plan.py (docs/specs/review-small-defects.md) | claude sonnet high | scripts | none | criteria 1, 2, 5, 7, 9, 13 |
| T-64 | Probe the archive checks (docs/specs/review-small-defects.md) | claude sonnet | scripts | none | all criteria probed that plan.py enforces |
| T-63 | Rule text for the three changes (docs/specs/review-small-defects.md) | claude opus 5.6 (lead) | docs, procedures | none | criteria 3, 4, 6, 8, 10, 11, 12 |
| T-65 | Refuse a small mark on a claim with no file or a folder (docs/specs/review-small-defects.md) | claude opus 5.6 (lead) | scripts | none | criterion 7; full tests pass |
| T-73 | Say that a response returns only named public fields in the security skill, and list the local change | lead | skills/security-and-hardening/ | none | old wording gone, UPSTREAM.md lists four local changes, check-upstream.py still compares the untouched original |
| T-69 | Document the switch, website choice and mode procedure (docs/specs/full-self-coding.md) | codex sol medium | procedures/full-self-coding.md | none | criteria 1-12 |
| T-67 | Read the root AGENTS.md switch and route roles and limits (docs/specs/full-self-coding.md) | codex sol high | scripts/full_self_coding.py | none | criteria 1, 4-9, 13 and fresh-clone regression |
| T-70 | Connect the lead startup instructions (docs/specs/full-self-coding.md) | Codex lead | .workflow/LEAD.md | none | criteria 1, 12, 13 |
| T-68 | Apply code review and delegation rules (docs/specs/full-self-coding.md) | codex sol medium | scripts/plan.py | none | criteria 1, 5-8, 13 |
| T-71 | Record the reading-list trial and routing results (docs/specs/full-self-coding.md) | Codex lead | docs/full-self-coding-results.md | none | criteria 1-13, reading-list app, low ordinary switches to Sonnet and low critical waits |
| T-74 | Probe Full Self-Coding (docs/specs/full-self-coding.md) | Claude (Sol built most of it) | scripts | none | all criteria probed that route.py and plan.py enforce |
| T-75 | Read the mode line only as active Markdown text (docs/specs/full-self-coding.md) | Claude lead | scripts/full_self_coding.py | none | criterion 1; the T-74 probe tests pass |
| T-76 | Add a ready-to-run team test on khal, with its pinned test packages (`benchmarks/khal-trash/`) | claude/opus/medium (cloud chat) | benchmarks/khal-trash/, README.md, docs/project-context.md |  | setup.sh makes a project whose own tests pass; check.py scores 0 of 18 before and 18 of 18 on a finished build; full test command passes |
| T-77 | Fix the confirmed findings from Sol's review of PR 61: a guard that keeps the Claude builder in its task worktree | claude/opus (lead) | scripts/, roles/, agents/claude/, procedures/calling-agents.md, AGENTS.md, docs/decisions.md |  | a live builder is refused an edit in the main checkout and can edit its worktree; full test command passes |
