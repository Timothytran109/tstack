# Critical zone rules (copy into the zone folder, e.g. src/payments/AGENTS.md)

- The lead writes the spec and threat model; implementation follows the spec only.
- Sol (high effort) builds. Claude reviews the code against the spec and threat model before merge,
  whoever leads. If Claude is unavailable, the merge waits.
- Tests and static analysis must pass.
- No secrets in code. Keys come from the environment; use test mode only.
- Verify signatures and webhooks; handle duplicates and retries (idempotency).
- Never log sensitive values.
