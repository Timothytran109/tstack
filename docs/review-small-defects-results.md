# Results: review of lead code, small changes, defect counts

Spec: [docs/specs/review-small-defects.md](specs/review-small-defects.md). Built 2026-12-22 (Pacific) in a
claude.ai cloud session on Linux. Every helper was Claude Sonnet, because Codex was out of allowance.

## Status
- Done: the checks in `plan.py` (T-62), a probe of them (T-64), the rule text (T-63) and all four real-result
  checks.
- Done: T-65, a gap that the second review found in the T-62 checks.

## Tests
The full test command passed on the integrated branch, again after T-65: 221 Python tests (1 skipped), 0 failures in
both shell suites.
Each new refusal has a test that failed before the change.

## Review and probe
- Review (fresh Sonnet session): PASS-WITH-NOTES. A task whose builder failed and that the lead finished with
  `override:` could be archived with verdict `none`. The spec's interface section was wrong. Fixed.
- Probe: no defects. It noted that an empty claim counted as documentation and that `probe` in lower case
  skipped the defect count. Both fixed.
- The lead checked the fixes and reran the failing case.
- Second review (2026-12-23, fresh Sonnet session, same provider) of the fix commit `a7f22d6` and the rule text:
  PASS-WITH-NOTES for both. The lead reproduced each finding before acting on it.
  - `a7f22d6`: `plan.py --archive` accepted a `small:` mark when the claim was empty or named a folder
    without its final `/`, against criterion 7. Fixed in T-65 with the user's approval. It counts as one
    later defect of T-62.
  - Rule text: six findings. Small changes still met other review triggers in `LEAD.md`; a wrong statement about
    `.md` patterns; an overstated `small:` check; a defect that could be counted twice; no warning against
    starting other tasks with `Probe`. These five are fixed.
  - Partly open: the `probe` skill still says that only the other provider may run it. `skills/` is outside the
    T-63 claim, so the feature playbook tells the lead to say so in the prompt.
- Third review (fresh Sonnet session, same provider) of T-65: PASS-WITH-NOTES, no wrong refusal or regression.
  Left as is: the folder check sees only folders that exist, so a claim on a missing path still passes.

## Smoke project
`plan.py` from this branch after the fixes, in a disposable project. T-1 is lead code, T-2 lead documentation,
T-3 a small change, T-4 a wrong `small:` mark, T-5 a probe that covers T-1.

```text
$ plan.py 
T-1: Direct. not critical, tier 1, 1 named file(s): the lead does it in its own session
  verify: tests: lead runs the full test command; review: required (the lead's own code)
T-2: Direct. not critical, tier 1, 2 named file(s): the lead does it in its own session
  verify: tests: lead runs the full test command; review: not required (documentation only)
T-3: Direct. not critical, tier 0, 1 named file(s): the lead does it in its own session
  verify: tests: lead runs the full test command; review: required (the lead's own code), unless logged as small: <reason>
T-4: Direct. not critical, tier 1, 1 named file(s): the lead does it in its own session
  verify: tests: lead runs the full test command; review: required (the lead's own code)
T-5: Direct. not critical, tier 1, 1 named file(s): the lead does it in its own session
  verify: tests: lead runs the full test command; review: required (the lead's own code)
Waves:
  1: T-1, T-2, T-3, T-4, T-5
[exit 0]
--- (a)
$ plan.py --archive T-1 --no-branch
plan.py: T-1: the lead's own code needs an independent review; get one (procedures/review.md) and put its PASS or FAIL in the verdict column of .workflow/log.csv; nothing changed
[exit 2]
--- (d) before
$ plan.py --archive T-5 --no-branch
plan.py: T-5: set defects_later in .workflow/log.csv to a whole number for T-1 (0 if the probe found no defect) before archiving the probe; nothing changed
[exit 2]
# log.csv T-1: verdict=PASS
$ plan.py --archive T-1 --no-branch
T-1: row added to project-log/tasks.md
T-1: row removed from TASKS.md
T-1: claim released in claims.md
[exit 0]
--- (b)
$ plan.py --archive T-2 --no-branch
T-2: row added to project-log/tasks.md
T-2: row removed from TASKS.md
T-2: claim released in claims.md
[exit 0]
--- (c)
$ plan.py --archive T-3 --no-branch
T-3: row added to project-log/tasks.md
T-3: row removed from TASKS.md
T-3: claim released in claims.md
[exit 0]
$ plan.py --archive T-4 --no-branch
plan.py: T-4: 'small: <reason>' is only for a non-critical tier 0 task with one or two named files, not: tier 1; remove the mark from path_reason in .workflow/log.csv and use the normal path; nothing changed
[exit 2]
--- (d)
$ plan.py --archive T-5 --no-branch
plan.py: T-5: set defects_later in .workflow/log.csv to a whole number for T-1 (0 if the probe found no defect) before archiving the probe; nothing changed
[exit 2]
# log.csv T-1: defects_later=0
$ plan.py --archive T-5 --no-branch
T-5: row added to project-log/tasks.md
T-5: row removed from TASKS.md
T-5: claim released in claims.md
[exit 0]
```

## Small change from start to finish (check 3)

2026-12-23, new disposable project installed with `install.sh project`: a version change from 1.0.0 to 1.0.1,
following `procedures/playbooks/small-change.md`. The Playwright version update before these rules is the comparison.

| | This small change | Playwright update (PR #49) |
|---|---|---|
| Tasks | 1 | 3 |
| Spec, probe | none | 1 spec, 1 probe |
| Changed lines | 4 (2 added, 2 removed) in 2 files | 147 |
| With log rows and the finished-task row | 7 (5 added, 2 removed) in 5 files | included above |

The sample project is much smaller than this repository, so compare the steps, not the exact line counts.
The lead followed the steps itself. No separate agent has tried them from the text alone.

```text
$ plan.py
T-1: Direct. not critical, tier 0, 2 named file(s): the lead does it in its own session
  verify: tests: lead runs the full test command; review: required (the lead's own code), unless logged as small: <reason>
Waves:
  1: T-1
[exit 0]
# claim: T-1 | src/version.py, README.md
$ sed -i 's/1\.0\.0/1.0.1/' src/version.py README.md
$ python3 tests/test_greet.py
Ran 1 test in 0.013s
OK
$ python3 src/greet.py --version
greet 1.0.1
$ git diff --numstat
1	1	README.md
1	1	src/version.py
$ telemetry.py record-run --role lead ... --task T-1
[exit 0]
# log.csv T-1: verdict=none, defects_later blank, path=direct, path_reason=small: version number only, tests=pass 1
$ plan.py --archive T-1 --no-branch
T-1: row added to project-log/tasks.md
T-1: row removed from TASKS.md
T-1: claim released in claims.md
[exit 0]
```
