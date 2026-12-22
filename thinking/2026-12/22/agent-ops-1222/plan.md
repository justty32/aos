Implementation plan for design.md (line agent-ops-1222): eight steps, each useful alone, read-only first; answered 12-22 (U1 mail the window first, U2 shared services, U3 names as written); building from step 1.

# Plan: agent top, watchdog, fork

← [README](README.md)｜design [design.md](design.md), [design-fork.md](design-fork.md)｜review [adoption.md](adoption.md)

Paths are under `proto9/`. Command names are written `aos-top`, `aos-watch`, `aos-fork` (U3 answered: kept). Version 2, after Argon's review (8 points and 4 proposals, all taken; [adoption.md](adoption.md)).

## Ground rules

- Formal flow (aos-teams/08): opus leads each step, sols write spec and code from a task sheet naming files and sections, opus reviews the diff, a sonnet runs tests and `wf/tools/scratch` when a shell is needed. One step, one commit through `wf/tools/commit-request`.
- Spec first, English only, then code, then tests. Code limits: 900 lines, 24 KB a file, 200 chars a line (`spec/impl/`). New file: first line one sentence.
- Commands live beside `aos-boot` (`lib/proc/kernel/aos-boot`): `lib/proc/top/aos-top`, `lib/proc/watch/aos-watch`, `lib/agent/fork/aos-fork`; each is added to the list in `install/install-bin` (and `install/install-copy` if the folder is new to it) so `$AOS_HOME/bin/` has it and `install` does not stop on an unsorted file. Each step also updates `lib/README.md` or the spec `readme.md`/`index.md` it touches, so `end-check` and the spec checker pass in the same commit.
- Tests: kernel ones in `spec/proc/kernel/test/` (`<name>.sh` + `.json`); tool ones as `test/misc/p-<area>.sh` (picked up by `misc.sh`); only the needed cases; run `proto9/test/run <home>` once at the end of the step, and `wf/tools/end-check`. Watch tests use short `timing` values in their policy, so no case waits more than a few seconds.
- Never touch the live tree. Everything runs on a scratch tree (`wf/tools/scratch up --line agent-ops-1222`). The window installs; the policy file and host scheduler entry for the company tree are set by the window with his answers: notify `{"mail": <window>}`, the six shared services (U1, U2).
- Additive only: every new `ls -j` key and status line is ignored by old readers.

## Step 1. `aos-top` over today's facts (read-only)

Useful alone: one screen of every proc and agent, instead of the window running `kernel ls`, reading statuses and tokens by hand.

- `lib/proc/procview.py` (new): walk a kernel with `ls -j` (5 s each; nested running kernels; a silent one marked `unanswered`), read per proc `state`, `meta.json`, `agent/status` (all lines), `agent/save.json` once (goal, flat `usage`, full `inbox` and `groups` entries), `eca/{session.json,busy,a2a/waiting}`, the last line of `eca/usage.jsonl`. Rows as dicts; missing = absent key, never 0.
- `lib/proc/top/aos-top` (new): `aos-top K [-j] [-q] [--attention U]`, the row of design §3 minus what steps 2–3 add; `held` from inbox entries (without `at` until step 3); `spent.src = "agent"`; `cli_turn_usd` apart.
- Tests `test/misc/p-top.sh`: a scratch tree with one fsm agent, one stopped proc, one nested kernel; rows and `-j` keys; a silent kernel does not hang the run.

## Step 2. End facts in `ls -j` and conditional start/kill

Useful alone: `ls -j` says why and when a proc stopped (crash vs asked); scripts can start or kill "only that run".

- Spec `spec/proc/kernel/ls.md`, `main-restart.md` ("Registry list and state", "Starting again"), `main.md` (kill): `since`, `pid`, `exit`, `by`, `ran`; `start --if-since`, `kill --if-since` (exit 1, nothing changed, when `since` differs).
- Code `lib/proc/kernel/kerncalls.py` (`c_start`, `c_sleep`, `c_kill`, `ls_json`), `kernlib.py` (`launch`, `watch`, `shutdown`), `kernreg.py` (`KEPT`, `entry_why`, `save`, `load`: an old registry without the keys loads).
- Tests in `spec/proc/kernel/test/`: crash → `by: self`, exit code; `kill`, `sleep`, `shutdown`; `since` changes on each start, `ran` equals the ended run's; `--if-since` with a stale value changes nothing. `aos-top` shows the new columns.

## Step 3. `round:` line and `held` times

Useful alone: top shows what each busy agent is doing now and since when, and since when it holds each message.

- Spec `spec/agent/impl.md` ("agent status"): `round: <ids> <phase> since <UTC> step <n> [deadline <UTC>]`, phase `llm`, `tool <name>`, `hook <name>`; compaction keeps its `compacting:` line. Inbox section: accepted messages carry `at`.
- Code `lib/agent/agent_state.py` (`update_state`), `agentround.py` (`run_round` step boundaries; `take` keeps `at`), `agenthook.py` (`call_hook`), `agenttools.py` (`run_tool`), `agenttalk.py` (`say1` stamps `at`), `agentsave.py` (keeps `at`).
- Tests `test/misc/p-round.sh`: a scripted llm that sleeps; status shows `llm`, then `tool <name>`; step count grows; deadline equals the step's own limit; `held` has `at`.

## Step 4. `aos-watch` report only

Useful alone: one command tells which listed procs are down or left, and which running ones are overdue, stalled or parked, without changing anything.

- `lib/proc/watch/aos-watch`: `aos-watch K POLICY [--state FILE] [-j]`; reads `watch.policy/1` (with `timing`), one pass through `procview`, prints `left`, `down`, `overdue` (round deadline or `compacting:` give-up time + `overdue_grace_sec`), `stalled`, `parked`, `ok`. Reads the state file if it exists (never writes in this step); `unresponsive` needs probe history, so it first appears with step 5.
- Tests `test/misc/p-watch.sh`: one crashed and one killed proc → `down` vs `left`; a running proc never `left`; unlisted ignored; an overdue round and an overdue compaction → `overdue`.

## Step 5. `aos-watch --act`: restart `down`, budget, notify, probes

Useful alone: crashed listed procs come back by themselves; he or the window is told once when they keep crashing; unanswered probes are counted.

- `--state FILE` (`watch.state/1`, atomic replace under `flock`, a held lock exits 0) and `--act`: `start --if-since` for `down` under `on-failure`/`always`, `wait_sec`, `gave_up` after `tries` in `window_sec`, latched until anyone starts the proc. Probes `state` each pass and records failures; `unresponsive` is reported (tell only until step 6).
- Notify (U1 answered: on his trees, one letter to the window, which tries and asks him only if it cannot fix it; the attention form stays for other trees): `U attention ask --from R --kind review --level high --topic watch:<id>`, `item` kept, `attention rm` on recovery, `get -j` answered or dropped → `acknowledged`; or one letter plus one on recovery; `told` after delivery; no destination → print, exit 1. `aos-top --watch FILE` shows the entry.
- Tests (same file): crash loop reaches `gave_up` after 3 starts and asks once; a manual start clears it; a proc put to sleep between pass and start is not started; two passes at once → second exits 0; a failed delivery is retried next pass.
- Then the window, with his answers, writes the company policy file and the host scheduler entry (`aos-boot` at logon, `aos-watch … --act` every minute); not in this commit.

## Step 6. Unresponsive restart

Useful alone: a hung listed proc is replaced without killing a fresh one or cutting a paid round.

- `aos-watch`: `unresponsive` per design §4 (`grace_sec`, `probe_fails`, `probe_gap_sec`), acting only when `agent/status`, re-read right before the kill, shows no `round:` step or `compacting:` inside its deadline; `pending` saved; `kill --if-since` (30 s); `start --if-since`; a later pass finishes a pending restart whose kill outlasted the request (`ran` = `pending.since`). Row `"unresponsive":"notify"` tells only.
- Tests: a proc that stops answering is restarted once; one restarted by someone else between probe and kill is not killed; a busy agent inside its deadline and one compacting are not touched; a slow kill is finished by the next pass.

## Steps 7a, 7b. `aos-fork` (fsm, then eca)

In [plan-fork.md](plan-fork.md) (split for size).

## Later (not in this plan)

`agent progress` ext (design §2.4); money in top through the cost-type convert once `cost-step*` lands (`--prices`); `--interval`; forking a busy parent; `--to-source`.
