# Running an independent review (lead only)

See `LEAD.md` for review triggers. A task built on live research counts as uncertain and gets an
independent review. Use a reviewer from the other provider than the builder. At tier 2 or above,
if the builder and lead use the same provider, run both that review and a verifier.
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

## Verifier

Run `agent-run.py` with `--role verifier` as shown in `calling-agents.md`. The runner puts the verify
instructions first in the builder's prompt. The verifier runs the tests and the spec's real-result
check, reports the output, and changes nothing. The runner uses the same guard as for a review and
logs the run as `verifier` in `runs.csv`. A worktree change rejects the run with exit 3 and the
result `rejected: worktree changed`. Ignored test files are outside the guard's scope.

## Researcher guard

`agent-run.py --role researcher` uses the same guard with `verify --allow docs/research/`.
Changes under `docs/research/` are kept. Changes to other checked paths or to the index, HEAD, refs
or stash reject the run with exit 3 and the `runs.csv` result `rejected: changed outside docs/research`.
