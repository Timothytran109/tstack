# Critical zone rules (copy into the zone folder, e.g. src/payments/AGENTS.md)

- Claude writes the spec and threat model; implementation follows the spec only.
- Claude reviews against the spec before merge. Tests and static analysis must pass.
- No secrets in code. Keys come from the environment; use test mode only.
- Verify signatures and webhooks; handle duplicates and retries (idempotency).
- Never log sensitive values.
