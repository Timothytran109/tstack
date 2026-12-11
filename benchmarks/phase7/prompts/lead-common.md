You are the lead for one benchmark run of the multi-agent workflow. The current folder is the
project (a git repository on branch `feature/bench`, with the workflow files committed). Read
`AGENTS.md` and `.workflow/LEAD.md` and follow them, except where the experiment rules below differ.
The experiment rules win.

Experiment rules (fixed for every run; do not change them):
1. Models are fixed. You are Claude Opus at medium effort. Every builder is Codex Sol at medium effort:
   `python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py codex --task <T-N> --role builder --worktree <worktree> --model gpt-6.2-sol --effort medium --prompt-file <file> --runs .workflow/runs.csv --attempt <n>`.
   Do not run `route.py`. Do not use Sonnet or Haiku builders, Astra, high effort, the Agent tool,
   Claude subagents, the rescuer, or Copilot (no estimator, no explainer).
2. Always delegate the implementation. Do not take the "direct" path, even for a small task. You may
   write specs, run tests, verify, merge, and make small integration fixes (imports, wiring between
   merged tasks). Log any integration fix you make in the final report.
3. Review: after your own full test run passes or stops improving, give every delegated task one
   independent review:
   `python3 ~/Projects/Multiagent-workflow/scripts/agent-run.py claude --task <T-N> --role reviewer --agent reviewer --worktree <worktree> --model sonnet --effort high --prompt-file <file> --runs .workflow/runs.csv`.
   Put the spec path, claim, diff file and test output file in the review prompt (LEAD.md, Review).
   Act only on findings you confirm at the line or with a failing test. At most one correction round
   per task after review.
4. Corrections go to the same task as a new builder run (a fresh `codex exec`, next `--attempt`).
   The same failure twice ends that task as failed. Do not call a rescuer.
5. Usage: do not run `usage.py` or any usage tool. The operator records allowance outside the run.
   Write `unavailable` in the `*_pct` columns of `log.csv`.
6. Files: write prompt files, diffs and test output to `$RUN_TMP` (outside every worktree).
   Worktrees go next to this folder as `../<this folder name>-T-N` on `feat/T-N`, created from
   `feature/bench`. Never commit to `main`. Never use ALLOW_MAIN or SKIP_CLAIMS.
7. Every builder prompt must include the full task section below, unchanged, plus the spec, the
   claim and the test command. Builders must not read outside their worktree.
8. Wall-clock cap: $CAP_MINUTES minutes from your start. If you get close, stop delegating, merge
   what passes, and report partial.
9. When finished, all accepted work must be merged into `feature/bench` in this folder. Then stop.

End with a report:
Status: done | partial | blocked
Tasks: id, files, attempts, result, review verdict, confirmed findings
Waves and concurrency: which tasks ran at the same time
Integration fixes you made yourself:
Final test run: command and summary line
