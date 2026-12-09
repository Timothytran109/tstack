# Spec: safe update of installed projects (T-12)

Parent plan: `docs/specs/reliability-adaptive.md`, section 1c. Critical zone: Sol high builds, Claude reviews.

## Goal
`./install.sh update <dir> [--dry-run]` brings an installed project up to date without losing the
project's own edits or data.

## Acceptance criteria
`sh scripts/test-install.sh` prints `0 failed` (4 old cases, 1 sync case and the update cases written by the
lead; do not edit the test file). Behavior:
1. Needs `<dir>/.git` and `<dir>/.workflow/`; otherwise exit 1 with "run ./install.sh project first".
2. Managed files: `.workflow/LEAD.md`, `docs/specs/SPEC-TEMPLATE.md`, `.githooks/pre-commit`,
   `.githooks/pre-push`, `.workflow/log.csv`. If `git -C <dir> status --porcelain -- <managed files>`
   shows anything, list those files, exit 2 and change nothing (dry run too).
3. Workflow-owned files (sources: `templates/project/.workflow/LEAD.md`,
   `templates/project/docs/specs/SPEC-TEMPLATE.md`, `hooks/pre-commit`, `hooks/pre-push`):
   - missing: add it. Output `  added <path>`.
   - identical to the source: `  up to date <path>`.
   - identical to any committed version of the source in this repo
     (`git -C "$ROOT" log --format=%H -- <source>`, then `git show <hash>:<source>`): replace it.
     Output `  replaced <path>`. Skip this check when `$ROOT` is not a git checkout.
   - otherwise: keep it, write the source to `<path>.new`, output
     `  kept edited <path>, new version in <path>.new`, and list it again under `Merge by hand:` at the end.
   - Hooks stay executable.
4. Project-owned files (every other file under `templates/project/` except `log.csv`): add if missing,
   otherwise output `  kept <path>` and never write it.
5. `.workflow/log.csv`: missing: add it. Header equal to the template's: `  up to date`. The project's
   header is the template's minus columns at the end: copy the file to `log.csv.bak.<timestamp>`, write
   the template header, add one empty field per missing column to each data row (append commas, keep the
   rest of each row byte for byte), output `  added columns <names> to .workflow/log.csv`. Any other
   header: keep it, list it under `Merge by hand:`.
6. Also set `core.hooksPath .githooks` and the `.gitattributes` line as `project` does. Stage nothing.
7. Exit 3 if anything is listed under `Merge by hand:`, else 0.
8. `--dry-run`: no file, git config or index change; print `  would add|replace|...` lines and end with
   `Dry run: nothing was changed.` Same exit codes.
9. `global` and `project` modes behave exactly as today (the 4 old tests pass).

## Out of scope
Updating `AGENTS.md` or other project-owned files, merging edited files, the `global` mode.

## Folders and zones
Claim: `install.sh`, `SETUP.md` (one line documenting `update`). Critical zone.

## Threat model
- Overwriting a hand-edited LEAD.md or hook: only exact matches to a known version are replaced; others get `.new`.
- Losing log rows: backup first; only the header changes and commas are appended.
- Half-done update: all refusals happen before any write; `set -euo pipefail` stays.
- Wrong folder: requires `.git` and `.workflow/`.
- Weaker hooks installed: the source is this repo's `hooks/`, reviewed before merge.

## Done when
The full test command in `AGENTS.md` passes, and `./install.sh update <scratch clone of this repo> --dry-run`
changes nothing.
