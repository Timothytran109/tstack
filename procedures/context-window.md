# Context window (lead only)

- Keep `auto` for normal tasks.
- If a task looks too large for one context window, first try splitting it into smaller tasks.
- If it cannot be split, ask the user about a bigger window. The user changes their own session
  (`/autocompact`). For a `claude -p` run you may pass `--autocompact` after the user agrees. Never edit
  settings files to change it.
- When a task is finished and written to `HANDOFF.md`, suggest `/clear`.
