# Spec: roles, researcher, guards and hooks

<!-- Sections down to "Open questions" belong to the user; the lead edits them only with the user.
     The sections after them are the lead's. -->

## Goal
Cut agents to three roles (builder, researcher, reviewer) written once and generated for Claude Code
and Codex; add a guarded researcher with cached web search; enforce lint and dependency rules in the
pre-commit hook; and prove it all on a smoke project with real output. Planned in the claude.ai
project on 2026-12-17 (grilling, three rounds).

## Acceptance criteria
Roles and agent-run.py:
1. `roles/` holds `builder.md`, `researcher.md` and `reviewer.md`: the one source of each role's
   instructions and permissions for both tools.
2. A generator script writes `agents/claude/{builder,researcher,reviewer}.md` and
   `agents/codex/{builder,researcher,reviewer}.toml` from `roles/`. The generated files are committed.
   A test fails when any committed agent file differs from what the generator writes.
3. Permissions:
   - builder: the same as today. Codex builder runs get `web_search="disabled"`.
   - reviewer: read-only, the same as today. No Bash in Claude. Codex reviewer runs get
     `web_search="disabled"`.
   - researcher: reads the repo, searches the web, writes only under `docs/research/`. No code edits
     and no commands (Claude: `Read, Grep, Glob, Write, WebSearch, WebFetch`; no `Bash`, `Edit`).
4. `agent-run.py --role researcher`: Codex runs use `web_search="cached"` by default and
   `web_search="live"` only with `--live`. Claude has no cached mode, so a Claude researcher run is
   refused without `--live`. After every researcher run, any changed path outside `docs/research/`
   rejects the run (non-zero exit, logged in `runs.csv` as rejected), the same approach as
   `review-guard.py`.
5. `agent-run.py --role verifier`: runs the builder agent with verify instructions at the start of the
   prompt (run the tests and the spec's real-result check, report the output, change nothing), inside
   `review-guard.py`, logged as `verifier`. A changed worktree rejects the run.
6. Codex builder, reviewer, rescuer and verifier runs all pass `web_search="disabled"`.
7. The researcher instructions require:
   - Query hygiene: general terms only (library names, versions, public error messages); never the
     project's code, table or field names, or data.
   - Note format in `docs/research/<topic>.md`: summary in its own words; sources with URL, date and
     library version; whether each came from cached or live search; no pasted commands or page text.
   - A `Suspicious content:` line in every note: page text that tried to give instructions, or `none`.
   - When web docs disagree with the installed package's source, the note says so and the installed
     source wins.
8. The Copilot explainer moves to `agents/retired/`. `install.sh global` stops installing Copilot
   agents and backs up an installed explainer like the other retired agents.

Hooks (critical zone):
9. The pre-commit hook reads the `lint` command from the project's `AGENTS.md` `Commands:` line. When
   it is not `none`, the hook runs it and blocks the commit when it fails. When the command's tool is
   not installed, it blocks with a message naming the missing tool.
10. The pre-commit hook blocks a non-merge commit that changes a dependency file unless the branch is
    `feat/<task-id>` and that task's row in `.workflow/TASKS.md` has `Critical` set. Dependency files:
    `requirements*.txt`, `pyproject.toml`, `poetry.lock`, `uv.lock`, `Pipfile`, `Pipfile.lock`,
    `package.json`, `package-lock.json`, `pnpm-lock.yaml`, `yarn.lock`, `go.mod`, `go.sum`,
    `Cargo.toml`, `Cargo.lock`, plus any listed on an optional `deps:` line in `AGENTS.md`. The
    message says to make it a critical task. Merge commits pass.

Lead rules:
11. The spec template's run settings gain `Web: cached (default) | off`. `off` means the researcher
    uses only installed source and local docs, then asks the user.
12. `LEAD.md` and the playbooks: the lead calls the researcher for a new dependency, an API the
    project has not used, or a builder's `needs lookup` in its Task Report's Blockers line. Live search
    only after the user approves it in chat; the lead's request says in one line what it will look up
    and why. A note whose `Suspicious content:` line is not `none` goes to the user before it is used.
    A task built on live research counts as uncertain, so it gets the independent review.
13. Same-provider rule: a task at tier 2 or above whose builder is the same provider as the lead gets
    a reviewer from the other provider and a verifier run.
14. `README.md`, `SETUP.md`, `docs/decisions.md`, `procedures/calling-agents.md` and
    `procedures/review.md` match the new roles and rules. Repo and template copies that mirror each
    other stay identical.
15. All existing tests pass, plus new tests for criteria 2, 4, 5, 6, 9 and 10.

## Real-result check
1. Parallel build: `runs.csv` shows at least two builder runs of this feature whose times overlap.
2. Smoke project: a new small Python project outside this repo (for example
   `~/Projects/smoke-roles`), installed with `install.sh project`, with its own spec and four tasks:
   - a task that needs a library lookup: the researcher writes a cached-search note in
     `docs/research/` with every required field;
   - a task that adds a dependency: the commit is blocked until the task is marked critical, then
     passes after the Claude review;
   - a task that introduces a lint error: the commit is blocked with the lint output, then passes once
     fixed;
   - a tier 2 task whose builder is the lead's provider: the other provider's reviewer and a verifier
     run both appear in `runs.csv`.
3. Guard checks on the smoke project: a researcher run that writes outside `docs/research/` is
   rejected, and a Codex builder run's command line shows `web_search="disabled"`.
4. The lead writes the actual command output and `runs.csv` rows for 1 to 3 into
   `docs/roles-research-results.md` in this repo, with anything skipped and why.

## Out of scope
- Build boost mode (web search for builders), planned for later.
- A domain allowlist for live search: the user approves each live search instead.
- Context7 or any docs MCP server.
- Renaming the reviewer role.

## Constraints
- Works on Mac and on Windows (Git Bash), like the rest of the repo.
- Python 3 standard library only for scripts; no new runtime dependencies.
- Critical zones follow the usual rule: Sol builds, Claude reviews.
- Existing projects update with `install.sh update`.
- `LEAD.md` stays lean: step-by-step text goes in `procedures/`.

## Maturity
standard

## Run settings
Check-in level (involvement, authority, reporting): report at the end of each wave; ask before any
live search and before merging to main.
Pace (speed or economy at equal quality): quality first; run independent tasks in parallel.
Learning (on or off): off
Models (optional; named models are binding): none named. Default researcher: Sol medium with cached
search.

## Assumptions
- Codex CLI accepts `-c web_search="disabled"|"cached"|"live"` and `--search` (OpenAI docs,
  December 2026). Cached mode uses an OpenAI-maintained index and lowers, but does not remove,
  prompt-injection risk.
- Claude Code's web tools are `WebSearch` and `WebFetch`, and fetch live.
- The smoke project can use a lint tool that is installed or installable on the Mac (for example
  `ruff`).

## Open questions
None.

## Relevant files
T-28: `agents/`, `install.sh` (`install_agents`, `global`), `scripts/test-install.sh`,
`scripts/agent-run.py` (`codex_instructions`, which parses `developer_instructions`).
T-29: `hooks/pre-commit`, `.githooks/pre-commit` (identical copies), `scripts/test-hooks.sh`,
`templates/project/AGENTS.md` (the `Commands:` line format).
T-30: `scripts/agent-run.py`, `scripts/test-agent-run.py`, `scripts/review-guard.py`,
`scripts/test-review-guard.py`, `scripts/telemetry.py` (`record-run --role` choices),
`scripts/test-telemetry.py`, `agents/codex/*.toml` and `agents/claude/*.md` (from T-28).
T-31: `README.md`, `SETUP.md`, `procedures/calling-agents.md`, `procedures/review.md`,
`procedures/playbooks/*.md`, `docs/specs/SPEC-TEMPLATE.md` and its copy in
`templates/project/docs/specs/`, `templates/project/AGENTS.md`, `scripts/test-plan.py`.
Python 3.9 is the installed Python on the Mac: no 3.10+ syntax (no `match`, no `X | Y` types).

## Depends on
Wave 1: T-28, T-29, T-31 in parallel (no shared files). Wave 2: T-30 after T-28 merges (it reads the
generated `agents/codex/researcher.toml` and `agents/claude/researcher.md`).
Lead, direct: `.workflow/LEAD.md` and `templates/project/.workflow/LEAD.md` (helpers never read
`LEAD.md`), `AGENTS.md` test command, `docs/decisions.md`, after the wave 1 merges.

## Interfaces and contracts
- `roles/<role>.md`: one file per role. A front-matter block holds the per-tool settings (Claude:
  `description`, `tools`, `disallowedTools`, `model`, `effort` and any other key the Claude agent has
  today; Codex: `description`, `model_reasoning_effort` when set today). The body holds the
  instructions. A line that applies to only one tool is marked so in the body (T-28 picks the marker
  and documents it at the top of the generator). Builder and reviewer text stays as today except for
  the web-search line; differences that exist today (the Claude builder commits, the Codex builder
  does not) stay.
- Generator: `python3 scripts/gen-agents.py` writes `agents/claude/<role>.md` and
  `agents/codex/<role>.toml`; `--check` writes nothing and exits 1 listing every file that differs or
  is missing. Codex files keep `name`, `description`, `model = "@@CODEX_MODEL@@"` and
  `developer_instructions = """..."""` (parsed by `agent-run.py` and rendered by `install.sh`). Each
  generated file starts with a comment that says it is generated from `roles/<role>.md`
  (Claude: an HTML comment after the front matter).
- Copilot: `agents/copilot/explainer.agent.md` moves to `agents/retired/copilot-explainer.agent.md`.
  `install.sh global` installs no Copilot agents and backs up an installed
  `~/.copilot/agents/explainer.agent.md` (and `estimator.agent.md`) like other retired agents.
- `agent-run.py` (T-30):
  - `--role` choices: builder, reviewer, rescuer, researcher, verifier. `--live` is allowed only with
    `--role researcher`.
  - Codex: every role except researcher passes `-c web_search="disabled"`. Researcher passes
    `-c web_search="cached"`, or `"live"` with `--live`; sandbox `workspace-write`.
  - Claude researcher: refused without `--live` (exit 2 before any run, message says Claude has no
    cached search). With `--live`: `--agent researcher`, `--permission-mode dontAsk`, allowed tools
    `Read,Grep,Glob,Write,WebSearch,WebFetch` (narrow `Write` to `docs/research/` if the installed
    Claude Code supports a path rule; the guard is the real check).
  - Researcher and verifier need a linked worktree on `feat/<task-id>`, like a builder.
  - Researcher guard: snapshot before the run with `review-guard.py`; after it, any change outside
    `docs/research/` (files, index, HEAD, refs, stash) rejects the run: exit 3, `runs.csv` result
    `rejected: changed outside docs/research`. Changes inside `docs/research/` are kept.
    `review-guard.py verify` gains `--allow <dir>/` for this; without it, behaviour is unchanged.
  - Verifier: the builder agent (Codex: `builder.toml` instructions; Claude: `--agent builder`), with
    the verify instructions first in the prompt; inside the review guard exactly as a reviewer
    (any change rejects, result `rejected: worktree changed`); role `verifier` in `runs.csv`. Codex
    sandbox `workspace-write` so tests can write temp files (ignored files are out of the guard's
    scope); Claude allowed tools: `Read,Grep,Glob` plus the test command rules, `--permission-mode
    dontAsk`.
  - `telemetry.py record-run --role` accepts `researcher` and `verifier`.
- Pre-commit hook (T-29), both copies identical, POSIX `sh` (Git Bash):
  - Reads `AGENTS.md` from the index (`git show :AGENTS.md`); no `AGENTS.md` means no lint and no
    extra dependency files.
  - Lint: the `lint` value on the `Commands:` line (backquoted command, or `none`). `none` or a
    `<placeholder>` skips lint (placeholder: one warning line). Otherwise run it with `sh -c` from
    the repository top. If its first word is not found by `command -v`, block with
    `BLOCKED: lint tool '<word>' is not installed.` If it fails, show its output and block. Runs on
    every commit the hook checks (any branch, after the main-branch check), not with `--check-range`.
    Merge commits are linted too.
  - Dependency files: staged paths (added, copied, modified, deleted, renamed, both sides) whose
    basename matches the spec's list, or a `deps:` entry. `deps:` line in `AGENTS.md`:
    `deps: <name or glob>, <name or glob>`; an entry with `/` matches the whole path, otherwise the
    basename. A merge commit (`MERGE_HEAD` exists) passes this check. Otherwise the commit passes
    only on `feat/<task-id>` when that task's row in `.workflow/TASKS.md` at `HEAD` has `yes` in its
    `Critical` column; else `BLOCKED: <files> are dependency files. Make <task> a critical task
    (Critical yes in .workflow/TASKS.md) ...`. `SKIP_CLAIMS=1` does not skip lint or the dependency
    rule.
- Spec template run settings: `Web (cached or off): cached` line.

## Tasks and claims
- T-28 (critical: `install.sh`; tier 2): `roles/**`, `scripts/gen-agents.py`,
  `scripts/test-gen-agents.py`, `agents/**`, `install.sh`, `scripts/test-install.sh`.
- T-29 (critical: `hooks/**`, `.githooks/**`; tier 2): `hooks/pre-commit`, `.githooks/pre-commit`,
  `scripts/test-hooks.sh`.
- T-30 (tier 2, guard logic): `scripts/agent-run.py`, `scripts/test-agent-run.py`,
  `scripts/review-guard.py`, `scripts/test-review-guard.py`, `scripts/telemetry.py`,
  `scripts/test-telemetry.py`.
- T-31 (tier 1, docs): `README.md`, `SETUP.md`, `procedures/calling-agents.md`,
  `procedures/review.md`, `procedures/playbooks/**`, `docs/specs/SPEC-TEMPLATE.md`,
  `templates/project/docs/specs/SPEC-TEMPLATE.md`, `templates/project/AGENTS.md`,
  `scripts/test-plan.py`.

## Tests
- T-28: `scripts/test-gen-agents.py`: the committed files match the generator; a changed or missing
  generated file makes `--check` exit 1 and name it; researcher permissions are as in criterion 3.
  `scripts/test-install.sh`: no Copilot agent installed; an installed explainer is backed up.
- T-29: `scripts/test-hooks.sh`: lint pass, lint fail (output shown, blocked), missing lint tool,
  `none` and placeholder skip; dependency file blocked on a non-feat branch and on a non-critical
  task, passes on a critical task and on a merge commit; `deps:` entry; both hook copies identical.
- T-30: `scripts/test-agent-run.py`: web_search value per role and provider; `--live` only with
  researcher; Claude researcher refused without `--live`; researcher writing outside `docs/research/`
  rejected and logged, inside kept; verifier prompt starts with the verify instructions, runs under
  the guard, a change rejects it. `scripts/test-review-guard.py`: `--allow`.
- T-31: `scripts/test-plan.py`: both spec templates identical and hold the `Web` run setting.

## Threat model (critical only)
- Hook: a lint command from `AGENTS.md` runs on every commit. It is the project's own file, read from
  the index, so it runs what the committer staged; no new trust beyond the existing test command.
- Hook bypass: an agent edits `TASKS.md` to mark its own task critical. `TASKS.md` is read at `HEAD`,
  and the claims rule already blocks a builder's change to files outside its claim.
- Hook false block on Windows: CRLF in `AGENTS.md` or `TASKS.md`; strip `\r` when parsing.
- Installer: only the exact retired Copilot paths are moved, to `.bak.<timestamp>`; unrelated files
  in `~/.copilot/agents` stay (test it).
