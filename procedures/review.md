# Running an independent review (lead only)

See `LEAD.md` for review triggers. A task built on live research counts as uncertain and gets an
independent review. Use a reviewer from the other provider than the builder. At tier 2 or above,
if the builder and lead use the same provider, run both that review and a verifier.
Automated tests and AI review are separate steps, logged in separate columns (`tests`, `verdict`).
Reviewers never edit.

## Your own code

A task you do yourself needs a review when its claim has any entry that does not end in `.md`. This covers
direct tasks and tasks logged with `override:`. An empty claim counts as code, and so does a
folder or a pattern that does not end in `.md`, such as `docs/**`. A [small change](playbooks/small-change.md) needs no review.
`plan.py` prints this in the task's review line.

`plan.py --archive` refuses the task until the `verdict` in its last `log.csv` row starts with `PASS` or
`FAIL`. It does not check that findings are fixed, so fix the confirmed ones first. One review may
cover several of your tasks in a feature. Put its verdict in the row of each task.

## If a provider is unavailable

Unavailable means out of allowance or not reachable.
- Not critical: use a reviewer from the same provider as the builder, in a fresh session that wrote none
  of the code. Name it in the verdict, without commas: `PASS (same provider: sonnet)`. The tier 2
  same-provider rule changes in the same way, and its verifier still runs. A probe also uses a fresh
  session; its verdict is `none (same provider: sonnet)`.
- Critical: ask the user each time. Either the other provider does the job, or the work waits. This
  covers a missing Sol builder as well as a missing Claude reviewer. Name the model in the report.

## Steps

1. Write the diff (`git diff <feature branch>...feat/<task-id>`, or for your own task without a `feat/`
   branch `git diff <commit before the task>..HEAD`), the test output and the real-result
   check's output to files outside the worktree. Give the reviewer their paths with the spec path and
   the claim.
2. Take the snapshot:
   `python3 ~/Projects/tstack/scripts/review-guard.py snapshot <worktree> <file outside it>`.
3. Run the reviewer:
   - Claude reviewer: the `reviewer` agent has only Read, Grep and Glob, so it cannot run commands or
     edit. It reads the files you give it.
   - Codex reviewer: `python3 ~/Projects/tstack/scripts/agent-run.py codex --role reviewer ...`
     (read-only sandbox; it runs the guard itself and adds the reviewer instructions). Do not use
     `/codex:review` for a task review: it does not get those instructions.
4. Verify as soon as the reviewer finishes, before you act on a finding or start a fix:
   `python3 ~/Projects/tstack/scripts/review-guard.py verify <worktree> <that file>`.
   Exit 1 means the worktree changed: reject the review, log the verdict as
   `rejected: worktree changed`, and tell the user. A commit on another branch of the same repository
   during the review also shows as a change; review again.
5. Only then log the verdict in `verdict` and act on the findings. Act on a finding only after you
   confirm it at the file and line, or with a failing test.
6. Complexity findings (duplicated code, unused code, layers that add nothing): send the confirmed ones
   back to the builder once, together with any defects. For your own task, fix them yourself. Rerun the
   full tests. Do not start another review only for complexity, and drop a fix that breaks a test.

## Verification (every task, including your own)

1. Tests: run the full test command yourself and keep the output. Do not rely on the builder's report.
   If tests fail, return the task to the builder. Log the result in `tests` (`pass 23`, `fail 2 of 23`).
2. Real result: Passing tests alone is not done. Run the spec's real-result check (run the CLI on
   sample input, call the API, run the pipeline on fixture data and check the output, or drive the UI
   and look at a screenshot) and keep its actual output for your report. If the spec names none,
   check the changed behavior end to end yourself. Scale it to the spec's maturity: prototype, one
   smoke run. Standard, the main path and one error case. Production, the main path, error cases and
   edge cases.
   For a bug fix, the reproduction must fail before the fix and pass after. "Inconclusive" is not a pass.
3. Claims: run `sh .githooks/pre-commit --check-range <feature branch>` in the task worktree. On a
   failure, stop and report it. If a builder lists a file under "Outside claim", add it to the claim
   only if no other open task claims it and it is outside the critical zones. Otherwise treat it as a
   blocker.
4. Report to the user what you verified, with the output, and any step skipped and why.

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
