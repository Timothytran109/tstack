# Spec: claim enforcement hardening (T-11)

Parent plan: `docs/specs/reliability-adaptive.md`, section 1a. Critical zone: Sol high builds, Claude reviews.

## Goal
A builder on `feat/<task-id>` cannot widen its own claim, and a missing claims file blocks instead of warning.
The lead can check a whole branch, including commits that skipped the hook.

## Acceptance criteria
`sh scripts/test-hooks.sh` prints `0 failed`. It has 13 old cases and 10 new ones (written by the lead;
do not edit the test file). Concretely:
1. On `feat/*`, globs come from the committed file: `git show HEAD:.workflow/claims.md`. The working-tree
   copy is never read, whether edited, staged or deleted.
2. On `feat/*`, a staged change of any kind (add, modify, delete, rename from or to) to
   `.workflow/claims.md` is blocked, whatever the claims say. Message: only the lead edits claims, on the
   feature branch.
3. On `feat/*`, if `HEAD` has no `.workflow/claims.md` (or there is no `HEAD` yet), block with a message
   telling the lead to commit the claims on the feature branch before creating the worktree.
4. New mode: `sh <hook> --check-range <base>`.
   - Exit 2 with a message if the current branch is not `feat/*`, or `<base>` is not a valid commit.
   - Claims come from `git show <base>:.workflow/claims.md`; if missing, exit 1.
   - Files: `git diff --name-only --no-renames --diff-filter=ACMD <base>...HEAD`, one per line
     (names with spaces and non-ASCII names must work, as in the hook today).
   - Exit 1 and list every file outside the task's claim plus `ALWAYS`, and any change to
     `.workflow/claims.md`. Exit 0 otherwise.
   - Ignores `SKIP_CLAIMS` and `ALLOW_MAIN` (it is a check, not a hook).
5. Unchanged: main/master commit block, `ALLOW_MAIN=1` and `SKIP_CLAIMS=1` in hook mode, the `ALWAYS`
   line, glob matching (`dir/` means everything under it), the "no claim for <id>" block, POSIX `sh` only.

## Out of scope
`hooks/pre-push`, the claims file format, `.githooks/` in this repo (updated after merge by `install.sh update`).

## Folders and zones
Claim: `hooks/pre-commit` only. Critical zone.

## Threat model
- Builder edits `claims.md` in its worktree to add files: caught by reading `HEAD` (1) and blocking staged claims edits (2).
- Builder deletes `claims.md` so the hook skips: caught by (1) and (3).
- Builder or lead commits with `--no-verify`: caught by `--check-range` before review and merge (4).
- Builder commits a claims edit with `--no-verify`, then later commits rely on it: `--check-range` reads
  claims at `<base>`, not at `HEAD`, and flags the claims change.
- Not covered: a human with `SKIP_CLAIMS=1`, server-side pushes (needs branch protection).

## Done when
`sh scripts/test-hooks.sh && python3 scripts/test-statusline.py && python3 scripts/test-usage.py && python3 scripts/test-route.py && sh scripts/test-install.sh`
passes except the `update` cases in `test-install.sh`, which belong to T-12.
