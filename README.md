# tstack

Either Claude (Opus or Sonnet) or Codex (Astra or Sol) can lead. Quality comes first: the lead picks the
builder per task, checks every result itself, and adds a review by the other provider when the risk calls
for it. Each role exists on both the Claude and Codex side so a task can switch providers unchanged.

**New machine? Follow [SETUP.md](SETUP.md).** What the benchmarks found so far: [Results so far](#results-so-far).

## How to use it
Plan in one chat with [tplan](https://github.com/Timothytran109/tplan), then build in a new chat with
tstack. A spec (a short written plan) carries your decisions from the first chat to the second.

**Before the first time:** follow [SETUP.md](SETUP.md) for tstack, and "Install" in tplan's README.

1. **Make a project folder** (new projects only): `git init -b main ~/Projects/<app>`
2. **Plan, in chat 1.** Open the folder in the Claude Code app (Local, worktree off) and type
   `/tplan I want an app that ...`. In Codex, type `$tplan`. Answer the questions, then approve the spec
   if its "How to check" examples match what you want. For a new project, tplan also adds tstack to the
   folder and gives you a few commands to run.
3. **Build, in chat 2.** Open a new chat in the same folder and paste the message tplan gave you. It
   starts with "You are the lead. Follow .workflow/LEAD.md."
4. **Finish.** Try the result with the "How to check" examples. If it works, approve the merge to `main`.

| You want to | Do this |
|---|---|
| Resume a plan in a new chat | `/tplan continue <feature>` |
| Have the other provider challenge the plan | In the planning chat, say `Get a second opinion` |
| Discuss one question with Claude and Codex | In the planning chat, say `Open a room on <question>` |
| Change a plan before building starts | `/tplan change <feature>` |
| Change something during the build | Tell the lead in the build chat |
| Make a tiny text fix | Skip tplan and tell the lead |
| Plan without tplan | `/spec` (`$spec` in Codex) |

**Full Self-Coding** lets the lead make the technical choices and ask you only product questions. tplan
asks whether you want it, once per project. [How it works](procedures/full-self-coding.md)

Start with one small feature. Building several specs in a row has not been tested yet.

## Architecture
```mermaid
flowchart LR
    U["You"] --> L["Lead<br/>Astra or Opus<br/>(Sonnet or Sol can also lead)"]
    L --> SA
    subgraph SA["Subagents (Claude or Codex)"]
        B["builder<br/>Sonnet or Sol<br/>medium or high<br/>commits checkpoints"]
        R["researcher<br/>Sonnet or Sol, low"]
        V["reviewer<br/>Sonnet or Sol<br/>high, read-only"]
    end
    classDef you fill:#e5e7eb,stroke:#6b7280,color:#111827
    classDef lead fill:#ddd6fe,stroke:#7c3aed,color:#1e1b4b
    classDef agent fill:#bfdbfe,stroke:#2563eb,color:#172554
    class U you
    class L lead
    class B,R,V agent
    style SA fill:transparent,stroke:#2563eb
```
The lead picks builder effort per task: medium by default, high for harder work. Reviewer effort shown
is the agent file's setting. A rescue runs the builder with the rescuer instructions from
`procedures/rescue.md` (Sonnet high or Sol high, Opus or Astra if it escalates).

Skills cover jobs that happen only sometimes. `install.sh global` installs them into Claude Code and
Codex:
- `spec`: plans a feature and writes the user's sections of its spec (`/spec` in Claude, `$spec` in
  Codex). Needs Matt Pocock's `grilling` skill.
- `probe`: once per feature, the other provider (or a fresh session of the same one, if the other is
  unavailable) tries to break the integrated result and writes failing tests only. Off for prototypes.
- `data-engineering`: rules for schema, migration, pipeline and query tasks. The lead asks the builder
  to use it in the task prompt.
- `correct` (from Lauren Tan's pstack): turns a mistake agents keep repeating into a check (types, a
  lint, a test) and proves the check fails on a past mistake. Runs only when you type `/correct`
  (`$correct` in Codex).
- `no-prose` (from Lauren Tan's pstack): audits an instruction file, turns the rules a check can
  enforce into checks, and deletes the prose they replace. Runs only when you type `/no-prose`
  (`$no-prose` in Codex).
- `playwright-cli` (from Microsoft's Playwright CLI): drives a browser for UI checks. Needs the CLI
  installed (see SETUP.md).
- `frontend-design` (from Anthropic): visual design for new or reshaped UI.
- `security-and-hardening` (from Addy Osmani): login, user input, secrets, personal data and outside services.
- `create-verification-skill` (from Lauren Tan's pstack): once per app, writes the project's own steps to
  start the app, use its main features and keep evidence. The lead runs it itself.

The feature playbook says which skill fits which task. A builder gets up to three.
The lead also matches each request to a playbook in `procedures/playbooks/` (feature, bug fix, data
change, investigation, small change) and opens it only then.
Codex runs through `scripts/agent-run.py`, which starts `codex exec` in the task worktree with the
right sandbox and puts the role's instructions from `agents/codex/` into the prompt.

## How it works
One task, start to finish:

```mermaid
flowchart TB
    subgraph P["1. Plan"]
        direction LR
        U["You describe<br/>the task"] --> SP["spec skill:<br/>your sections"] --> L["Lead: tasks, claims,<br/>path from plan.py"]
    end
    subgraph B["2. Build"]
        direction LR
        BD["Builder: edit, test and<br/>commit checkpoints on<br/>feat/task-id in a worktree"] --> V["Lead: runs the tests and<br/>the real-result check itself"]
        BD -.->|"two failures or<br/>about 2x the estimate"| S["Rescuer from the<br/>other provider, once"]
    end
    subgraph F["3. Finish"]
        direction LR
        Q{"Critical, production,<br/>weak tests, uncertain,<br/>a retry or the<br/>lead's own code?"} -->|yes| R["Reviewer from the<br/>other provider"]
        Q -->|no| H
        R --> H["Lead: log, archive,<br/>write HANDOFF.md"] --> M{"You approve<br/>the merge?"} -->|yes| G["main"]
    end
    P --> B --> F
    classDef you fill:#e5e7eb,stroke:#6b7280,color:#111827
    classDef lead fill:#ddd6fe,stroke:#7c3aed,color:#1e1b4b
    classDef agent fill:#bfdbfe,stroke:#2563eb,color:#172554
    classDef ask fill:#fef3c7,stroke:#d97706,color:#451a03
    classDef warn fill:#fecaca,stroke:#dc2626,color:#450a0a
    classDef done fill:#bbf7d0,stroke:#16a34a,color:#052e16
    class U you
    class SP,L,V,H lead
    class BD,R agent
    class Q,M ask
    class S warn
    class G done
    style P fill:transparent,stroke:#7c3aed
    style B fill:transparent,stroke:#2563eb
    style F fill:transparent,stroke:#16a34a
```

Who builds, and how hard it thinks (`.workflow/LEAD.md` has the full rules):

```mermaid
flowchart LR
    T["Task"] --> C{"Critical?<br/>listed zone, hard to undo<br/>or hard to notice"}
    C -->|yes| CS["Sol high builds<br/>Claude reviews"]
    C -->|no| D{"How hard?"}
    D -->|"mechanical"| T0["Sol low, or Haiku if low risk"]
    D -->|"normal"| T1["Sol or Sonnet, medium<br/>tie: Sol"]
    D -->|"harder"| T2["Sol high: clear spec<br/>Sonnet high: must trace code,<br/>or many command-line steps"]
    D -->|"hardest"| T3["Astra or Opus medium<br/>asks you first only if under 30% left"]
    classDef task fill:#e5e7eb,stroke:#6b7280,color:#111827
    classDef ask fill:#fef3c7,stroke:#d97706,color:#451a03
    classDef warn fill:#fecaca,stroke:#dc2626,color:#450a0a
    classDef tier fill:#bfdbfe,stroke:#2563eb,color:#172554
    classDef top fill:#ddd6fe,stroke:#7c3aed,color:#1e1b4b
    class T task
    class C,D ask
    class CS warn
    class T0,T1,T2 tier
    class T3 top
```

Branches:

```mermaid
flowchart LR
    F["feature/name<br/>spec, claim, handoff"] -->|worktree| K["feat/task-id<br/>code, tests, checkpoints"]
    K -->|"merge after the lead's checks"| F
    F -->|"only you decide"| M["main"]
    classDef feat fill:#ddd6fe,stroke:#7c3aed,color:#1e1b4b
    classDef task fill:#bfdbfe,stroke:#2563eb,color:#172554
    classDef main fill:#bbf7d0,stroke:#16a34a,color:#052e16
    class F feat
    class K task
    class M main
```

Two scripts support these choices: `scripts/route.py` (the decision card and the 30% rule) and
`scripts/plan.py` (direct, single-builder or parallel path per task). Both are described below.

## Layout
- `roles/` source for builder, researcher and reviewer. Run `python3 scripts/gen-agents.py` to
  regenerate `agents/claude/` (Markdown) and `agents/codex/` (TOML). Use `--check` to check for drift.
- `agents/retired/` earlier agents, including the Copilot explainer
- `skills/` spec, probe, data-engineering, correct, no-prose, playwright-cli, frontend-design, security-and-hardening, create-verification-skill (installed into `~/.claude/skills` and `~/.agents/skills`)
- `upstream/` untouched originals of copied skills that have local changes, for `check-upstream.py` (never installed)
- `templates/project/` AGENTS.md, CLAUDE.md, `.workflow/` (lead rules, claims, tasks, handoff, task log), spec template
- `procedures/` step-by-step procedures the lead opens only when it reaches that step (calling agents, review, logging, rescue, context window); `procedures/playbooks/` one playbook per kind of request
- `hooks/` git hooks: no commits or pushes to main, commits stay inside the task's claim
- `config/` model IDs, Claude settings snippet (pin Sonnet, deny `--no-verify` and `.env` reads), Codex
  rules with the same deny list, and the Codex lead profile
- `scripts/` models-check, copilot-estimate, setup-claude-settings, test-hooks, claude-statusline (saves Claude usage limits); usage, route, plan, telemetry, agent-run, review-guard (see below); gen-agents; check-upstream (reports newer upstream versions of copied skills)
- `docs/` [project context](docs/project-context.md) (read first), [role permissions](docs/permissions.md),
  [where each lead rule is enforced](docs/lead-rules.md), feature specs in `docs/specs/`, results (below)
- `benchmarks/phase7/` Phase 7 benchmark harness, run records and reports (kept as a record, not a ready-to-run tool)
- `benchmarks/khal-trash/` a ready-to-run test of the full team on a real app ([how to run it](benchmarks/khal-trash/README.md))
- `project-log/` finished tasks, handoffs, Phase 4 calibration data and analysis

## Use
```
./install.sh global            # agents, skills, Codex rules and the Codex lead profile
./install.sh project ~/code/x  # templates and hooks into a project (needs git init)
./scripts/models-check.sh      # every ~2 weeks
sh scripts/test-hooks.sh       # after changing a hook
```
After `project`, commit `.gitattributes`, `.githooks/`, `.workflow/`, `AGENTS.md` and `CLAUDE.md` on main (`ALLOW_MAIN=1 git commit`)
before creating worktrees. Hooks only run in a worktree if they are committed.

## Usage readings
Run `python3 scripts/usage.py` to see the 5-hour and weekly limits for Claude and Codex.
Add `--json` for machine-readable output. The readings come from local activity on this machine.
For Copilot, use `/usage` in the Copilot CLI.

`scripts/claude-statusline.py` shows what is left and saves it to `~/.claude/usage/claude-limits.json`.
To switch it on, add this to `~/.claude/settings.json`. It replaces any status line you already have.

    "statusLine": {
      "type": "command",
      "command": "python3 ~/Projects/tstack/scripts/claude-statusline.py"
    }

Then send one message in Claude Code in a terminal. Limits appear only after the first reply.
Test with `python3 scripts/test-statusline.py`. Not yet run inside Claude Code; untested on Windows.

### Decision card

Before assigning a task, run `python3 scripts/route.py --tier 1 --pick codex` with its tier and
preferred provider. The route is automatic when a current 5-hour reading and logged median cost
leave more than 30%. For Opus and Astra the weekly window must leave more than 30% too; otherwise the
card asks for your approval. For other models, weekly limits only trigger a warning.
Otherwise the card shows the options, known costs and readings, and reset times. Use `--critical`
for critical tasks and `--json` for structured output. Readings older than 15 minutes
(`--max-age`) are not used. Enter Claude figures with `--claude-5h-left` and `--claude-weekly-left`
(percent left), and use `--claude-source app` when they come from the desktop app's usage tool.
To override a saved reset time, use `--claude-5h-resets` or `--claude-weekly-resets` with the matching
percent left and a time in epoch seconds or ISO 8601 with a UTC offset or `Z`. Task costs come only from
the `.workflow/log.csv` of the git project you run it from (or `--log`); the card's `Log:` line names
it. With fewer than 3 logged tasks per tier and provider they are unavailable.

### Execution path

`python3 scripts/plan.py` reads `.workflow/TASKS.md` (columns `Depends`, `Tier`, `Critical`) and
`.workflow/claims.md`, and prints each task's path (direct, single builder, parallel builders,
dependency-aware builders) with a one-line reason, then the waves. Tasks with overlapping claims go to
different waves. `--json` for structured output. Test with `python3 scripts/test-plan.py`.

### Running agents, reviews, and measurement

- `python3 scripts/agent-run.py codex|claude --task T-N --role builder|researcher|reviewer|rescuer|verifier --worktree DIR ...`
  runs one agent in its task worktree and refuses the lead's own checkout or the main worktree.
  Codex builds use `--sandbox workspace-write`, and reviews use `--sandbox read-only`. After a build
  or rescue, the runner checks the task branch and committed range with the caller's claims hook.
  It appends one row with the result, times and tokens to `.workflow/runs.csv`. Test with
  `python3 scripts/test-agent-run.py`.
- The researcher reads the repo and writes notes only in `docs/research/`. Codex uses cached search
  by default. Approve live search in chat before it runs, including all Claude researcher runs.
  The guard rejects changes outside `docs/research/`. Other Codex roles run with web search disabled.
- The verifier runs the builder agent with instructions to run the tests and the spec's real-result
  check, then report the output. The review guard rejects any worktree change it detects.
- `python3 scripts/review-guard.py snapshot|verify WORKTREE FILE` detects any change a reviewer makes
  to HEAD, branches, the index, or tracked and untracked files. Ignored files are not checked.
  Test with `python3 scripts/test-review-guard.py`.
- `python3 scripts/telemetry.py` reads per-session Codex token totals from `~/.codex/sessions`
  (`codex-session`), records runs (`record-run`), and sums a task's timing (`task-summary`).
  Test with `python3 scripts/test-telemetry.py`.
- `python3 scripts/usage.py --compare START.json END.json --started EPOCH` gives the percent used in each
  window between two saved readings, or the reason it cannot.
- `python3 scripts/plan.py --archive T-N` moves a merged task to `project-log/tasks.md` and releases its
  claim. It refuses a task with no `log.csv` row or no lead row in `runs.csv`, and a builder-path task
  with no builder run unless `path_reason` starts with `override:`. It also refuses the lead's own
  code without a review verdict, a `small:` mark on a task that is not small, and a probe while a
  task it covers has no `defects_later` count.
- `python3 project-log/calibration/analyze.py` reproduces the Phase 4 statistics
  ([inputs](project-log/calibration/README.md)); test with `python3 scripts/test-calibration.py`.

## Mac and Windows
Same commands on both. On Windows, install Git for Windows and run them in Git Bash; the installer
copies instead of symlinking, so rerun it after pulling changes. Not yet tested on real Windows.

## Choosing the lead
- Claude leads: open Claude Code (Sonnet by default, `/model` for Opus). Auto mode approves safe steps.
- Codex leads: open Codex and pick the model with `/model`. In the desktop app, choose **Approve for
  me**; in a terminal, run `codex --profile tstack-lead`. Both are Codex's counterpart of auto mode.
  Role permissions on each side: [docs/permissions.md](docs/permissions.md).
Both read `.workflow/LEAD.md`, so you can switch between tasks. Chat history does not carry over.

## Rules in short
- One feature branch per feature; one `feat/<task-id>` branch per task. Agents never touch main.
- Each task lists its files in `.workflow/claims.md`; the pre-commit hook enforces it. A builder that needs
  another file (unclaimed, outside critical zones) reports it and leaves it unstaged until the lead
  extends the claim.
- The pre-commit hook runs the configured `lint` command in `AGENTS.md` and blocks on failure or a
  missing tool. Dependency file changes, including files on an optional `deps:` line, require
  `feat/<task-id>` with `Critical` set to `yes` for that task. Merge commits skip the dependency check.
- The lead chooses models; Opus and Astra need your approval only when under 30% is left in either window.
  Real data and merging always need your approval.
- Every task: the lead runs the tests and a check of the real result itself. Review by the other provider
  for critical, production, weakly tested, uncertain or retried work, and for code the lead wrote
  itself. If that provider is unavailable, a fresh session of the same provider reviews non-critical
  work, and you choose for critical work. Work based on live research
  counts as uncertain. At tier 2 or above, if the builder and lead use the same provider, run a review
  by the other provider and a verifier.
- Small changes (tier 0, text or a version number only, one or two files) need one task and no spec,
  review or probe.
- Claude and Codex share one deny list: no `--no-verify`, no force-push, no push to `main`, no `.env`
  reads (Claude settings snippet; Codex rules and lead profile).
- Claude and Codex builders and rescuers commit verified checkpoints on `feat/<task-id>`. The
  Codex runner adds only the linked and common Git directories as writable roots for these roles.
  Network access stays disabled. Approve `claude -p` calls when asked. Never turn off the sandbox.
- Codex reviewers are read-only by how Codex is launched (`sandbox_mode` in the agent file is ignored).

## Results so far
Each phase's write-up has the method, numbers and limits. All are exploratory: one to a few runs per setup.

| Phase | What was tested | Main finding | Write-up |
|---|---|---|---|
| 3 | One Sonnet agent vs the full workflow on Commit0 tinydb and marshmallow | Same score; the workflow took 4 to 6 times as long (2 vs 13 min, 7 vs 29 min) and 2 to 3 times the Claude 5-hour points, plus Codex | [tinydb](docs/phase3-results.md), [marshmallow](docs/phase3-results-marshmallow.md) |
| 4 | Copilot size and tier estimates on 12 tasks | Size tracked time as well as human sizes (Spearman 0.67 vs 0.66) but added nothing beyond them; tier barely varied. Not expanded | [phase4-results.md](docs/phase4-results.md) |
| 5 | Operational reliability | Builds run in the right worktree (`agent-run.py`), reviewer is tool-limited and checked (`review-guard.py`), times and tokens logged per run | [spec](docs/specs/phase5-reliability.md) |
| Lead trim | `LEAD.md` cut from 1,888 to 907 words: rules that code enforces became checks or pointers | The first round missed its bar (one run skipped `plan.py` and logging); a 4-line "Every task" list fixed it | [lead-trim-results.md](docs/lead-trim-results.md) |
| Log check | `--archive` refuses tasks without log rows; first delegated task under the new `LEAD.md` | Logging met in 2 of 2 runs (5 of 6 missed it before). One lead skipped delegation for a fair reason without marking it in the log, which led to the path override check | [log-row-check-results.md](docs/log-row-check-results.md), [path-override-results.md](docs/path-override-results.md) |
| Permissions | Codex builders commit checkpoints with only Git data writable | Checkpoints worked; network and other folders stayed blocked. Write access to shared Git data is broader than one branch | [permission-parity-results.md](docs/permission-parity-results.md) |
| 7 | A: Sonnet alone. B: Opus lead, one Codex builder, Sonnet reviewer. C: same with 2 to 3 parallel builders. 6 workloads | A solved 4 of 6 and was fastest everywhere. B and C solved 6 of 6 at 2 to 13 times A's time. The gain likely came from the Opus lead's planning (Opus vs Sonnet is a confound). Parallel builders paid off only when the work after the base task was large and divisible (1 of 4) | [phase7-results.md](docs/phase7-results.md) |

What this means for use today: for small, well-specified tasks and familiar code, let the lead do the work
directly (LEAD.md already sends tier 0 to 1 tasks of one or two files down the direct path). Delegate when a
task is underspecified and needs planning. Use parallel builders only when the remaining work splits into
large, similar-sized parts.

## Next
See [project context](docs/project-context.md#next-steps): Phase 6 on real projects.

## Unverified
Whether `/codex:rescue` can target a named Codex agent (research says no). Builds no longer use it.
The `claude -p` commands in `procedures/calling-agents.md`. PowerShell deny rules. Codex rules and the
lead profile on Windows. A desktop Codex lead session with **Approve for me** (pending). Astra's exact model ID (see `codex debug models`).
