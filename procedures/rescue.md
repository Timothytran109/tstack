# Rescue (lead only)

Use after the same failure twice, or about 2x the estimate.

1. Call the rescuer from the other provider than the builder, once, on Sonnet high or Sol high. Never
   start a rescue on Opus or Astra.
   - Codex: `agent-run.py codex --role rescuer` (see `calling-agents.md`); it adds the rescuer
     instructions, including when to report ESCALATE.
   - Claude: `agent-run.py claude --role rescuer --agent rescuer`, or the `rescuer` agent from a Claude
     lead.
   Give it the task ID, worktree path, spec, failure logs and a summary of the earlier attempts.
2. The rescuer either fixes the task (small fix inside the claim), returns a diagnosis with 1 to 3
   options (wrong spec or a redesign), or reports `ESCALATE: Opus` or `ESCALATE: Astra` with why.
3. On ESCALATE, you may run one more rescue on that model, under the model rule in `LEAD.md`: say why
   in one line, and ask the user first if under 30% is left in either window or the reading is
   unavailable.
   - Opus: set `model` to opus on the Agent call (from Codex: add `--model opus` to `claude -p`).
   - Astra: pass `--model <Astra model name>` to `agent-run.py codex --role rescuer`.
4. A rescue or retry always gets an independent review (`LEAD.md`).
