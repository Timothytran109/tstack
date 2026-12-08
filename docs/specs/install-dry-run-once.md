# Spec: the dry run reports the .gitattributes line once

## Goal
`./install.sh project <dir> --dry-run` prints both `[dry-run] add '<line>' to <file>` and
`  would add '<line>' to <file>` for the same step. Print only the `would add` line.

## Acceptance criteria
1. In `ensure_line`, the dry run prints exactly one line for a missing line: `  would add '<line>' to <file>`.
2. Real runs: output and files byte-for-byte the same as before.
3. Dry runs still change nothing (`sh scripts/test-install.sh` passes).
4. `scripts/test-install.sh` gains one check: in the project dry run, the `would add` line for
   `.githooks/* text eol=lf` appears exactly once, and no `[dry-run] add '` line appears.

## Folders and zones
`install.sh` (critical zone), `scripts/test-install.sh`.

## Threat model (critical zones only)
- The real run stops adding the line, or adds it twice: caught by comparing real-run output and the
  resulting `.gitattributes` before and after the change, in temporary folders.
- The dry run starts writing `.gitattributes`: caught by `scripts/test-install.sh`.

## Done when
The full test command passes, and the real-run comparison in the threat model shows no difference.
