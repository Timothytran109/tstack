# Harness and environment changes for the Phase 7 experiment

## 2026-12-10 07:50 UTC: Codex memories off (approved by Tim on the decision card, 07:49 UTC)
File: ~/.codex/config.toml. Backup (before the change, `cp -p`): ~/Projects/phase7-bench/codex-config.backup.toml.
Changed lines (75, 78, 79):

    [features]
    memories = true            ->  memories = false

    [memories]
    generate_memories = true   ->  generate_memories = false
    use_memories = true        ->  use_memories = false

Check without a model session: `codex features list` shows `memories  stable  false`.
Restore after the experiment: `cp -p ~/Projects/phase7-bench/codex-config.backup.toml ~/.codex/config.toml`
(only if config.toml has not changed otherwise since; else set the three values back to `true` by hand).

## 2026-12-10 07:50 UTC: run.py disallows Workflow and advisor
`--disallowedTools "Agent Task WebFetch WebSearch"` -> `"Agent Task WebFetch WebSearch Workflow advisor"`
for A and for the B/C leads (same command builder). Tool names as Claude Code 2.1.341 lists them in the
smoke transcripts' tool list (`Workflow`, `advisor`). Not changed: agent-run.py (reviewers still have
`advisor` available, restricted to Read,Grep,Glob by `--allowedTools` in dontAsk mode), prompts/.

## 2026-12-10 08:00 UTC: deviation, `advisor` stays in the tool list (decided after D1-A-1)
D1-A-1's API tool list still has `{"type": "advisor_20260301", "name": "advisor", "model": "claude-opus-5-5",
"defer_loading": true}`. It is a server-side tool; `--disallowedTools ... advisor` does not remove it.
`Workflow` is removed. No harness change was made. Decision (coordinator, option 1 of the stop report):
accept it, no rerun of A (same tool list in every run). The stop condition changes from "tool list contains
advisor" to: any `advisor` tool call in any transcript (A, lead or reviewer), or any model in modelUsage other
than the configured one for that role. Checked per run. D1-A-1: no advisor call (Bash 24, Read 8), modelUsage
only claude-sonnet-5-5.

## 2026-12-10 19:10 UTC: analyze.py takes A/lead tokens from agent.json modelUsage
Before: results.csv `top_*` token columns were copied from `runs-top.csv`, which `telemetry.py record-run`
fills from agent.json's top-level `usage`. That field can cover only the last segment of a session: D1-B-1
showed 594,126 tokens (output 3,106) against 2,012,792 (output 13,886) for the whole session.
After: `top_tokens`, `top_input_tokens`, `top_cached_input_tokens`, `top_cache_write_tokens`,
`top_output_tokens`, `top_reasoning_tokens` are sums over `modelUsage` models (input, cache read, cache
write, output; thinkingTokens as reasoning). New columns: `top_model_usage` (per-model detail) and
`top_token_source` (`agent.json modelUsage`). runs-top.csv and telemetry.py are unchanged.
Cross-check (per-message sum of the A/lead transcript, deduplicated by message id): D1-A-1 2,828,011,
D1-B-1 2,012,792, D1-C-1 2,053,257: all equal to modelUsage. Only D1-B-1 changed in results.csv.

## 2026-12-10 19:42 UTC: bench folders moved; symlinks at the old paths (Tim's choice on the decision card, 19:41 UTC)
At about 19:37 UTC (outside the harness), ~/Projects/phase7-bench, commit0-marshmallow and commit0-tinydb
(and other folders) moved into "~/Projects/agent tests/". Scoring of S1-A-1 and S2-A-1 failed (venv scripts
have the old path in their first line). Tim chose to keep the new layout and add symlinks:
    ~/Projects/phase7-bench        -> ~/Projects/agent tests/phase7-bench
    ~/Projects/commit0-marshmallow -> ~/Projects/agent tests/commit0-marshmallow
    ~/Projects/commit0-tinydb      -> ~/Projects/agent tests/commit0-tinydb
The failed S1-A-1 scoring had recreated ~/Projects/phase7-bench/scoring/S1-A-1 (partial harbor.log, jobs/).
It was moved, not deleted, to "agent tests/phase7-bench/scoring-stray-S1-A-1/scoring/S1-A-1".
Script changes (copies of the previous versions: scratchpad pre-symlink/, not kept):
- run.py, score.py, scan.py, analyze.py: BENCH is ~/Projects/phase7-bench (the symlink), no longer
  Path(__file__).resolve().parent, so no harness path contains the space.
- run.py: the agent's env gets PWD = the symlink path. copy_logs looks for Claude project folders named
  after both the symlink path and the real path.
- scan.py: paths under "~/Projects/agent tests/" are mapped to "~/Projects/" before the inside-the-run
  check, and the path pattern keeps "agent tests/" as one path. scan() uses runs/<id> under the symlink.
  All scans rerun: S1-A-1 back to 0 hits (it had 6 false hits when scanned through the real path); other runs
  unchanged.
Deviation: the kernel reports the real path as the working directory, so an agent that runs `pwd -P` or a
tool that resolves its cwd sees "agent tests" (with a space). agent-run.py (unchanged) resolves worktrees,
so Codex builders and reviewers in B/C runs from S2-B-1 on run in the real path with the space. Runs that
started before 19:37 UTC had no space in any path.
Checked through the symlink paths: .venv-pro, .venv-fb and venvs/* Pythons start; harbor, fb and commit0 CLIs
start; bin/test-*.sh collect or run on fresh clones of starts/<W>.

## 2026-12-10 20:00 UTC: scan.py reads paths with the space in more forms
After S2-B-1 (the first run with the space in its paths), scan.py also maps "agent%20tests" (URL-encoded,
in Codex output links) to "agent tests", and strips file:line suffixes (":107") and a trailing "…"
(truncated summaries) before the inside-the-run check. All scans rerun; counts for earlier runs unchanged.
S2-B-1 keeps 2 hits: the reviewer's `cd ".../agent tests/phase7-bench/repo-T-1" 2>/dev/null || cd
".../runs/S2-B-1/repo-T-1"` (a wrong first guess at its own worktree, path does not exist, fallback to the
right one), and a session summary truncated at ".../phase7-bench/ru…". Neither is a leak.

## 2026-12-10 20:48 UTC: run.py disallows scheduling tools (coordinator request, 20:47 UTC)
`--disallowedTools "Agent Task WebFetch WebSearch Workflow advisor"` ->
`"Agent Task WebFetch WebSearch Workflow advisor ScheduleWakeup CronCreate CronDelete CronList RemoteTrigger"`
for A and the B/C leads (all five names are in the transcripts' tool list). Reason: the I2-B-1 lead called
`ScheduleWakeup(delaySeconds=1800)` at 20:02:55 while its builder ran in the background. Its work ended at
20:15:19, but the `claude -p` process stayed alive until the wakeup fired at 20:33:00 and exited at 20:33:05:
wall time 1854.6 s, of which about 18 min was idle. The change removes only that idling; no prompt changed.
Applies from I2-A-1 on. Earlier transcripts checked for calls to ScheduleWakeup, Cron* or RemoteTrigger:
D1-A/B/C-1, S1-A/B-1, S2-A/B-1, I2-C-1 none; I2-B-1 one (above). I2-B-1 is reported with both end times;
the analysis uses the last agent action (20:15:19Z) as its adjusted end-to-end time.
Previous run.py: scratchpad copy (not kept).

## 2026-12-10 20:51 UTC: 5-hour pause rule replaced (Tim, via the coordinator, 20:50 UTC)
Old: do not start a run while Claude 5-hour is above 60% used (wait for the reset). Tim: do not wait; start
I2-A-1 now (it was waiting for the 23:20Z reset at 62%). New cap-protection rule: do not start a run if the
5-hour reading is above 80% used (before an A run) or above 70% used (before a B or C run); then wait for the
reset and tell the coordinator. A run that hits a usage limit mid-run is kept, marked invalid (limit hit), and
reported. Weekly and Codex pause rules unchanged. Implemented in my run wrapper (pre-run check only); run.py
unchanged by this rule.

## 2026-12-10 21:02 UTC: weekly pause rule replaced (Tim, via the coordinator, 21:01 UTC)
Tim has spare weekly resets. Dropped: pause above 88% weekly, and pause after +25 weekly points since 71%.
New: if the Claude weekly reading is above 92% used before a run, pause and tell the coordinator (Tim can apply
a reset first). A run that hits a weekly or 5-hour limit mid-run is kept, marked invalid (limit hit), and
reported; it is rerun only if Tim agrees, recorded as a rerun with the reason. Unchanged: Codex rule (pause at
30+ weekly points down from the first reading, 67% left at 20:01Z) and the 5-hour rule (80% A / 70% B, C).
Implemented in my run wrapper (pre-run check only).

## 2026-12-10 23:25 UTC: I1-C-1 interrupted; runs now detached and under caffeinate
I1-C-1 lost about 43 min to idle system sleep (21:08-21:51Z) and was then killed at 22:01:09Z when the host
Claude Code session that started it ended (see runs/I1-C-1/INTERRUPTED.md). It is invalid and will be rerun as
I1-C-2. From I1-A-1 on, each run's wrapper starts in its own session (detached, so it survives the host session)
under `caffeinate -ims` (no idle or system sleep on AC while the run lives). run.py, prompts and rules unchanged.
Launch: scratchpad launch.py runs `caffeinate -ims python3 onerun.py <W> <cfg> <id> <cap>` with
start_new_session=True (equivalent to a nohup detached launch), output to wrapper-<id>.log in this folder.
Coordinator agreed 23:21 UTC. I1-C-1 is also scored for information only (final.diff from its last commit
b043db7), clearly marked not counted.

## 2026-12-10 23:26 UTC: I1-C-2 rerun approved; Codex 5-hour pre-run rule (Tim on the decision card 23:24 UTC; coordinator)
Tim approved rerunning seaborn config C after A and B: I1-C-2 is a rerun of the interrupted I1-C-1 (reason:
host session exit and system sleep). New pre-run rule: Codex 5-hour must have at least 30% left before a B run
and at least 60% left before a C run; otherwise wait for the Codex 5-hour reset and tell the coordinator. The
Codex reading comes from the latest rollout; one whose reset time has passed counts as a fresh window (100%).

## 2026-12-10 23:49 UTC: I1-B-1 stopped at Tim's request; invalid; rerun as I1-B-2
Tim paused the experiment (23:47 UTC) and asked to stop the running run so it can be redone (23:48 UTC).
I1-B-1's lead process group was sent SIGTERM at 23:49:16Z; run.py finished its end steps. See
runs/I1-B-1/STOPPED.md. Queue on resume: I1-B-2 (fresh start state), I1-C-2, I1 scoring (A, B-2, C-2;
C-1 and B-1 info-only), D2 A, C, B, final report.

## 2026-12-11 20:06 UTC: resume (Tim back 20:04 UTC); checks and new baselines
Checks: symlinks phase7-bench, commit0-marshmallow, commit0-tinydb intact; venvs I1, D2, .venv-fb start;
Docker 29.9.3 running, 30 GB free in the VM, 35 GB on the Mac; Codex memories false; prompts/ match SHA256SUMS;
Multiagent-workflow clean at 0af0464; no benchmark process running.
claude-usage output changed (a bar glyph before "N% used" and " · 4m of 5h" after the reset time); the wrapper's
parser now allows both. Readings at 20:04 UTC: Claude 5h 5% (resets 2026-12-12T01:00Z), weekly 1% (new window,
resets 2026-12-18T05:00Z) = new Claude weekly baseline. Codex: 5h unavailable (reset passed, no new rollout yet =
fresh window), weekly 58% left (window not reset; resets 2026-12-15T21:40Z); Codex pause baseline stays 67.
