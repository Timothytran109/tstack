# Full Self-Coding results

T-71 trial on 2026-12-23, for [the spec](specs/full-self-coding.md). The app is a disposable reading list page, made in a new
project set up with `install.sh project` and the line `Full Self-Coding: on`. Only sample titles were used.

## Questions and answers

The request was "I want a simple reading list web app where I can add books."

| Question | Answer |
|---|---|
| Should people be able to sign in and see their saved information on another device? | No |
| Should the list still be there after you close the page? | Yes |

The answers came from the approved trial plan. Nobody answered them live, so the trial does not show how a real person
reacts to the questions.

## Task log

| Task | Run | Model and effort | Seconds | Result |
|---|---|---|---|---|
| T-1 page | Build | Sonnet medium | 32 | 9 tests passed |
| T-1 page | Review | Astra medium | 63 | FAIL |
| T-1 page | Fix | Sol high | 227 | 12 tests passed |
| T-1 page | Review | Opus medium | 282 | PASS |
| T-2 verification skill | Lead, `override: must run the app` | Opus | 13 | Its own steps ran once from start to cleanup |

The first review found that `load()` accepted a saved title made only of spaces, so the page showed an empty bullet. It also
found an unused `novalidate` attribute. Both were fixed. The three new test cases failed before the fix and passed after it.

Skills named in the prompts:
- T-1 build: `tdd`, `frontend-design`, `security-and-hardening`.
- T-1 fix: `tdd`.

`plan.py --archive T-1` ran in a copy of the project with the second review removed. It refused with exit 2:

```text
plan.py: T-1: record a successful reviewer run in .workflow/runs.csv after the code is ready; nothing changed
```

With the review recorded, the same command archived the task.

## Model switches

These are the live router results during T-1. Every command starts with `route.py --tier 2 --pick claude`. Claude's own
readings, passed as extra arguments, are left out here.

| Step | Rest of the command | Output | Outcome |
|---|---|---|---|
| Build | none | `AUTO: claude Sonnet medium. Switch from Sol to Sonnet. Sol: Codex 5-hour has 8% left (30% or less) (cost unknown). Sonnet has room (cost unknown)` | Built without asking |
| First review | `--role reviewer --builder-provider claude` | `WAIT: Astra: Codex 5-hour has 8% left (30% or less). Sol: Codex 5-hour has 8% left (30% or less)`, exit 3 | Not started |
| First review, after the Codex reset | same | `AUTO: codex Astra medium. Astra has room` | Ran |
| Fix | `--role builder --retry` | `AUTO: codex Sol high. Sol has room (cost unknown)` | Ran |
| Second review | `--role reviewer --builder-provider codex` | `AUTO: claude Opus medium. Opus has room` | Ran |

Right after the reset, `usage.py` printed `Codex 5-hour: reading unavailable (reset time has passed)`. One very small Codex
run gave a new reading of 100% left. The router would otherwise have waited on the missing reading.

## Routing with synthetic readings

Both commands used the same readings and an empty cost history: Codex 30% left (5-hour) and 80% (weekly), Claude 80% in both.

```text
$ route.py --tier 2 --pick claude
AUTO: claude Sonnet medium. Switch from Sol to Sonnet. Sol: Codex 5-hour has 30% left (30% or less) (cost unknown). Sonnet has room (cost unknown)
exit 0

$ route.py --tier 2 --pick claude --critical
WAIT: Sol: Codex 5-hour has 30% left (30% or less) (cost unknown)
exit 3
```

With `--json`, the critical result has `"pick": null`. No builder was started for it.

## Mode off again

In a copy of the project with the line set to `off`:

| Command | Result |
|---|---|
| `route.py --tier 2 --pick claude` | `DECISION CARD`, exit 0 |
| `plan.py`, with T-1 still open | `review: required (tier 2 or 3)`, the usual rule |
| `route.py --tier 2 --pick claude --role reviewer` | `Full Self-Coding mode is off. Enable it to use the role routing options.`, exit 2 |

## Report to the user

1. **What was built.** A one-page reading list. You type a title and press Add or Enter. The list stays after a reload.
2. **Screenshot.** ![Reading list with two books and the blank-title message](full-self-coding-reading-list.png)
3. **Try it.** In the project folder run `python3 -m http.server 8765 --bind 127.0.0.1`, then open `http://127.0.0.1:8765/`.
4. **Choices.** Plain HTML, CSS and JavaScript with browser storage: free, no account and nothing to install.
5. **Model switches.** Sonnet built the page because Codex was low. The review waited for the Codex reset.
6. **Known problems.** Books cannot be removed or edited. The list stays in one browser, and clearing browser data deletes it.

## Browser check

A real browser showed: the empty message, trimming, an emptied and focused field, Enter to add, the blank-title message, the
list after a reload, `<b>x</b>` as plain text, no sideways scroll at 375 pixels, and an empty list for both kinds of damaged
data. There were no requests to other sites and no page errors.

## Limits

- Tested on macOS only. Windows and Linux were not tested.
- The keyboard check covered typing and Enter, not a full Tab order.
- One small app is not proof for large or critical projects. The critical wait was tested with synthetic readings only.
- The trial's `log.csv` has `unavailable` in all its usage columns. The start and end readings were not saved for
  comparison. The Codex 5-hour window also reset during T-1.
- T-1 took 3.5 hours of clock time, mostly the wait for Codex. The agents worked for about 10 minutes.
