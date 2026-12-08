# Spec: honest dry-run output in install.sh

## Goal
`./install.sh global --dry-run` and `./install.sh project <dir> --dry-run` must say what they would do,
not report it as done. Today they print "installed", "added", "rendered" and "backing up existing"
for steps that did not happen.

## Acceptance criteria
1. With `--dry-run`, every status line about a file says it would happen, for example
   `  would install <path>`, `  would back up existing <path>`, `  would render <path>`,
   `  would add <path>`, `  would add '<line>' to <file>`. No line says "installed", "added",
   "rendered" or "backing up" as done.
2. With `--dry-run`, the script changes nothing on disk: no files, links, folders, git config or git
   index entries are created, moved or changed. The `[dry-run] <command>` lines stay as they are.
3. With `--dry-run`, the closing "Next:" and "IMPORTANT:" notes start with one line saying
   `Dry run: nothing was changed.`
4. Without `--dry-run`, output and behavior are byte-for-byte the same as before for the same input.
5. "up to date" and "kept existing" lines stay as they are in both modes (they report facts, not
   actions).
6. `SETUP.md` line for `./install.sh global --dry-run` no longer needs its warning comment; change it
   to `# prints only; changes nothing`.

## Out of scope
Any other change to install.sh behavior, flags, or messages. New dependencies.

## Interfaces and contracts
None. Output text only; no other script parses install.sh output (checked with grep).

## Folders and zones
`install.sh` (critical zone), `SETUP.md`.

## Threat model (critical zones only)
- A dry run that changes something (for example `render_codex` or `ensure_line` doing real writes):
  caught by running both dry runs against a temporary HOME and a temporary git repo and comparing a
  file listing and `git config --list` / `git status` before and after.
- A real run whose behavior changes: caught by running the real install into a temporary HOME and
  repo before and after the change and diffing the output and the resulting files.
- Bash differences: the script must keep working on macOS bash 3.2 and Git Bash (no bash 4 features).

## Done when
- `sh scripts/test-hooks.sh && python3 scripts/test-statusline.py && python3 scripts/test-usage.py` passes.
- `bash -n install.sh` passes.
- The two checks in the threat model pass on the Mac, with temporary folders only.
