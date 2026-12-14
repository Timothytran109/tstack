# Calling builders, reviewers and rescuers (lead only)

Run each build in the task's own worktree on `feat/<task-id>`, through `agent-run.py`. It refuses to
start unless the folder is a linked worktree on `feat/<task-id>` (builder, rescuer) and not your own
checkout or the main worktree, runs the agent with that worktree as its working folder, and appends one
row with times and tokens to `.workflow/runs.csv`. Write the prompt (the `plan.py --brief` output plus
anything task-specific) to a file outside the worktree.

For a data task, ask the builder to use the data-engineering skill in the prompt. Codex also accepts
`$data-engineering`.

## From Claude, to Codex

    python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py codex --task <task-id> --role builder --worktree <worktree> \
      --model gpt-6.2-sol --effort <level> --prompt-file <file> --runs .workflow/runs.csv

- `--role reviewer` runs a review (read-only sandbox); `--role rescuer` runs a rescue.
- `agent-run.py` adds the instructions from `agents/codex/builder.toml` for builds and rescues, or
  from `agents/codex/reviewer.toml` for reviews. In a rescue, the prompt starts with the Rescuer
  instructions from `rescue.md`, followed by the builder instructions.
- Always name the model: Sol is `gpt-6.2-sol`. Pass Astra's model name only under the model rule in
  `LEAD.md`.
- Do not use `/codex:rescue` for builds: its forwarder runs Codex in your session folder, not the task
  worktree, with write access there. `/codex:review` stays allowed for reviews (read-only).
- Codex builders and rescuers do not commit. Check their changed files against the claim, run the
  tests, then commit on `feat/<task-id>` yourself, before review. The Codex sandbox on macOS cannot
  write the system temp folder; `agent-run.py` sets `TMPDIR` to `.agent-tmp/` inside the worktree.

## From Codex, to Claude
Needs network approval. The build call is untested with the installed agents:

    python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py claude --task <task-id> --role builder --agent builder \
      --worktree <worktree> --model sonnet --effort <level> --prompt-file <file> --runs .workflow/runs.csv

- `--role reviewer --agent reviewer` runs a Claude review with only Read, Grep and Glob allowed. Put the
  diff and test output files in the prompt.
- `--role rescuer --agent builder` runs a rescue. The runner starts the prompt with the Rescuer
  instructions from `rescue.md`.
- Claude builders and rescuers may edit files and run the project's test command (each part of the
  `Commands: test` line in `AGENTS.md`, with any arguments), nothing else. The runner refuses to start
  without that line, and tells the agent not to commit: check the changed files and commit yourself,
  as for Codex.
- Use the installed agents by name with `--agent`. Never pass `--agents`: it replaces them. Do not
  search for their files first (they may be links that searches skip). If `claude` says an agent is
  missing, stop and tell the user.
- Never add `--bare` or skip permission checks.
- For another effort level on a plain `claude -p` call, prefix it with `CLAUDE_CODE_EFFORT_LEVEL=<level>`.

## Inside one provider
- A Codex lead spawning its own `builder`: state the effort in the spawn request, medium by default,
  high for tier 2. The agent file leaves effort unset, so an omitted effort uses the default or the
  lead's effort.
- A Claude lead using a Claude subagent: set `model` and `effort` on the Agent call (effort needs
  Claude Code 2.1.292 or later). If you cannot set effort, say so; do not claim it ran at high.
