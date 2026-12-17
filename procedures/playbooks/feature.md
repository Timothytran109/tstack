# Playbook: feature (lead only)

Adds to the normal flow in `LEAD.md`; it replaces no step there.

1. Spec first: if there is none, ask the user to run `/spec` (`$spec` in Codex).
2. Reuse before building. Before writing the spec's technical parts, look for a function or pattern in
   this repo and for a library the project already uses. For a new dependency or an API you are unsure
   of, look it up (Matt Pocock's `research` skill, or web search) and cite the source in the spec.
   Never fill a gap from memory; if you cannot check it, write it down as an assumption.
3. Builder prompt: ask for the `tdd` skill when the logic has clear inputs and outputs.
4. Real result: for a UI change, drive the app with the `playwright-cli` skill and keep the snapshot or
   screenshot. Report only during the check; fixes go back to the builder.
