# Spec: check copilot-estimate.sh against Copilot CLI 1.0.123

## Goal
`scripts/copilot-estimate.sh` says it is untested against the installed Copilot CLI. Check its flags
against `copilot --help` (CLI 1.0.123) and fix what does not match.

## Acceptance criteria
1. Every flag the script passes (`--agent`, `-p`, `--deny-tool` and the tool names `write` and
   `shell`) is checked against `copilot --help` output. Any flag or tool name that does not exist is
   corrected.
2. The script's header comment states what was checked, with the CLI version, and what was not
   (an end-to-end run), instead of "UNTESTED".
3. The script fails with a clear message if `copilot` is not installed, or if the spec file passed
   does not exist, before calling Copilot.
4. POSIX-compatible bash, no new dependencies.

## Folders and zones
`scripts/copilot-estimate.sh` only. Not a critical zone. Out of scope: changing the estimator agent.

## Done when
`bash -n scripts/copilot-estimate.sh` passes; running it with a missing file prints the message and
exits non-zero; the lead runs it once on a real spec (read-only, write and shell denied) and records
the result.
