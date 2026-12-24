# tstack handoff

## Full Self-Coding

[PR #58](https://github.com/Timothytran109/tstack/pull/58) from `feature/full-self-coding` is open for review.
See the [spec](../docs/specs/full-self-coding.md), [procedure](../procedures/full-self-coding.md) and
[trial results](../docs/full-self-coding-results.md).

All tasks are archived: T-67 to T-71, T-73 (security skill wording), T-74 (probe) and T-75 (probe fixes). The probe found
three defects, all in how T-67 read the on/off line. The full command passed 252 Python tests and both shell suites on macOS.

## Remaining work

- After the merge, run `install.sh global` again for the security skill wording, and `install.sh update` in projects that
  should get the mode. The mode is off until a project's root `AGENTS.md` says `Full Self-Coding: on`.
- Not tested: Windows, a large project, and a critical task built with the mode on.
- The trial's product questions were answered from the plan, not by a person.

Earlier follow-ups: [project next steps](../docs/project-context.md#next-steps).
