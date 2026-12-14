---
name: spec
description: Plan a feature and write the user's sections of its spec in docs/specs/. Use when the user asks to plan or spec a feature. Not for building it.
disable-model-invocation: true
---
# Spec

Write `docs/specs/<feature>.md` from `docs/specs/SPEC-TEMPLATE.md`. Plan only; do not build.

1. Check that a `grilling` skill is available and say so. If it is not, stop with:
   "install Matt Pocock's skills plugin".
2. Look up facts yourself in the code and official docs. Ask the user only for decisions.
3. Small, clear task: skip the interview. Otherwise run `grilling` in rounds of numbered questions,
   each with your recommended answer. The user may accept the recommendations in bulk.
4. Ask about a setting (maturity, check-in level, pace, learning, models) only when the request leaves
   it unclear.
5. Stop asking when the acceptance criteria are testable and no open question changes design, cost
   or risk.
6. Write only the user's sections: Goal, Acceptance criteria, Real-result check, Out of scope,
   Constraints, Maturity, Run settings, Assumptions, Open questions. Leave the lead's sections as the
   template has them.
7. Planning approval: explicit for substantial new projects, conditional for routine work, automatic
   only when the user authorizes it.
8. For a substantial project, suggest that the other provider read the finished spec once.
