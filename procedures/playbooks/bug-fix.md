# Playbook: bug fix (lead only)

1. Reproduce before delegating: a failing test or command that shows the bug. Fill the spec's `Bug`
   section (current, expected, unchanged); `plan.py --brief` puts it in the brief.
   If you cannot reproduce it, say so to the user and stop; do not guess at a fix.
2. Builder prompt: ask for Matt Pocock's `diagnosing-bugs` skill when the cause is not obvious. For other
   skills, see [skills for the builder](feature.md#skills-for-the-builder).
   For lookup triggers during planning or after a builder report, follow [research for a task](feature.md#research-for-a-task).
3. Verification: the reproduction fails before the fix and passes after it, and the `Unchanged`
   behavior still holds. Keep the outputs.
4. If you know which logged task caused the bug, add one to `defects_later` in its last `log.csv` row,
   unless a probe already counted this defect
   ([how to count](../logging.md#defects-found-later)). If you do not know, change nothing.
5. If this kind of bug has happened before in this project, suggest the user run `/correct`
   (`$correct` in Codex) after the merge, so a check stops it next time.
