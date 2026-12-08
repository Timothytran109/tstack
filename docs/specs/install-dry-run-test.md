# Spec: automated test for the install.sh dry run

## Goal
A test that fails if `./install.sh ... --dry-run` changes anything or reports a step as done.
Guards the behavior from `docs/specs/install-dry-run.md`.

## Acceptance criteria
1. New `scripts/test-install.sh` (POSIX sh, like `scripts/test-hooks.sh`): prints `ok    <case>` or
   `FAIL  <case>` per case and a final `<n> failed` line; exits 1 if any case failed.
2. It works only in a new temporary folder (removed on exit) with `HOME` pointed at a fresh empty
   folder inside it and a fresh `git init` repo inside it. It never touches the real HOME or repo.
3. Cases:
   - global dry run exits 0, creates nothing under the temporary HOME, and prints
     `Dry run: nothing was changed.`;
   - project dry run exits 0 and leaves the repo's file list, `git config --local --list` and
     `git status --porcelain` unchanged, and prints `Dry run: nothing was changed.`;
   - neither dry run prints a line starting with `  installed `, `  added `, `  rendered ` or
     `  backing up `;
   - a real global run into the temporary HOME then a dry run over it prints `up to date` lines and
     no `would` line for unchanged files (sanity check that the real path still works).
4. Standard tools only (sh, find, sort, git, grep, diff). Runs on macOS and Git Bash.

## Folders and zones
`scripts/test-install.sh` only. Not a critical zone (install.sh is read, not changed).
The lead adds it to the AGENTS.md test command and the LEAD.md allowed tools.

## Done when
`sh scripts/test-install.sh` passes on the Mac, and fails if the `status` helper in a temporary copy
of install.sh is changed to always print the done form.
