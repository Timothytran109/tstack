# Calling agents (lead only)

Run each agent through `agent-run.py` in a linked worktree separate from your checkout. Use
`feat/<task-id>` for builders, rescuers, researchers and verifiers. The runner starts the agent in
that worktree and appends one row with times and tokens to `.workflow/runs.csv`. Write the prompt
(the `plan.py --brief` output plus anything task-specific) to a file outside the worktree.
Always give a Claude builder the full path of its task worktree in the prompt, however you start it.
The brief does not include it, and the builder stops without it. `agent-run.py` adds the path itself.
The Claude builder's hook, `scripts/builder-guard.py`, refuses edits in any checkout that is not a linked
worktree on a `feat/` branch. It cannot see every write a shell command makes, and it cannot tell one task's
worktree from another's. After a build you started without the runner, check `git status` in the main checkout.
Claude Code can ask for approval of `cd <worktree path> && git ...`. In a session where nobody can approve it, use the runner.

For a data task, ask the builder to use the data-engineering skill in the prompt. Codex also accepts
`$data-engineering`.

## Choose the execution path

Before delegating, write the spec's technical parts, the task row and the claim. Commit them on the
`feature/<name>` branch, then create each task worktree from it so the hook in that worktree can see
the claim. Put each task worktree at `../<project folder>-<task-id>`, away from `/tmp` or any other
temporary folder. If that needs approval, ask for it.

Fill `Depends`, `Tier` and `Critical` in `TASKS.md` and commit the claims, then run `plan.py` from
the project folder. Quote each task's line and log its path and reason. The paths:
- Direct: not critical, tier 0 or 1, a claim of one or two named files. Do it in your own session.
  A handoff has a large fixed startup cost. See `LEAD.md` for when to delegate anyway.
- Single builder: one delegated task. One worktree.
- Parallel builders: delegated tasks with no dependencies and no shared files. One worktree each, run together.
- Dependency-aware builders: run wave by wave. Merge every task of a wave into the feature branch,
  then create the next wave's worktrees from it. Tasks in one wave run together.

`plan.py` puts tasks with overlapping claims in different waves even without a stated dependency.
Use `route.py` and the model rules in `LEAD.md` to pick models. Branch, claim and review rules still apply.

## Team

The spec's `Team` setting says who works on each code task. `lead decides`, or no value, means the normal
rules. Text and Markdown tasks always follow the normal rules.

| Team | What you do |
|---|---|
| `lead` | Do each task yourself. For a task that `plan.py` gives to a builder, log `override: team is lead`. |
| `lead + builder` | Delegate every task, one builder at a time. Review only when a trigger in `LEAD.md` applies. |
| `lead + builder + reviewer` | Delegate every task, one builder at a time. The other provider reviews every task. |
| `lead + builders + reviewers` | Delegate every task. Run each wave from `plan.py` in parallel. The other provider reviews every task, with one reviewer per task. |

A team never removes a check. Critical tasks still go to a builder and a reviewer, your own code still gets
a review, and Full Self-Coding still needs a builder and a reviewer for code. When one of these adds an
agent the team leaves out, say so in one line. If the work does not split for parallel builders, say so and
run one at a time. Do not split a task only to use more agents.

## Effort (per task)

| Tier | When | Sol | Claude |
|---|---|---|---|
| 0 | Mechanical: rename, formatting, boilerplate | low | Haiku |
| 1 | Normal scoped change (default) | medium | Sonnet medium |
| 2 | 3+ interacting files, concurrency, algorithms, vague spec, or an earlier failure | high (xhigh if causes interact) | Sonnet high |
| 3 | Design-level or security-critical reasoning | Astra | Opus medium |

- Critical tasks are at least tier 2. Give the reason for a tier above 1 in the one-line choice.
- Raise effort before switching model on the OpenAI side. On the Claude side, go to Opus medium
  instead of pushing Sonnet to xhigh or max.
- Always pass the model and effort when handing off.

| Hard, non-critical task | Pick |
|---|---|
| Clear spec and tests, mostly writing the change | Sol high |
| Must first trace how existing code or a pipeline fits together | Sonnet high |
| Many command-line steps (run, read errors, fix, rerun) | Sonnet high if Claude has room |
| Claude limit is tight, or a toss-up | Sol high |

## Routing a delegated task

Before delegating, run `route.py --tier <n> --pick <claude|codex>` from the project folder. Add
`--critical` for critical tasks. The card's `Log:` line names the project's `.workflow/log.csv`
used for routing. When usage.py's Claude readings are stale, pass current Claude figures with
`--claude-5h-left` and `--claude-weekly-left`. See `logging.md` for where to read them in the
Claude desktop app. On `AUTO:`, go ahead and quote the line. On a `DECISION CARD`, show it to the
user and wait for their choice.

## Handing off

Give each builder the output of `plan.py --brief <task-id>`. It includes the spec, acceptance
criteria, claimed and relevant files, dependencies with their branch and commit, the test command
and the retry rule.
Fix any `missing` line before you hand off; `agent-run.py` refuses a builder brief that has one.
Run every delegated build through `agent-run.py`.

Builders and rescuers on both providers commit each checkpoint on `feat/<task-id>` after the
task's tests pass. The runner checks the final branch and calls the lead checkout's claims hook
with the lead commit recorded before launch. A failed check exits nonzero and records `rejected`
in `.workflow/runs.csv`. The range check covers committed changes. Inspect any staged, unstaged or
untracked work before review. Leave eligible edits outside the claim unstaged until the lead extends it.

## From Claude, to Codex

    python3 ~/Projects/tstack/scripts/agent-run.py codex --task <task-id> --role builder --worktree <worktree> \
      --model gpt-6.2-sol --effort <level> --prompt-file <file> --runs .workflow/runs.csv

- `--role reviewer` runs a review (read-only sandbox); `--role rescuer` runs a rescue.
- `agent-run.py` adds the instructions from `agents/codex/` for the role. Rescuers and verifiers use
  `builder.toml`. In a rescue, the prompt starts with the Rescuer
  instructions from `rescue.md`, followed by the builder instructions.
- Codex builder, reviewer, rescuer and verifier runs pass `web_search="disabled"`.
- Always name the model: Sol is `gpt-6.2-sol`. Pass Astra's model name only under the model rule in
  `LEAD.md`.
- Do not use `/codex:rescue` for builds: its forwarder runs Codex in your session folder, not the task
  worktree, with write access there. Do not use `/codex:review` for task reviews: it does not get the
  reviewer instructions.
- Codex builders and rescuers use `workspace-write` with network disabled. The runner adds write
  access to the task's linked Git directory and the caller's common Git directory so they can commit.
  On macOS the runner sets `TMPDIR` to `.agent-tmp/` inside the task worktree.

## From Codex, to Claude
Needs network approval. The build call is untested with the installed agents:

    python3 ~/Projects/tstack/scripts/agent-run.py claude --task <task-id> --role builder --agent builder \
      --worktree <worktree> --model sonnet --effort <level> --prompt-file <file> --runs .workflow/runs.csv

- `--role reviewer --agent reviewer` runs a Claude review with only Read, Grep and Glob allowed. Put the
  diff and test output files in the prompt.
- `--role rescuer --agent builder` runs a rescue. The runner starts the prompt with the Rescuer
  instructions from `rescue.md`.
- Claude builders and rescuers may edit task files and run each part of the `Commands: test` line
  in `AGENTS.md` with arguments. The runner requires that line. For checkpoints, use `git status`,
  `git add -- <claimed paths>` and `git commit -m <message>` from the task worktree.
- Use the installed agents by name with `--agent`. Never pass `--agents`: it replaces them. Do not
  search for their files first (they may be links that searches skip). If `claude` says an agent is
  missing, stop and tell the user.
- Never add `--bare` or skip permission checks.
- For another effort level on a plain `claude -p` call, prefix it with `CLAUDE_CODE_EFFORT_LEVEL=<level>`.

## Researcher

See the [feature playbook's research steps](playbooks/feature.md#research-for-a-task) for when to
call the researcher and what to do with `Web: off`. The researcher reads the repo and writes notes
only in `docs/research/`. It uses no commands and makes no code edits.

    python3 ~/Projects/tstack/scripts/agent-run.py codex --task <task-id> --role researcher \
      --worktree <worktree> --model gpt-6.2-sol --effort low --prompt-file <file> --runs .workflow/runs.csv

Use `--effort medium` for a comparison or an unclear question. Codex uses `web_search="cached"` by default and `web_search="live"` with `--live`. Before any live
search, say in one line what you will look up and why, then get the user's approval in chat. Only
researcher runs accept `--live`. Claude has no cached mode and requires `--live`.

    python3 ~/Projects/tstack/scripts/agent-run.py claude --task <task-id> --role researcher --agent researcher --live \
      --worktree <worktree> --model sonnet --effort <level> --prompt-file <file> --runs .workflow/runs.csv

## Verifier

`--role verifier` runs the builder agent with verification instructions first and checks for changes
with the review guard. Give it the spec and the commands for the tests and the real-result check.
For Claude, use `--agent builder`.

    python3 ~/Projects/tstack/scripts/agent-run.py codex --task <task-id> --role verifier \
      --worktree <worktree> --model gpt-6.2-sol --effort <level> --prompt-file <file> --runs .workflow/runs.csv

## Inside one provider
- A Codex lead spawning its own `builder`: state the effort in the spawn request, medium by default,
  high for tier 2. The agent file leaves effort unset, so an omitted effort uses the default or the
  lead's effort.
- A Claude lead using a Claude subagent: set `model` and `effort` on the Agent call (effort needs
  Claude Code 2.1.292 or later). If you cannot set effort, say so; do not claim it ran at high.
