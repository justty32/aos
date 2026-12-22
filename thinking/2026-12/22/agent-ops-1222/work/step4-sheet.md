Task sheet for step 4 of line agent-ops-1222 (`aos-watch` report only): the command and its test, one sol each.

# Step 4: `aos-watch K POLICY [--state FILE] [-j]`, report only

Read first: `thinking/2026-12/22/agent-ops-1222/design.md` §4 (verdicts, policy), `plan.md` step 4; the read side `proto9/lib/proc/procview.py` and how `proto9/lib/proc/top/aos-top` uses it (copy its header, lib-finding and argument style). Rules: `proto9/spec/impl/` (code 900 lines / 24 KB, 200 chars a line; output English). **Write only your own file.** Do not touch `~/aos/run`. You run no tests.

This step **changes nothing**: no start, no kill, no notify, never writes the state file (reads it if it exists). Only `kernel ls -j` (through `procview.walk(K, depth=0)`, K's own procs only) and file reads.

## What it decides (both parts follow this exactly)

Policy file, JSON: `{"format": "watch.policy/1", "notify": {...}, "budget": {...}, "timing": {"grace_sec": 60, "probe_gap_sec": 30, "probe_fails": 3, "overdue_grace_sec": 60}, "procs": {"<id>": {"restart": "on-failure"|"always", ...}}}`. Wrong `format` or unreadable → `error:` line, exit 2. Missing `timing` keys take those defaults; missing `restart` is `on-failure`. Ids in `procs` only; procs not listed are ignored (not printed).

For each listed id, one verdict, first match wins:
1. no row for it in `ls -j` → `missing`.
2. status not `running`: `down` if `by` is `self` **and** (`restart` is `always`, or `exit` is not 0 — a signal name counts as non-zero); else `left` (by `kill`, `sleep`, `shutdown`, absent; or `self` with exit 0 under `on-failure`).
3. running: from its `agent/status` (procview `agent` + `notes`):
   - `overdue`: a `round: … deadline <UTC>` line whose deadline + `overdue_grace_sec` is past now; or a `compacting: … gives up at <UTC>` line whose time + `overdue_grace_sec` is past now (parse the first `gives up at <stamp>`).
   - `stalled`: a `waiting:` line. `parked`: a `parked:` line.
   - else `ok`.
   (`unresponsive` and `gave_up` come in step 5: if the state file exists and the id's entry has `"gave_up": true`, print `gave_up` instead, before everything else.)

Output: default one line per listed id, sorted by id: `<id>\t<verdict>\t<detail>` (detail: for down/left `by <by> exit <exit> ran <ran>`, for overdue the line it came from, for stalled/parked the note, else `-`). `-j`: one JSON object per id `{"id","verdict","detail","since","status"}` (keys present only when known). Exit 0 when every listed id is `ok` or `left`, 1 when any other verdict, 2 on bad arguments or policy. Times: parse `YYYY-MM-DDTHH:MM:SSZ` and `YYYY-MM-DDTHH:MM:SS.mmmZ` as UTC; a test may set `AOS_WATCH_NOW` (epoch seconds) to stand in for now — document it in the header.

## sol A: `proto9/lib/proc/watch/aos-watch`

The command above, one file, under 400 lines. Header comment: usage, what it decides, that it changes nothing in this version, `AOS_WATCH_NOW`, "Not in any spec: a tool of this install, like install".

## sol B: `proto9/test/misc/p-watch.sh`

Frame of `proto9/test/misc/p-top.sh`. Uses `$H/bin/aos-watch` (the test is run on an install where install-bin links it; opus adds that line). Setup on a booted scratch root `R`: write tiny target scripts into `$W` (no agents needed except for the status cases): `crash` (sleeps 0.5 s then `exit 3`), `clean` (sleeps 0.5 s then `exit 0`), `long` (`exec sleep 300`). `kernel exec --name c1 $W/crash`… — see `proto9/spec/proc/kernel/test/kernel-lib.sh` `child` for how a bare script can be a target (it need not serve requests). Policy in `$W/p.json` listing `c1` (crash), `c2` (clean, on-failure), `c3` (clean, `"restart":"always"`), `k1` (long, then `kernel kill k1`), `r1` (long, running), `nope` (never started); and one unlisted `u1` (crash). Wait until c1–c3 have ended (poll `ls -j` up to 5 s).

Checks: `c1 down`, `c2 left`, `c3 down`, `k1 left`, `r1 ok`, `nope missing`, no `u1` line; exit 1; `-j` lines parse. Status cases without an agent: a status file is read from `<R>/kernel/procs/r1/agent/status` — write it yourself (the kernel does not own `agent/`; `r1` is `long`, so nothing else writes there): `busy` + `round: m1 llm since 2026-01-01T00:00:00Z step 1 deadline 2026-01-01T00:10:00Z` with `AOS_WATCH_NOW` = that deadline + 30 → `ok`; + 90 → `overdue`; then `busy` + `compacting: before_llm hooks since 2026-01-01T00:00:00Z, asked 2026-01-01T00:00:00Z, gives up at 2026-01-01T00:05:00Z` with now = 00:07:00 → `overdue`; `idle` + `waiting: m2 (…)` → `stalled`; `idle` + `parked: m3 (…)` → `parked`. Bad policy format → exit 2 with `error:`.

Answer with one line: file written, size, anything you could not follow.
