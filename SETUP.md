# Setup guide

For a person, or for Claude or Codex setting up a machine. Done once per machine. It sets up tstack
(builds) and [tplan](https://github.com/Timothytran109/tplan) (plans).
Status: tstack steps run on one Mac (2026-12-07). Windows steps are untested.

New here? Do steps 1 to 5 in order, then follow [How to use it](README.md#how-to-use-it). For a new
project, tplan does step 6 with you.

## Before you start
You need:
- **GitHub:** a free account. The tstack and tplan repos are private, so ask the owner to invite you to
  both, and accept both invitations. Without access, GitHub says "not found".
- **Claude:** a plan that includes Claude Code. Used here with Claude Pro.
- **ChatGPT:** a plan that includes Codex. Used here with ChatGPT Edu.
- **GitHub Copilot:** optional. The workflow does not call it.

## If you are an agent following this
- Run the checks first and install only what is missing.
- The user does every sign-in. Never ask for, type or print passwords, tokens or one-time codes.
- Ask before installing software or changing anything outside this repo.
- Stop at the first unexpected error and report it.

## 1. Install the tools
Check: `git --version; gh --version; node --version; python3 --version; claude --version; codex --version`

| Tool | Mac | Windows (PowerShell) |
|---|---|---|
| Git | `xcode-select --install` | `winget install Git.Git` |
| GitHub CLI | `brew install gh` | `winget install GitHub.cli` |
| Node.js (for the Codex plugin) | `brew install node` | `winget install OpenJS.NodeJS` |
| Python 3 | included with the command line tools | `winget install Python.Python.3.13` |
| Claude Code | `curl -fsSL https://claude.ai/install.sh \| bash` | `irm https://claude.ai/install.ps1 \| iex` |
| Codex | `brew install --cask codex` | `npm install -g @openai/codex` |
| Copilot CLI (optional) | `brew install --cask copilot-cli` | `winget install GitHub.Copilot` |

Homebrew (`brew`) comes from https://brew.sh. Open a new terminal after installing.
A desktop app does not necessarily add these terminal commands.
If `claude` is not found on Mac: `echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc`, then open a new terminal.

## 2. Sign in (the user does this)
- GitHub: `gh auth login --hostname github.com --git-protocol https --web`, then `gh auth setup-git`.
  GitHub does not accept account passwords for git.
- Claude Code: run `claude`, follow the browser prompts.
- Codex: `codex login` with the ChatGPT account, then `codex login status`.
- Copilot (optional): run `copilot`, type `/login`, then `/exit`.

## 3. Get this repo and install the agents and skills
On Windows run these in Git Bash, and use `python` if `python3` is not found.
Keep the clone outside synced folders such as OneDrive, and do not move it afterwards.

    git clone https://github.com/Timothytran109/tstack.git ~/Projects/tstack
    cd ~/Projects/tstack
    ./install.sh global --dry-run     # prints only; changes nothing
    ./install.sh global

The lead's instructions refer to `~/Projects/tstack` on every machine. If your clone is somewhere else,
link that path to it once, before `./install.sh global`.

- Windows (PowerShell, no administrator rights needed; untested):

      New-Item -ItemType Directory -Force "$HOME\Projects"
      New-Item -ItemType Junction -Path "$HOME\Projects\tstack" -Target "<full path to your clone>"

- Mac: `mkdir -p ~/Projects && ln -s "<full path to your clone>" ~/Projects/tstack`

Check: `python3 ~/Projects/tstack/scripts/plan.py --help` prints the usage text. To remove a junction, use
`cmd /c rmdir "$HOME\Projects\tstack"` in PowerShell. Do not use `rm -rf`, which can delete the clone's files.

`global` installs builder, researcher and reviewer into `~/.claude/agents` and `~/.codex/agents`,
skills into `~/.claude/skills` and `~/.agents/skills` (Codex), and the Codex rules and lead profile.
The agent files come from `roles/`.
After changing a role, run `python3 scripts/gen-agents.py` and rerun `./install.sh global`. The
installer backs up conflicting skills and agents, and retired agents including the Copilot explainer, as
`<name>.bak.<timestamp>`.

### Matt Pocock's skills plugin
tplan and the `spec` skill use its `grilling` skill for the interview. The playbooks use its `tdd`,
`diagnosing-bugs`, `codebase-design` and `prototype` skills. Install it in both tools
([source](https://github.com/mattpocock/skills)):

    claude plugin install mattpocock-skills@claude-plugins-official
    codex plugin marketplace add mattpocock/skills
    codex plugin add mattpocock-skills@mattpocock

Check: `claude plugin list` and `codex plugin list` both show `mattpocock-skills`.

### tplan
Mac:

    git clone https://github.com/Timothytran109/tplan.git ~/Projects/tplan
    mkdir -p ~/.claude/skills ~/.agents/skills
    ln -s ~/Projects/tplan/skills/tplan ~/.claude/skills/tplan
    ln -s ~/Projects/tplan/skills/tplan ~/.agents/skills/tplan

Windows, in Git Bash (untested). This copies the skill instead of linking it:

    git clone https://github.com/Timothytran109/tplan.git ~/Projects/tplan
    mkdir -p ~/.claude/skills/tplan ~/.agents/skills/tplan
    cp -R ~/Projects/tplan/skills/tplan/. ~/.claude/skills/tplan/
    cp -R ~/Projects/tplan/skills/tplan/. ~/.agents/skills/tplan/

### Optional: UI checks and copied skills
For UI work, install the Playwright CLI once per machine: `npm install -g @playwright/cli@0.1.27`.
Copied skills keep their upstream license and an `UPSTREAM.md` with the source and commit.
`python3 scripts/check-upstream.py` says whether any copied skill has a newer upstream version; it
changes nothing. Update a copy only through a reviewed PR.

## 4. Settings
- Claude Code (Sonnet default, deny rules for all projects):
  `python3 scripts/setup-claude-settings.py --auto-context`
  Leave out `--auto-context` to keep your own auto-compact sizes.
- Codex plugin for Claude Code:

      claude plugin marketplace add openai/codex-plugin-cc
      claude plugin install codex@openai-codex

- Codex default model: run `codex`, `/model`, choose Sol with medium effort. The lead picks Astra itself
  when a task needs it, and asks you first when 30% or less is left in either window.
  Check: `grep '^model' ~/.codex/config.toml`
- Codex lead approvals. In the desktop session's permissions menu, select **Approve for me**
  (Auto-review). In the terminal, launch `codex --profile tstack-lead` to use Auto-review
  and the workspace `.env` file deny profile installed by `global`.
  For a session that uses an explicit sandbox mode, the terminal equivalent of **Approve for me** is:

      codex --sandbox workspace-write --ask-for-approval on-request -c approvals_reviewer=auto_review

  An explicit sandbox mode takes precedence over named permissions. It can come from a launch
  flag or a loaded config file. To use the `tstack` profile, launch without an explicit mode and
  remove any conflicting `sandbox_mode` from the settings used by that session. The Git rules
  load separately. Check the active permissions after starting the session.
  [Role permissions and policy limits](docs/permissions.md)
- Review gate off, once per project folder: inside `claude`, run `/codex:setup --disable-review-gate`.

## 5. Check the connections
Each uses a little of that allowance.

    claude -p "Reply with only the word OK"
    codex exec --skip-git-repo-check "Reply with only the word OK"

A `codex exec` warning about approvals is expected: it cannot stop to ask.

Then check tplan: open a new Claude Code session and type `/tplan`. It should appear in the list of
commands. In Codex, type `$tplan`. If it is missing, repeat the tplan part of step 3 and open a new session.

## 6. Add the workflow to a project
Skip this for a new project planned with tplan: it does this step after you approve the spec.

    cd <project>                       # new project: git init -b main <project> first
    ~/Projects/tstack/install.sh project "$PWD"

Then fill the `<TEST_CMD>`, `<LINT_CMD>`, `<BUILD_CMD>` and zone placeholders in `AGENTS.md`, review the changes, and commit on main with
`ALLOW_MAIN=1 git commit`. That override is for the user, not for agents.

Set `lint` to a command in backticks or to `none`. The pre-commit hook blocks on lint failure or a
missing lint tool. An optional `deps:` line adds dependency names or globs to check. A dependency
file change needs a `feat/<task-id>` branch with `Critical` set to `yes` for the task in
`.workflow/TASKS.md`. Merge commits skip the dependency check.

### Full Self-Coding

The mode is off by default. Add this standalone line to the project's root
`AGENTS.md` to turn it on.

```text
Full Self-Coding: on
```

Change that line to `Full Self-Coding: off` to turn it off. Commit the line so a
fresh clone uses the same setting. Projects without the line use the usual workflow.

### Folder rules

Use folder rules when one part of a project needs rules that the rest does not, such as a critical zone
or a folder with its own conventions. Keep rules for the whole project in the root `AGENTS.md`.
Add two files to the folder:

- `AGENTS.md`: the rules for that folder. For a critical zone, start from
  [the zone template](templates/zone-AGENTS.md).
- `CLAUDE.md`: one line, `@AGENTS.md`, so Claude Code loads the same rules.

## 7. Use it
To plan with tplan first, follow [How to use it](README.md#how-to-use-it). To give the lead a task directly:
open Claude Code (terminal, or the desktop Code tab: Local, project folder, worktree off) or Codex
in the project, and start with: "You are the lead. Follow .workflow/LEAD.md." Then give the task.

The researcher uses cached search by default on Codex and writes notes under `docs/research/`.
Approve live search in chat before it runs. Claude researchers require live search. The runner
rejects changes outside the notes directory. The verifier runs the tests and the spec's real-result
check with the builder agent. The review guard rejects detected changes. [Agent commands](procedures/calling-agents.md)

## Moving from the old name (Multiagent-workflow)
The repo was renamed `tstack` on 2026-12-18. GitHub redirects the old URL. On each machine, once
(if the clone is not in `~/Projects`, use its own folder below, then add the link from step 3):

    cd ~/Projects/Multiagent-workflow && git switch main && git pull
    git worktree list        # remove finished task worktrees first: git worktree remove <path>
    cd ~/Projects && mv Multiagent-workflow tstack && cd tstack
    git remote set-url origin https://github.com/Timothytran109/tstack.git
    git worktree repair      # only if task worktrees remain
    ./install.sh global      # re-points agents and skills to the new folder

Then point the Claude status line at `~/Projects/tstack/scripts/claude-statusline.py` in
`~/.claude/settings.json`, and run `~/Projects/tstack/install.sh update <project-dir>` in each project
(a project with an edited `LEAD.md` gets `LEAD.md.new` to merge by hand).

## Updating
    git -C ~/Projects/tstack pull
    ~/Projects/tstack/install.sh global   # needed for Codex agents, and for everything on Windows
    ~/Projects/tstack/install.sh update <project-dir> [--dry-run]  # preview with --dry-run
    git -C ~/Projects/tplan pull          # on Windows, then repeat the two tplan `cp` lines from step 3

The updater preserves each project's `.workflow/TASKS.md`. If it uses the old format, add
`Depends`, `Tier`, and `Critical` after `What` in the header and separator, and add the matching cells
to every existing task row. Use the [task table template](templates/project/.workflow/TASKS.md) as a
reference. Leave `Depends` empty for independent tasks, set `Tier` to `0` through `3`, and set
`Critical` to `yes` or `no`. Fill or remove any unused example row. Verify the migration from the
project directory with `python3 ~/Projects/tstack/scripts/plan.py --json`.

The updater also adds new trailing columns to `.workflow/log.csv` (`started_at`, `ended_at`,
`elapsed_seconds`, `agent_seconds`) and `.workflow/runs.csv` (start and end times, seconds, provider,
model, effort, session id, five token columns, token source). Old rows keep their values and get empty
fields, which mean "not recorded"; a backup is kept as `<file>.bak.<timestamp>`. A file with another
header is listed under "Merge by hand". Commit the migrated files on a feature branch. Then merge
`.workflow/LEAD.md.new` by hand: Codex builds now go through `scripts/agent-run.py`, not `/codex:rescue`.

After PR (c), rerun `install.sh global` (it installs the skills and backs up the retired agents), and
merge `.workflow/LEAD.md.new` by hand if the project's `LEAD.md` was edited: it adds the `spec` skill
at the start and the probe pass. The spec template is replaced the same way as `LEAD.md`.

From 2026-12-14, `LEAD.md` holds the quality-first rules (real-result check, review triggers, model
choice) and points to step procedures in `procedures/` of this repo. `AGENTS.md` belongs to the project
and is never replaced, so copy the new "How to work" section, the claims rule and the "Outside claim"
report line from [the template](templates/project/AGENTS.md) by hand.

From 2026-12-28, the template also has a "Folder rules" line under "Multi-agent rules". Existing projects
must copy that line into their own `AGENTS.md` by hand.
