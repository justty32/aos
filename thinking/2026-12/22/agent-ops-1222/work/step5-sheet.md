Task sheet for step 5 of line agent-ops-1222 (`aos-watch --act`: restart what crashed, a start budget with a latch, probes, one letter to the window): code and test, one sol each.

# Step 5: `aos-watch K POLICY [--state FILE] [--act] [-j]`

Read first: `design.md` §4 whole (verdicts, state, notify; his answer U1: on his trees the window gets **one letter**), `plan.md` step 5, `work/step4-sheet.md` (what report-only already does), and the current `proto9/lib/proc/watch/aos-watch`. Rules: `proto9/spec/impl/` (900 lines / 24 KB a file, 200 chars a line, output English). **Change no line you do not need.** Do not touch `~/aos/run`. You run no tests.

## What it does (both parts follow this exactly)

Without `--act`: as step 4, plus `unresponsive` (below), and it still writes nothing.

State file (default `POLICY.state.json`), JSON `{"format": "watch.state/1", "procs": {"<id>": {...}}}`, per id: `since` (the ls `since` last seen), `fails` (probe failures in a row), `fail_at` (epoch of the last failed probe), `starts` (epochs of watch's own starts, newest last, at most 8 kept), `gave_up` (bool), `incident` (`{"what", "at", "told"}` or absent). Written only with `--act`: take `flock(LOCK_EX|LOCK_NB)` on `STATE.lock` first; if it is held, print nothing and exit 0. Write to a temp file in the same folder, then `os.replace`.

Probes (each pass, `--act` or not, but only recorded with `--act`): for a `running` listed proc, `aos req <K>/kernel/procs/<id> state` with 5 s (through `aos_req.capture`). Failure = non-zero or timeout. `unresponsive`: running for more than `grace_sec` since its `since`, and `fails >= probe_fails` with consecutive failures at least `probe_gap_sec` apart (a failure sooner than `probe_gap_sec` after `fail_at` is not counted). A success sets `fails` to 0. This step only reports `unresponsive` (restart comes in step 6).

Latch: once `gave_up` is set, watch never starts that proc again, so if a later pass finds it `running`, someone started it by hand: clear `gave_up`, `starts` and the incident (send the recovery letter if the incident was told). `since` in the state is just the last `ls` `since` seen (for the record and probes).

Acting (`--act`), per listed id, after the verdict:
- `down` and not `gave_up`: count the `starts` within the last `budget.window_sec` (default 600). If that count is `>= budget.tries` (default 3) → set `gave_up`, incident `gave_up`. Else, wait rule: the n-th start in the window (n = count) needs `now - last start >= budget.wait_sec[min(n, len-1)]` (default `[0, 30, 120]`); if not yet, do nothing this pass. Otherwise `kernel start --if-since <ls since> <id>`; on exit 0 append now to `starts`; on refusal (since differs, someone else acted) do nothing.
- tell-only verdicts `overdue`, `stalled`, `parked`, `unresponsive`, `missing`, and `gave_up`: open an incident `{"what": <verdict>, "at": now, "told": false}` if there is none with the same `what`.
- `ok` / `left` with an open incident: the incident is over; if it was told, send one recovery letter; then remove it.
- Notify every incident with `told` false: policy `notify` is `{"mail": "<agent root>", "from": "<a name>"}` → one letter through `<AOS_HOME>/lib/agent/mail/mail-put <root>` (find it like `aos-boot` finds programs: `aos_path`; or the path under `_L`), stdin the JSON letter `{"id": "watch-<id>-<epoch ms>", "from": <from>, "to": <root>, "title": "aos-watch: <id> <what>", "topic": "watch:<id>", "text": <one paragraph: kernel, id, verdict, detail, what watch did, how to clear a latch: "kernel start <id>" by hand>}`. Exit 0 → `told` true. `{"attention": U, "from": R}` → `aos req U attention ask --from R --kind review --level high --topic watch:<id> <title>` with the same text on stdin if that is how `attention ask` takes it (check `proto9/spec/agent/attention/main.md`); exit 0 or 3 → told. No `notify` in the policy, or delivery failed → print the incident on stdout (`! <id> <what>: not told: <why>`), keep `told` false (retried next pass) and the pass exits 1.
- Recovery letter: same form, title `aos-watch: <id> recovered`.

Exit: 0 when every listed id is `ok` or `left` and nothing failed to deliver; 1 otherwise; 2 bad arguments or policy.

## sol A: code

Keep `proto9/lib/proc/watch/aos-watch` as the entry and put the new parts in `proto9/lib/proc/watch/watchact.py` (state read/write with flock, probe, budget/latch, notify); the entry imports it from its own folder (add the folder to `sys.path` from the entry's real path). Header of both: what they do; update the entry's usage and the "changes nothing" sentence (now: changes nothing without `--act`). Answer: files, sizes, what you could not do.

## sol B: test, appended to `proto9/test/misc/p-watch.sh`

Add cases at the end, before `finish` (reuse the setup there). Use a fresh state file per case under `$W`. Make the mail target a real agent: `kernel exec --name win --cwd $W/work $H/src/fsm-text` (wait for `agent status`); policy `notify: {"mail": "$R/kernel/procs/win", "from": "aos-watch"}`, `budget: {"tries": 3, "window_sec": 600, "wait_sec": [0, 0, 0]}`. Read the window's mailbox with `aos req $R/kernel/procs/win agent mail ls` (check the spec for `-j`).
1. crash loop: a target that exits 3 after 1.5 s, listed `restart: on-failure`. Run `aos-watch --act` until it has started it 3 times (between passes wait until `ls -j` shows it stopped again); the next pass → verdict `gave_up`, exactly one letter with `topic` `watch:<id>` in `win`'s mailbox, exit 1; one more pass → still one letter.
2. manual start clears the latch: `kernel start <id>` by hand, then a pass → no `gave_up` for it (it is running or down again, not latched).
3. a proc put to sleep (`kernel sleep`) is `left`, never started by `--act`.
4. lock held: hold `STATE.lock` with `flock` in the background (`flock -n STATE.lock sleep 5 &`), run a pass → exit 0, no output, state file unchanged.
5. failed delivery is retried: notify to a root that does not exist → `! … not told` and exit 1; state keeps `told` false; then point the policy at `win` → next pass delivers (one letter).
Answer: file, size, what you could not make work from the sheet.
