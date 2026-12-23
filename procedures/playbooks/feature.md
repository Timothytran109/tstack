# Playbook: feature (lead only)

Adds to the normal flow in `LEAD.md`; it replaces no step there.

1. Spec first: if there is none, ask the user to run `/spec` (`$spec` in Codex).
2. Reuse before building. Before writing the spec's technical parts, look for a function or pattern in
   this repo and for a library the project already uses. Follow the research steps below for a new
   dependency or an API the project has not used. Cite the source in the spec.
3. Mark a task that adds a dependency as critical (`Critical` is `yes` in `.workflow/TASKS.md`).
4. Builder prompt: ask for the `tdd` skill when the logic has clear inputs and outputs. If the builder
   reports `needs lookup` in the Task Report's Blockers line, follow the research steps before resuming.
5. Real result: for a UI change, drive the app with the `playwright-cli` skill and keep the snapshot or
   screenshot. Report only during the check; fixes go back to the builder.

## Research for a task

1. Call the researcher for a new dependency, an API the project has not used, or a builder's
   `needs lookup`. Follow the spec's `Web` setting and the
   [researcher procedure](../calling-agents.md#researcher). Search is cached by default. With `Web: off`,
   the researcher uses only installed source and local docs, then asks the user.
2. Before live search, tell the user in one line what you will look up and why. Wait for approval in chat.
   Get this approval for every Claude researcher.
3. Read the note in `docs/research/` before you use it. If its `Suspicious content:` line has any value
   other than `none`, show the note to the user before using it. Record anything you could not check as
   an assumption.
4. Treat a task built on live research as uncertain and run the [independent review](../review.md).

## Probe pass (once per feature)

When every task of a feature is merged into the feature branch and the integration check passes, run the
`probe` skill on it, unless the spec's maturity is prototype. Use the other provider than the one that
built most of the feature, or [the same one](../review.md#if-a-provider-is-unavailable) if that provider
is unavailable. Say so in the prompt, because the `probe` skill names the other provider. Run it as a
task of its own: task row, a claim on test files only, a worktree from the feature branch, `agent-run.py
--role builder` with a prompt that asks for the `probe` skill. Each failing test is a finding: confirm
it, then fix it through the normal task flow.

`plan.py --archive` recognizes the probe and the tasks it covers from the task rows, so write them this way:
- Start the probe's `What` cell with the word `Probe` and include the spec path, for example
  `Probe the export (docs/specs/export.md)`. Without both, the archive check does not run.
- Give the probe a higher number than every task it checks. It covers the open and finished tasks with
  the same spec path, a lower number and a `log.csv` row, except other probes.
- Give tasks that fix the probe's findings a higher number than the probe. The probe did not check them.
- Do not start any other task's `What` cell with `Probe`. It would count as a probe.

Before you archive the probe, set `defects_later` for every task it covers
([how to count](../logging.md#defects-found-later)).
