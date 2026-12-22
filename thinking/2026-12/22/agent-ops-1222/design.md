Merged design for line agent-ops-1222: three optional one-shot tools (`aos-top`, `aos-watch`, `aos-fork`) over one small set of proc facts.

# Agent ops: top, watchdog, fork

Decisions D1–D13 with reasons: `work/round3-brief.md`. K is a kernel; P is `K/kernel/procs/<id>`.

## 1. Summary

`aos-top` reads proc facts (`ps` over `/proc`). `aos-watch` compares them with a policy file and calls the kernel's own `start` and `kill` (systemd `Restart=`). `aos-fork` copies what an agent learned into a new stopped proc (`fork(2)`). None needs another. The kernel gains facts and flags, never policy.

## 2. Shared facts

Read today, files first so a wedged proc still shows: `K kernel ls -j`; `P/agent/status`, `P/agent/save.json` (goal, usage, groups, inbox), `P/eca/{session.json,busy,a2a/waiting}`. A missing fact is unknown, never zero. top and watch read through one lib, `procview`.

Added:

1. `ls -j`, exec procs (D13): `since` (UTC with ms, when this status began; no two launches of an id share one), `pid` while running, and after an end `exit` (code or signal name), `ran` (that run's `since`) and `by`: `kill`, `sleep` or `shutdown` if the kernel was asked, else `self`. Tools never read `registry.json`.
2. `agent/status`, one line while a round runs, rewritten at each step (D1): `round: <ids> <phase> since <UTC> step <n> [deadline <UTC>]`. Ids comma-joined; phase `llm`, `tool <name>` or `hook <name>`; `deadline` is the step's own time limit. Compaction keeps its line, `compacting: … gives up at <t>`.
3. `kernel kill --if-since <since> <id>`, `kernel start --if-since <since> <id>`: kill acts on a running entry, start on a stopped one, only if it still has that `since`; else nothing changes, exit non-zero. A proc someone restarted or put to sleep meanwhile is left alone. Not `--if-pid`: the OS reuses pids.
4. Later, an optional ext (`sd_notify STATUS=`): `agent progress set` writes `agent/progress.json`, `{"step","done","total","waiting":[{"on","for"}],"at"}`: a report, not a measurement.

## 3. `aos-top K [-j] [-q] [--attention U] [--watch FILE] [--prices FILE]`

One row per proc, nested kernels indented; `-j` gives one JSON line per row. By default it asks only `ls -j`, 5 s each; a silent kernel is shown as such, its procs from files.

Row: `id`, `kind`, `status`, `since`, `pid`, `exit`, `ran`, `by`; for agents also:

- `agent` (first status line), `round` (the parsed line), `goal` (`status`, `total`, `max`, first text line), `progress` (with `at`).
- `waits: [{on, src}]`; `src`: `status` (stalled, parked, compacting), `screen` (`eca/a2a/waiting`), `queue` (`-q` asks eca-kernel `queue`), `attention` (`--attention U`), `reported` (progress).
- `held: [{id, from, at}]`: accepted messages not yet answered (`at` is new, saved on accept). Not the sender's wait: `from` is optional and unverified (D2).
- `spent: {src:"agent", calls, in, out, …}` from save `usage`, raw units. Claude `total_cost_usd` is turn-scoped: shown apart as `cli_turn_usd`, never summed. Money only by the cost-type convert with `--prices`, else `missing` (D12).
- `watch`: this id's entry in the state file.

## 4. `aos-watch K POLICY [--state FILE] [--act] [-j]`

One pass (5 s a request, 60 s in all), then exit. The host scheduler runs `aos-boot`, then this every minute. Without `--act` it prints verdicts, writes nothing and tells nobody.

Policy covers K's own procs; unlisted is never touched (systemd enables per unit):

```
{"format":"watch.policy/1", "notify":{"attention":U,"from":R} | {"mail":A,"from":R},
 "budget":{"tries":3,"window_sec":600,"wait_sec":[0,30,120]},
 "timing":{"grace_sec":60,"probe_gap_sec":30,"probe_fails":3,"overdue_grace_sec":60},
 "procs":{"<id>":{"restart":"on-failure"|"always","unresponsive":"restart"|"notify","notify":…}}}
```

Verdicts:

- `left`: not running, and `by` is `kill`, `sleep`, `shutdown` or absent. Never started. A running entry gets a health verdict only: `unresponsive`, `overdue`, `stalled`, `parked` or `ok`.
- `down`: `stopped`, `by: self`. `on-failure` (default) acts on a non-zero or signal `exit`; `always` also on exit 0 (inittab `respawn`). Act: `start --if-since` (watch's only start), try n no sooner than `wait_sec[n]` after the last.
- `unresponsive`: `running`, `grace_sec` past `since`, `state` (5 s) failed on `probe_fails` passes at least `probe_gap_sec` apart (needs the state file). Act only when `agent/status`, re-read right before the kill, shows no `round:` step or `compacting:` inside its deadline (no paid round is cut): save `pending: {"do":"restart","since":<since>,"at"}`; `kill --if-since`, 30 s (the kernel waits 5 s, 20 s for a nested kernel, plus cleanup); `start --if-since`; clear `pending`. If the kill outlasts the request, a later pass finds the entry stopped, `by: kill`, `ran` equal to `pending.since`: not `left`; it starts it or counts toward `gave_up`, then clears `pending`. With `"unresponsive":"notify"`, or until the `round:` line exists: tell only. The restarted agent is idle, its round stopped; watch never retries it.
- `overdue` (`overdue_grace_sec` past the `round:` deadline or the `compacting:` give-up time), `stalled` (`waiting:`), `parked`: tell only (D4).
- `gave_up`: `tries` starts within `window_sec`. A latch (systemd `StartLimitBurst`, supervisord `FATAL`): held until anyone starts the proc (its `since` changes) or the state entry is removed, not until the window rolls.

State (D5), default `<POLICY>.state.json`: `{"format":"watch.state/1","procs":{"<id>":{"since","fails","fail_at","starts":[≤8],"pending","gave_up","incident":{"what","at","told","item","acknowledged"}}}}`, replaced atomically under `flock`; a pass that finds the lock held exits 0.

Notify (D6), once per incident, on `gave_up` and tell-only verdicts. **His answer (U1, 12-22): mail the window first**; the window tries to fix it and asks him only if that fails. So his trees use `{"mail":<window>}`; the attention form below stays for anyone who wants it. A `notify` ends when shown, so watch sends an `ask`, which stays open: `U attention ask --from R --kind review --level high --topic watch:<id>` (exit 3: taken). `item` keeps its id; the same title and text get that id back. Recovery: `U attention rm <item>`. Once he answers or drops it (`get -j <item>`) the incident is `acknowledged`: nothing more is sent. By mail: one letter, one more on recovery. `told` is set after delivery, so a failed send is retried. No destination or not delivered: print the incident, exit 1.

## 5. `aos-fork`

In [design-fork.md](design-fork.md) (split for size).

## 6. How they relate

top reads watch's state only by `--watch`. A fork child is in no policy, so watch ignores it until listed. Build order: `ls -j` facts, `--if-since` and top; watch for `down`; the `round:` line, then `unresponsive`; fork any time.

## 7. Left out, and why

By the 12-20 lesson (small optional parts, no central daemon, no hidden magic):

- No supervisor daemon, kernel restart policy, `--interval` loop or desired-state tree.
- No wait graph from `from` or mail: guesses drawn as facts.
- No retry or kill of a round for age: money spent on a guess.
- No second ledger; no forced signals (he ranked them low).
- No fork of a busy parent, `--to-source` or CLI transcript copy.

## 8. His answers (12-22)

- U1: the window first, by mail («先寄給窗口»); it tries, then asks him.
- U2: the list starts with shared services only: llm-proxy, llm-local, eca-kernel, peer, chores, user.
- U3: `aos-top`, `aos-watch`, `aos-fork`.
