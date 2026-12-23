# Playbook: small change (lead only)

Unlike the other playbooks, this one skips steps of the normal flow in `LEAD.md`. A small change needs
one task and no spec, review or probe.

1. Check that all of these hold. If you are unsure about one, use the normal flow.
   - Tier 0 and not critical.
   - One or two named files in the claim, with no pattern or folder.
   - It changes only text or a version number, not logic.
   - No dependency file, such as `package.json`, a lock file or a file on the `deps:` line in
     `AGENTS.md`. The pre-commit hook allows those only for a critical task.
2. On a `feature/<name>` branch, write one task row (`Tier` 0, `Critical` no) and its claim. Say in
   `Done when` how you will check the result. Run `plan.py` and quote the task's line. It must say
   `Direct`.
3. Make the change in your own session. Run the full test command and one check of the real result.
   Compare the changed files with the claim: the hook checks claims only on `feat/` branches.
4. Log it ([Logging](../logging.md)): `path_reason` is `small: <reason>`, `verdict` is `none` and
   `defects_later` stays blank. Add your lead row to `runs.csv`, then run `plan.py --archive <task-id>
   --no-branch` and commit. Skip the `HANDOFF.md` step in `logging.md` unless work remains.

If the change grows past step 1, stop. Do not use the mark. Correct the task row and claim, ask for a
spec if behavior changes, run `plan.py` again and use the normal flow.

`plan.py --archive` refuses the mark on a task that is critical, above tier 0, or claims a pattern, a folder
ending in `/` or more than two files. It does not notice an empty claim, a folder written without the final
`/`, or a change to logic. Checking those is your job.
