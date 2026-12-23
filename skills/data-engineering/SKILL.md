---
name: data-engineering
description: Rules for data work (schema, migration, ETL/ELT, query, pipeline). Use when a task creates, changes or validates any of these. Not for code that touches no data, schema or data contract.
---
# Data engineering

- Never touch production or real data, or credentials. Use fixtures and sample data only.
- Migrations must be reversible. No DROP, TRUNCATE or destructive backfill unless the spec says so.
- Make loads idempotent and safe to re-run; a replay must not create duplicates.
- Flag any change to a schema or data contract that downstream code reads.
- Fail the run when an input or output has zero rows, unless the spec says empty is valid.
- Fail the run when an input or output schema differs from the expected one in any way: a column added,
  missing, renamed or of another type. The spec may allow a named difference. Do not guess or fill it in.
- When a data quality check fails, stop before publishing or loading downstream.
- Validate one normal run, one failure or retry path and one downstream contract edge.
- In your report, include row counts or sample output.
