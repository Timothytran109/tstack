# Full Self-Coding (lead only)

Open before planning only when root `AGENTS.md` enables the mode. This procedure
overrides conflicting path, model, effort and check-in rules in `LEAD.md` and its
procedures. Keep branches, claims, hooks, verification, probe and [logging](logging.md).

## Questions and approvals

Ask plain product questions such as "Should people need an account?" Make technical
choices yourself. Record important choices and reasons in the project's
`docs/decisions.md`. Get plan approval once and report at the end.

Stop and explain before spending money, using real data or passwords, deleting data,
putting anything online, merging to `main`, creating an account or using a hosted
service. Get explicit approval even after plan approval. Check with sample data.

## Routing and handoff

Run `route.py --tier <n> --pick <claude|codex>` from the project. In mode, `--pick`
names the lead's provider.

### Mode-only arguments

- `--role lead|builder|reviewer|researcher` (default `builder`)
- `--builder-provider claude|codex` for a review
- `--text` for a small text edit
- `--retry` after a documented failed build
- `--unavailable MODEL` for an unavailable model (repeatable)
- `--critical` for critical work

Pass the `AUTO:` provider, model and effort to the [agent runner](calling-agents.md).
`WAIT:` exits 3. Do not start an agent on a wait.

| Work | First choice | Backup |
|---|---|---|
| Plan and lead | Current Opus or Astra session | The other lead model |
| Build code, including hard and critical tasks | Sol medium | Sonnet medium for ordinary work |
| Review an ordinary Sol build | Sonnet high | Opus medium if Sonnet is unavailable and Claude has room |
| Review a critical Sol build | Opus medium | None. Wait. |
| Review a Sonnet build | Astra | Sol if Astra is unavailable and Codex has room |
| Small text edit or research | Sol low | Haiku for ordinary work at a supported effort |

Review at the effort `route.py` gives. For builds, use high only to retry a documented
failed build. Keep builder web access off. Send lookups to the
[researcher](playbooks/feature.md#research-for-a-task). Get approval for live search.

Either window (five-hour or weekly) is low at 30% remaining or less. Use projected
allowance if cost is known. Otherwise use fresh readings and label cost unknown.
Refresh stale or missing readings. Use an eligible ordinary backup with known
capacity or wait. Models on the same provider share its limit.

Switch ordinary work without asking. Treat uncertain risk as critical. Check build
and review capacity before critical work. Wait for reset if either provider is low.
If the lead is low, save the handoff for a new session with the other lead model.
If both are low, save and wait for reset. Record switches and reasons in both handoff and report.

## Delegation and review

Delegate implementation, even one-file code. Keep dependency waves and claim overlap
checks. Use the [small-change rules](playbooks/small-change.md) only for actual text edits.
Treat unclear cases as code.

Before integrating or archiving code, require recorded builder or rescuer and
other-provider reviewer runs for that task, with a passing review verdict. Only the
verification skill below permits a lead override.

## Skills, roles and reviews after PRs #55 and #57

Follow the [feature playbook](playbooks/feature.md) and [review procedure](review.md).

- Name up to three builder skills from the playbook. For new UI, name `frontend-design`
  and describe the product and users. For sign-in, user input, personal data or an
  outside service, name `security-and-hardening`. The spec and `AGENTS.md` take precedence.
- Follow the playbook to make `skills/verify-<app>/` yourself when the app first works.
  Builders cannot start the app. Log `override: must run the app`. Every
  claimed path must be under one such folder. If any claim does not end in `.md`,
  get a review from the provider other than the lead's.
- Send confirmed complexity findings back once and rerun the full tests. Complexity
  alone permits neither high effort nor another review. `PASS-WITH-NOTES` passes.
- Run Codex reviews with `agent-run.py --role reviewer`. Never use `/codex:review`.
  Pass the routed model and effort because the role files default to high.
- Code waits for an eligible reviewer. A probe may use a fresh same-provider
  session and keeps its own verdict rules.
- Tool-specific skills such as `expo/skills` are optional. Read their files, explain
  what they run, install or send, and ask before copying them.
- A new dependency is critical.
- For an exposed secret, stop and report the file, line and commit. Omit the
  value. Explain how the user can replace the key. Agents must never replace
  keys or rewrite history.

## App defaults

Ask, "Should people be able to sign in and see their saved information on another device?"
Use HTML, CSS and JavaScript. Browser storage is free and needs no account, build
service or database service. Clearing browser data can remove it.

For sign-in or shared data, keep the pages and add only the parts of
[Supabase](https://supabase.com/docs/guides/auth) needed for managed sign-in or a
shared database. The owner needs an account. Check current
[prices and limits](https://supabase.com/pricing), including pauses on the free plan.
Hosting and domains can cost extra. Test access with sample users before real data.

Use Expo to serve Android and iOS from one project. Record the setup and reason in
`docs/decisions.md`. Record a reason for any departure.

## Final report

1. What you built.
2. Screenshots or sample output.
3. Steps to try it.
4. Choices and reasons.
5. Model switches and reasons.
6. Known problems.

Report only switches, reviews, screenshots and tests you can verify.
