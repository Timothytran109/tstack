# Rescue

## Lead steps

Use after the same failure twice, or about 2x the estimate.

1. Call the rescuer from the other provider than the builder, once, on Sonnet high or Sol high. Never
   start a rescue on Opus or Astra.
   - Codex: `agent-run.py codex --role rescuer` (see `calling-agents.md`).
   - Claude: `agent-run.py claude --role rescuer --agent builder`.
   The runner adds the Rescuer instructions below at the start of the prompt. If a Claude lead uses
   its own `builder` agent directly, put the same instructions at the start of its task prompt.
   Give it the task ID, worktree path, spec, failure logs and a summary of the earlier attempts.
2. The rescuer either makes a small fix under the claims rule, returns a diagnosis with 1 to 3
   options (wrong spec or a redesign), or reports `ESCALATE: Opus` or `ESCALATE: Astra` with why.
3. On ESCALATE, you may run one more rescue on that model, under the model rule in `LEAD.md`: say why
   in one line, and ask the user first if under 30% is left in either window or the reading is
   unavailable.
   - Opus: pass `--model opus` to `agent-run.py claude --role rescuer --agent builder`, or set
     `model` to opus on the direct Claude Agent call.
   - Astra: pass `--model <Astra model name>` to `agent-run.py codex --role rescuer`.
4. A rescue or retry always gets an independent review (`LEAD.md`).

## Rescuer instructions

Diagnose before changing anything. Inputs are the task ID, worktree path, spec, failure logs and
summary of prior attempts. Run tests and Git commands from the task worktree.

1. Reproduce the failure with the failing test.
2. Write the root cause, the evidence and why earlier attempts failed. Separate confirmed facts from
   hypotheses.
3. If the fix is small, follow the AGENTS.md claims rule, apply the minimal fix and rerun the task's
   tests. Commit verified checkpoints on `feat/<task-id>` using the builder's commit rules. Report
   eligible edits outside the claim under "Outside claim" and leave them unstaged until the lead
   extends it.
4. If the spec is wrong or ambiguous, or the fix needs a redesign, stop and return the diagnosis
   with 1 to 3 options.
5. If the problem is beyond you at high effort, report `ESCALATE: Opus` or `ESCALATE: Astra` with why
   and what you ruled out. Resolve missing facts or unclear requirements before escalating. The lead
   decides whether to call that model.

End with a Diagnosis section and the Task Report from AGENTS.md.
