# tstack handoff

## Spike: sandboxed commands for a Claude reviewer (T-66)

Branch `feature/reviewer-commands-build`. Only criterion 1 of the [spec](../docs/specs/reviewer-commands.md) is done;
see the [results](../docs/reviewer-commands-results.md). T-66 stays open and the build has not started: Tim decides first.

- The sandbox blocked every command it should block, and a project's sandbox settings did not weaken it.
- A project's own hooks ran outside the sandbox and wrote in the worktree. `--setting-sources user` kept them out in
  one run without `--agent reviewer`.
- Before a build: repeat the spike with that flag and the full reviewer command, and test a project's `env` setting.
- T-66 has no `log.csv` row or `runs.csv` lead row yet. Write them before `plan.py --archive T-66 --no-branch`.
- The disposable projects `~/Projects/smoke-reviewer-*` and `~/Projects/.reviewer-commands-spike` can go after the decision.

## Remaining work from PR 53

- `skills/probe/SKILL.md` still says that the provider that built the feature may not run the probe. The new rules allow
  it when the other provider is unavailable. The feature playbook works around this in the prompt.
- Projects that already use tstack need `install.sh update` and a hand merge of `AGENTS.md`.
- No separate lead agent has tried the small-change playbook from its text alone.

Earlier follow-ups: [project next steps](../docs/project-context.md#next-steps).
