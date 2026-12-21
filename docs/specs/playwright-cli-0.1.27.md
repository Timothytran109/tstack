# Spec: Playwright CLI 0.1.27

## Goal
Update the pinned Microsoft Playwright CLI and its copied skill to 0.1.27.

## Acceptance criteria
1. Setup and upstream metadata pin `@playwright/cli@0.1.27`. The skill and license match the package.
2. The live upstream check reports Playwright current and the full project tests pass.

## Real-result check
Run 0.1.27 in a disposable project, generate the skill, compare files and rerun the upstream check.

## Out of scope
Machine-wide installation, browser downloads and unrelated updates.

## Constraints
Preserve upstream content and the existing checker format.

## Maturity
Standard.

## Run settings
Report at completion. Economy pace, learning off, cached web.

## Assumptions
Use the exact requested release.

## Open questions
None.

## Relevant files
See `skills/playwright-cli/UPSTREAM.md` and `scripts/check-upstream.py`.

## Depends on
None.

## Interfaces and contracts
Keep the `- Check: npm` line readable by the existing checker.

## Tasks and claims
See the task plan for the pin and desktop observation.

## Tests
Compare generated files and run the AGENTS.md command.
