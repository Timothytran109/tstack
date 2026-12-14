---
name: probe
description: Try to break a finished feature and write failing tests for what breaks. Use once per feature, on the integrated feature branch, by the provider that did not build it. Not for prototypes, single tasks, code review or fixes.
---
# Probe

Check the spec first: if its maturity is prototype, say so and stop.

Goal: break the integrated feature. Write failing tests only. Never fix or edit product code, and never
weaken an existing test. Use fixtures and sample data only, never real data or credentials.

1. Read the spec (acceptance criteria, constraints, real-result check) and the feature branch diff.
2. Attack it with every checklist below that applies.
3. Keep a test only if you ran it and it fails because of a real defect, not a broken test or setup.

## Data
- Empty, null, duplicate, malformed, out-of-order and very large input.
- Re-run and replay: no duplicates or lost rows. Partial failure, then retry.
- Joins and totals: unmatched and many-to-many keys, rounding, time zones.
- Schema or contract changes that downstream code reads. Migration down as well as up.

## Software
- Boundary values, invalid types and arguments, unicode, paths with spaces.
- Errors: missing files, permissions, timeouts, failing dependencies, interrupted runs.
- Concurrency, repeated calls, state left from an earlier run.
- Existing callers and behavior the diff could change.

## Applications
- Main flow end to end, then back, refresh, double submit and two sessions.
- Missing, expired or wrong authorization. Another user's data.
- Injection and unescaped input. Secrets in output or logs.
- Slow or failing network, empty and error states.

## Output
The failing tests, then a short report: what was tried, what failed, what held, and what you could not
check.
