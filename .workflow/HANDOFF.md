# Handoff (overwrite after each task, do not append)

Task: T-7 route.py labels desktop-app usage figures and takes their reset time (decision-card.md rules 9-11)
State: done. Codex Sol medium built (its sandbox could not run the tests; the lead ran them: all pass). Claude reviewer PASS. Merged into feature/route-app-usage; LEAD.md step 6 updated to use the new flags.
Branch / last commit: feature/route-app-usage (see git log).
Next step: T-8 automated test for the install.sh dry run.
Gotchas: Claude figures from the desktop app usage tool. Codex exec's workspace-write sandbox blocks mktemp in /var/folders, so Codex builders cannot run test-hooks.sh; the lead runs the tests.
