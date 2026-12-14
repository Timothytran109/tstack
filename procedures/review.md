# Running an independent review (lead only)

When a review is needed is in `LEAD.md`. The reviewer comes from the other provider than the builder.
Automated tests and AI review are separate steps, logged in separate columns (`tests`, `verdict`).

1. Write the diff (`git diff <feature branch>...feat/<task-id>`), the test output and the real-result
   check's output to files outside the worktree. Give the reviewer their paths with the spec path and
   the claim.
2. Before the review, run
   `python3 ~/Projects/Multiagent-workflow/scripts/review-guard.py snapshot <worktree> <file outside it>`;
   after it, `python3 ~/Projects/Multiagent-workflow/scripts/review-guard.py verify <worktree> <that file>`.
   Exit 1 means the worktree changed: reject the review, log the verdict as
   `rejected: worktree changed`, and tell the user. A commit on another branch of the same repository
   during the review also shows as a change; review again.
3. Run the reviewer:
   - Claude reviewer: the `reviewer` agent has only Read, Grep and Glob, so it cannot run commands or
     edit. It reads the files you give it.
   - Codex reviewer: `python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py codex --role reviewer ...`
     (read-only sandbox; it runs the guard itself and adds the reviewer instructions) or `/codex:review`.
4. Log the verdict in `verdict`. Act on a finding only after you confirm it at the file and line, or
   with a failing test.
