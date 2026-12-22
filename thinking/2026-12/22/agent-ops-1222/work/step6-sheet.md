Task sheet for step 6 of line agent-ops-1222 (`aos-watch --act` restarts a listed proc that stopped answering, safely): code and test, one sol each.

# Step 6: restart `unresponsive`

Read first: `design.md` §4 the `unresponsive` bullet, `plan.md` step 6, and the current `proto9/lib/proc/watch/aos-watch` and `watchact.py` (steps 4–5, committed). Rules: `proto9/spec/impl/`. **Change no line you do not need.** Do not touch `~/aos/run`. You run no tests.

## What it does (both parts follow this exactly)

Only with `--act`, only for a listed id whose verdict is `unresponsive`, and only if its policy row does not say `"unresponsive": "notify"` (that value, and the default before this step, tell only; **the default is now `"restart"`**).

1. Paid-round guard: re-read `<P>/agent/status` right before acting (not the copy from the start of the pass). If it has a `round:` line, or a `compacting:` line, whose deadline (`deadline <t>` / `gives up at <t>`) + `overdue_grace_sec` is still in the future → do nothing this pass (tell only: open the `unresponsive` incident as now). A proc with no `agent/status` has no rounds: go on.
2. Save `pending: {"do": "restart", "since": <ls since>, "at": now}` in the state entry and **write the state file before the kill**.
3. `kernel kill --if-since <since> <id>`, with a 30 s request timeout (the kernel waits up to 5 s, 20 s for a nested kernel, plus cleanup). Refused (since differs: someone else acted) → clear `pending`, do nothing more.
4. Then `kernel start --if-since <the since the kill left, read from ls -j>` <id>; exit 0 → append to `starts` (the same budget as `down`: if the budget is used up, set `gave_up` instead of starting, as for `down`), clear `pending`, reset `fails`.
5. A later pass that finds `pending` (the kill outlasted the request, or the pass died): if the entry is `stopped` with `by: kill` and `ran` == `pending.since` → it is ours: start it as in 4 (not `left`), then clear `pending`. If the entry is running with a `since` other than `pending.since` → someone else started it: clear `pending`. Anything else: clear `pending` and judge normally.
6. The restarted agent comes back idle with its round stopped; watch never retries rounds.

The detail/letter text says what was done (`restarted after N failed probes`, or `not restarted: a round is running until <t>`).

## sol A: code — `proto9/lib/proc/watch/watchact.py` (and `aos-watch` only where needed)

Add the above as a small method of `WatchPass` called from `act` for `unresponsive`, plus the `pending` handling at the start of a proc's turn. Keep both files under the limits; update the headers' one-line descriptions. Answer: files, sizes, anything you could not do.

## sol B: test — append to `proto9/test/misc/p-watch.sh` before `finish`

A target that stops answering: a small Python script that serves `.sock` like the kernel test's `child` (see `proto9/spec/proc/kernel/test/kernel-lib.sh`: it runs `fakeep.py`) — simpler: a script that never opens `.sock` at all (`exec sleep 300`) is unresponsive from the start; use that. Policy timing `{"grace_sec": 0, "probe_gap_sec": 0, "probe_fails": 2, "overdue_grace_sec": 0}`, budget `wait_sec [0,0,0]`, notify to `win` as before, fresh state file per case.
1. hung proc `h1` (`exec sleep 300`): pass 1 → `unresponsive`? (fails 1 < 2: verdict `ok` or whatever it prints, no restart); pass 2 → restarted: its `ls -j` `since` changed, `by` of the old run was `kill`, state `starts` has 1 entry, no `pending` left.
2. `"unresponsive": "notify"` row `h2`: two passes → verdict `unresponsive`, `since` unchanged, one letter with topic `watch:h2`.
3. paid round: `h3` hung, and write `<P>/agent/status` yourself with `busy` + a `round: m1 llm since <now-10s> step 1 deadline <now+600s>` line (real current UTC times): two passes → not restarted (`since` unchanged).
4. someone else restarts between passes: `h4` hung; pass 1; then `kernel kill h4` + `kernel start h4` by hand; pass 2 → it must not be killed by watch on stale facts (its `since` after pass 2 equals the one after your manual start, or it was judged afresh with fails reset).
5. pending finished by a later pass: `h5` hung; write a state entry by hand with `pending: {"do":"restart","since":<h5 since>,"at":<now>}`, then `kernel kill h5` by hand (so it is stopped, `by: kill`, `ran` == that since); one pass → `h5` running again and no `pending`.
Answer: file, size, what you could not make work from the sheet.
