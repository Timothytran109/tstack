---
name: data-engineering
description: Rules for data work (schema, migration, ETL/ELT, query, pipeline). Use when a task creates, changes or validates any of these. Not for code that touches no data, schema or data contract.
---
# Data engineering

- Never touch production or real data, or credentials. Use fixtures and sample data only.
- Migrations must be reversible. No DROP, TRUNCATE or destructive backfill unless the spec says so.
- Make loads idempotent and safe to re-run; a replay must not create duplicates.
- Flag any change to a schema or data contract that downstream code reads.
- Validate one normal run, one failure or retry path and one downstream contract edge.
- In your report, include row counts or sample output.
