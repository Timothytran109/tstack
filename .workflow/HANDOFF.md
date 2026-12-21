# tstack handoff

## Permission parity

Local branch `feature/permission-parity`. See the [spec](../docs/specs/permission-parity.md),
[results](../docs/permission-parity-results.md) and [role permissions](../docs/permissions.md).
T-53 measured Git access. T-54 and T-55 added builder checkpoints, post-run claims checks,
global rules and the opt-in Codex lead profile. T-56 and T-57 recorded evidence and limits.

Both Sol high builds received Claude Sonnet high reviews with notes. The installer verifier
confirmed its own task but could not verify the runner on a separate branch. The runner
verifier passed. The integrated command passed 214 Python tests and both shell suites.
The Sonnet probe (T-58) reported 19 temporary checks and kept no failing tests.

## Remaining work

- Tim runs a small feature in a desktop lead session with **Approve for me**. Append what
  it approved, blocked and asked about to the results, including the active profile.
- Global installation was tested in temporary homes only. Follow [SETUP.md](../SETUP.md)
  to activate the rules. Reconcile any existing conflicting policy files first.
- The final range check cannot detect a temporary branch switch or every change to shared
  Git metadata. The pre-existing hook filter omits type-only changes. Consider separate
  hook hardening. Windows and earlier follow-ups remain in the handoff history.
