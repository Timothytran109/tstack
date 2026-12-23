# Playbook: data pipeline change (lead only)

1. Check the critical list in `LEAD.md`: deletes, backfills, schema changes and changed joins,
   dedupes or totals are critical.
2. Builder prompt: ask for the `data-engineering` skill. For other skills, see
   [skills for the builder](feature.md#skills-for-the-builder).
   For lookup triggers during planning or after a builder report, follow [research for a task](feature.md#research-for-a-task).
3. Real result on fixture data, with the outputs kept: row counts before and after each changed join,
   key uniqueness after a dedupe, and a schema diff when a schema changes. If the project has a SQL
   linter (for example sqlfluff), run it.
