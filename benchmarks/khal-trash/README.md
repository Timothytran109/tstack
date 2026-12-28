# khal team test

A real run of the tstack team on a real app: [khal](https://github.com/pimutils/khal), a calendar app with about
11,000 lines of Python. The task adds a trash, so deleted events can be listed, restored and emptied.
Default team: Sonnet leads, Haiku builds, Sonnet reviews.

## For the user
Send this in a Claude Code session on your own computer, with Sonnet selected:

> Read ~/Projects/tstack/benchmarks/khal-trash/README.md and run the test as the lead.

It uses a fair amount of your Claude allowance. The cloud teams below used about 520,000 tokens each before any fixes.

## For the lead
Do not open `check.py`, and do not show it to a helper. It holds the answers. You only run it, in step 6.

1. Check that you can start helpers (the Agent tool). If you cannot, stop and say so.
2. Run `bash ~/Projects/tstack/benchmarks/khal-trash/setup.sh`. It downloads khal and its packages into
   `~/Projects/tstack-khal-test`. If that folder exists, pass a new folder name.
   It exits with an error if khal's own tests fail. Stop then, except for the root case below.
   (Three fail only when you are root, as in a cloud session. It still prints the project folder and check command. On macOS, `setup.sh` skips three others in
   `tests/cal_display_test.py`, because macOS formats their dates differently, and prints their names.)
3. Work in the `repo` folder it made. Read its `AGENTS.md`, follow its `.workflow/LEAD.md` and build
   `docs/specs/trash.md`. Use one builder task.
4. The user chose these settings for this test. They win over `LEAD.md`:
   - Every builder is Haiku and every reviewer is Sonnet, for critical tasks too. Set `model` on each Agent call.
     Do not use Codex.
   - Start each helper yourself. Do not write the feature code yourself.
   - Skip `route.py`, the verifier and the probe. Do the review, the fixes, your own checks, the logging and the archive.
   - Do not ask questions. Record assumptions. Never merge to `main` or push.
5. Merge the task into its feature branch and finish as `LEAD.md` says.
6. Run the check command that `setup.sh` printed. Do not change the code afterwards.
7. Report in plain words: checks passed, what the review found and what was fixed, minutes and tokens per agent
   (`unavailable` if you cannot see them), and every place where you could not follow `LEAD.md`.

## Earlier results (2026-12-25, cloud)
Four teams ran in a claude.ai cloud session. Two used tstack's normal project files. Two also had an app overview,
pointers to it in `AGENTS.md`, and a `CLAUDE.md` in the critical folder.

| Average of 2 teams | Normal files | Extra files |
|---|---|---|
| Checks passed after the first build | 18 of 18 | 18 of 18 |
| Tokens (lead's plan, builder, reviewer) | 513,000 | 524,000 |
| Working minutes | 7.8 | 7.9 |
| Reviews | 1 pass, 1 fail | 1 pass, 1 fail |

- The extra files made no measurable difference. Two teams per side can show only a large difference.
- One reviewer found that Ctrl-C during a restore leaves the event in both the calendar and the trash. All four
  builds had this bug, and `check.py` does not test it.
- This was not a full tstack run. Helpers there could not start helpers, so the chat session started each builder and
  reviewer for its lead. No lead handled the review findings, merged or logged. This test is meant to cover that.
