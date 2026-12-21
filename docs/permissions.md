# Provider permissions

The table describes the workflow after the checkpoint runner and global settings are installed.
Network refers to tools and commands inside an agent session. Both clients need their service
connections.

| Role | Provider | Edit files | Run commands | Network | Web search | Commit | Push |
|---|---|---|---|---|---|---|---|
| Lead | Claude | Project files | Shell in auto mode with the deny rules | Subject to session permissions | With live-search approval | On workflow branches after tests | Feature branches with user authorization |
| Lead | Codex | Workspace files | Workspace sandbox with Auto-review | Blocked in the sandbox. Auto-review handles eligible approval requests. | With live-search approval | On workflow branches after tests and any required sandbox approval | Feature branches with user authorization and any required sandbox approval |
| Builder | Claude | Claimed files in the task worktree | Project tests and limited Git commands | No network use authorized | No | Tested checkpoints on `feat/<task-id>` | No |
| Builder | Codex | Claimed files in the task worktree | Shell in the workspace sandbox | Blocked in the sandbox | Disabled | Tested checkpoints on `feat/<task-id>` with explicit Git write roots | No |
| Reviewer | Claude | No | No. The role provides Read, Grep and Glob. | No network tools for the role | No | No | No |
| Reviewer | Codex | No | Read-only commands in a read-only sandbox | Blocked in the sandbox | Disabled | No | No |
| Researcher | Claude | Notes under `docs/research/` | No | Approved WebSearch and WebFetch | Live only, with Tim's approval for each run | No | No |
| Researcher | Codex | Notes under `docs/research/` | No under the role instructions | Blocked for sandboxed commands | Cached by default. Live requires Tim's approval. | No | No |

Claude reviewers cannot run commands because the runner permits only Read, Grep and Glob.
Codex reviewers can inspect the checkout with commands because their sandbox is read-only.
Claude has no cached search mode, so its researcher needs Tim's live-search approval for
each run. The Codex builder and rescuer get explicit write access to their linked worktree's
Git directory and the shared Git directory. Codex keeps the rest of the workspace sandbox
and disables network access for their commands. The shared directory contains configuration
and refs as well as objects. Its write access is broader than permission to commit on one
branch. Changes to shared Git configuration or hooks could affect later commands in
other checkouts. Use trusted repositories and builders. The runner checks task branch
identity and ancestry at the end. It cannot detect every intermediate ref change.
Claude's runner grants limited Git commands through its tool permissions.
[Mac spike results](permission-parity-results.md)

## Codex lead setup

`./install.sh global` installs the following files under `~/.codex/`. It preserves
`config.toml` and other rules, and reports a conflict if either destination already has
different content. This stops the global install before agents and skills are updated.
Compare the files and reconcile local edits before retrying, even for an older copy of
the shipped rules. If you use a custom `CODEX_HOME`, the CLI looks there for these files.

- `rules/tstack.rules` forbids matching Git command prefixes.
- `tstack-lead.config.toml` is an opt-in CLI config profile. It selects the named `tstack`
  permissions profile and Auto-review. Start it with `codex --profile tstack-lead`.

An explicit `--sandbox` or configured `sandbox_mode` takes precedence over the named
permissions profile. The runner passes explicit modes to keep its task and reviewer
sandboxes. Use the named profile without a conflicting mode for lead sessions that need
the filesystem denies. Keep the sandbox enabled. The desktop **Approve for me** option
and CLI command with `--sandbox workspace-write` select Auto-review for approval requests.
Check which sandbox policy the client activated. Auto-review routes approval requests.
The selected sandbox enforces filesystem and network permissions.
[Setup](../SETUP.md#4-settings)

## Deny coverage

- The Git rules cover common direct `--no-verify` calls, commit's `-n` form, force options
  such as `-f` and `--force-with-lease`, and explicit main refspecs on `origin` and
  `upstream`. They also forbid common bulk pushes that can include main. Regular feature
  pushes such as `git push -u origin feat/T-55` can proceed subject to session permissions.
- Codex matches literal token prefixes. It cannot express Claude's wildcard denies for
  arbitrary argument positions and token substrings. Examples outside the rules include
  a hook flag after an arbitrary commit message, an arbitrary remote or source ref in a
  push to main, and a force option with an arbitrary ref value. Aliases, wrappers and
  Git configuration can change what an unmatched command does. Other gaps include
  `git -C <dir>`, `git -c <setting>`, path-qualified executables, combined flags such as
  `-nm`, `--force-with-lease=<ref>` and refspecs such as `feat/x:main`.
- The runner checks the committed range after each builder or rescuer run. The lead runs
  `.githooks/pre-commit --check-range <base>` before each merge. This checks the final diff
  against the committed claim and can reject an out-of-claim change even if the commit
  skipped its hook. It cannot prove each hook ran, prevent pushes or protect file reads.
  Range mode does not rerun lint or dependency checks. The hook's `ACMD` filter omits
  file type changes. Review the complete diff and run tests on the committed tree,
  especially if the runner reports pending edits.
  The project pre-push hook checks the destination ref for main or master. Remote branch
  protection, when configured, can enforce push restrictions independently of local hooks.
- While active, the named profile denies sandboxed access to `.env` and `.env.*` at any
  depth within workspace roots. The file deny is scoped to those roots and the selected
  profile. Review any approval request to run a command outside the sandbox. The workflow
  rule against accessing real data and credentials applies in every role.

The installer suite checks both providers' deny contracts. To inspect a single rule
decision without running the Git command, use:

```sh
codex execpolicy check -r ~/.codex/rules/tstack.rules -- git push origin main
```

[Codex rules](https://developers.openai.com/codex/rules) ·
[Permissions](https://developers.openai.com/codex/permissions) ·
[Auto-review](https://developers.openai.com/codex/agent-approvals-security)
