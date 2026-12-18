# Calling agents (lead only)

Run each agent through `agent-run.py` in a linked worktree separate from your checkout. Use
`feat/<task-id>` for builders, rescuers, researchers and verifiers. The runner starts the agent in
that worktree and appends one row with times and tokens to `.workflow/runs.csv`. Write the prompt
(the `plan.py --brief` output plus anything task-specific) to a file outside the worktree.

For a data task, ask the builder to use the data-engineering skill in the prompt. Codex also accepts
`$data-engineering`.

## From Claude, to Codex

    python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py codex --task <task-id> --role builder --worktree <worktree> \
      --model gpt-6.2-sol --effort <level> --prompt-file <file> --runs .workflow/runs.csv

- `--role reviewer` runs a review (read-only sandbox); `--role rescuer` runs a rescue.
- `agent-run.py` adds the instructions from `agents/codex/` for the role. Rescuers and verifiers use
  `builder.toml`. In a rescue, the prompt starts with the Rescuer
  instructions from `rescue.md`, followed by the builder instructions.
- Codex builder, reviewer, rescuer and verifier runs pass `web_search="disabled"`.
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

## Researcher

Call the researcher for a new dependency, an API the project has not used, or `needs lookup` in a
builder's Task Report Blockers line. The researcher reads the repo and writes notes only in
`docs/research/`. It uses no commands and makes no code edits. With `Web` set to `off`, tell it to
use only installed source and local docs, then ask the user.

    python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py codex --task <task-id> --role researcher \
      --worktree <worktree> --model gpt-6.2-sol --effort low --prompt-file <file> --runs .workflow/runs.csv

Use `--effort medium` for a comparison or an unclear question. Codex uses `web_search="cached"` by default and `web_search="live"` with `--live`. Before any live
search, say in one line what you will look up and why, then get the user's approval in chat. Only
researcher runs accept `--live`. Claude has no cached mode and requires `--live`.

    python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py claude --task <task-id> --role researcher --agent researcher --live \
      --worktree <worktree> --model sonnet --effort <level> --prompt-file <file> --runs .workflow/runs.csv

## Verifier

`--role verifier` runs the builder agent with verification instructions first and checks for changes
with the review guard. Give it the spec and the commands for the tests and the real-result check.
For Claude, use `--agent builder`.

    python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py codex --task <task-id> --role verifier \
      --worktree <worktree> --model gpt-6.2-sol --effort <level> --prompt-file <file> --runs .workflow/runs.csv

## Inside one provider
- A Codex lead spawning its own `builder`: state the effort in the spawn request, medium by default,
  high for tier 2. The agent file leaves effort unset, so an omitted effort uses the default or the
  lead's effort.
- A Claude lead using a Claude subagent: set `model` and `effort` on the Agent call (effort needs
  Claude Code 2.1.292 or later). If you cannot set effort, say so; do not claim it ran at high.
