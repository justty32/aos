Task sheet for step 1 of line agent-ops-1222 (read-only `aos-top`): three sols, one file each, sharing the `procview` interface defined here.

# Step 1: `aos-top` over today's facts

Read first: `thinking/2026-12/22/agent-ops-1222/design.md` §2–§3 and `plan.md` step 1; facts in `work/facts-kernel.md`, `work/facts-agent.md`; real output in `work/live-snapshot.md`. Code rules: `proto9/spec/impl/` (900 lines, 24 KB a file, 200 chars a line; first line after the shebang one sentence; English comments; program output English). **Write only your own file.** Do not touch `~/aos/run` (the live tree). No tests are run by you; opus reviews, a sonnet runs them.

Everything here is **read-only**: no request other than `kernel ls -j` (and `eca-kernel queue` with `-q`), no file written outside the test's own work folder.

## The interface (all three files follow it exactly)

`proto9/lib/proc/procview.py` (module; `proc` is already on `aos_path.DIRS`):

- `ls(kernel, timeout=5.0)` → `(rows, err)`: runs `kernel ls -j` on the kernel endpoint `kernel` (a folder path) through `aos_req.capture(kernel, ['kernel', 'ls', '-j'], timeout=timeout)` (see `proto9/lib/base/req/aos_req.py` `capture` for its return and errors); `rows` = list of dicts (one per JSON line), `err` = None or a short English string (`"no answer in 5 s"`, the error line). Never raises for a silent or missing kernel.
- `proc_facts(path)` → dict of what files say about one proc folder `path` (= `<kernel>/kernel/procs/<id>`), keys present only when known:
  - `state`: first line of `path/state`.
  - `ext`: list from `path/meta.json` `ext`.
  - `agent`: first line of `path/agent/status`; `notes`: its other lines (list of str).
  - from `path/agent/save.json`, read once with `json.load` (skip with `save_error` if unreadable): `goal` = `{status, total, max, text}` (text: first line, cut to 120 chars) when the save has a goal with text; `usage` = the save's `usage` dict as is (flat totals); `inbox` = list of `{id, from}` per entry (`from` only if present); `groups` = number of entries in `groups`.
  - eca: `eca_cli` and `eca_session` from `path/eca/session.json` (`cli`, `session`); `eca_busy` true if `path/eca/busy` exists; `eca_screen_wait` true if `path/eca/a2a/waiting` exists; `cli_turn` = the `cli` object of the last line of `path/eca/usage.jsonl` (read only the tail, at most 64 KB) and `cli_turn_at` = its `at`.
  - `is_kernel` true if `path/kernel/procs` is a folder.
- `walk(kernel, depth=None, timeout=5.0)` → list of row dicts, parent first, depth-first in `ls` order. Each row = the `ls -j` dict (`id`, `kind`, `status`, `target`, …) merged with `proc_facts(<kernel>/kernel/procs/<id>)` plus `kernel` (the endpoint path), `path`, `depth` (0 for the top kernel's procs). A proc with `is_kernel` and `status == "running"` is walked into (until `depth`); its `ls` error goes in that row as `ls_error` and its child folders found on disk under `kernel/procs/` are listed as rows with only `id`, `path`, `depth`, `kernel`, `from_files: true` and their `proc_facts`. Missing facts are absent keys, never 0 or "".
- `row_waits(row)` → list of `{"on", "src"}`: from `notes` lines starting `waiting:` (`on: "llm"`, `src: "status"`), `parked:` (`on: "llm"`, src `status`), `compacting:` (`on: "compact"`), and `eca_screen_wait` (`on: "screen"`, `src: "screen"`).
- `row_spent(row)` → `{"src": "agent", "calls", "known", "in", "out", ...}` from `usage` (copy the numeric keys it has; names as in the save), or None; `cli_turn_usd` is added only when `cli_turn` has `total_cost_usd`, never summed with the rest.

## sol A: `proto9/lib/proc/procview.py`

The module above. Top comment: what it is and that it is read-only. Use `aos_req` (import it as `aos-boot` does: the entry put `lib/base` on `sys.path` and imported `aos_path`; this module just does `import aos_req`). Small helpers for reading a file's first line and a JSON file safely. No threads needed; sequential is fine. Keep it under 300 lines.

## sol B: `proto9/lib/proc/top/aos-top`

Executable Python entry (`#!/usr/bin/env python3`, chmod is done by opus). Header comment like `proto9/lib/proc/kernel/aos-boot` lines 1–5 (usage line, "Not in any spec: a tool of this install, like install"). Finds `lib/` exactly as `aos-boot` lines 28–32 do, then `import procview`.

`aos-top [-j] [-d DEPTH] [-q] [--attention U] [<kernel>]`; `<kernel>` defaults to `$AOS_KERNEL`, else `~/aos/run/root`.

- Default: a table, one line per row, indented two spaces per `depth`; columns `ID`, `STATUS` (ls status), `AGENT` (first status line or `-`), `WAITS` (comma-joined `on` of `row_waits`), `GOAL` (status and up to 40 chars of text), `HELD` (number of inbox entries), `IN`, `OUT` (from `row_spent`, `-` when absent). Kernel `ls` errors printed as one line `! <kernel>: <err>`.
- `-j`: one JSON object per row: the row from `walk` minus `notes` and `inbox`'s internals, plus `waits` and `spent`; `held` = the inbox list. Keys sorted, `ensure_ascii=False`.
- `-q`: also asks `<kernel>/kernel/procs/eca-kernel` (when that proc exists in the top kernel) `eca-kernel queue` once, through `aos_req.capture` with 5 s; adds `{"on": "slot", "src": "queue"}` to rows whose path appears as a waiting caller (print nothing more if the format is not understood; it is best-effort).
- `--attention U`: reads open items with `aos req U attention ls -j` once (5 s) and adds `{"on": "user", "src": "attention", "item": <id>}` to rows whose path equals the item's `from`; if the call fails, print one line on stderr and go on. (Check `proto9/spec/agent/attention/main.md` "rm, get, ls" for the `-j` field names; use them exactly.)
- Exit 0 when the top kernel answered, 1 when it did not (rows from files still printed), 2 on bad arguments (one `error:` line on stderr, as other aos tools do).

## sol C: `proto9/test/misc/p-top.sh`

A part file picked up by `misc.sh`; copy the frame of `proto9/test/misc/p-eca.sh` (init, `chk`, `trap aos-shutdown`, `aos-boot "$R"`, `finish`) and the fake model from `p-toolnl.sh` line 45 (`agent llm set "$H/lib/llm/fake-llm" fake`). Name `top`. Steps:

1. Boot a root `R=$W/r`. Exec an fsm agent `a1` from `$H/src/fsm-text` (`kernel exec --name a1 --cwd "$W/work"`), wait until `agent status` answers, set its llm to fake-llm.
2. Exec a second proc `b1` from `$H/src/fsm-text` and `kernel kill b1` (now `stopped`).
3. Exec a nested kernel `k2` from `$H/src/kernel` and, under it, an fsm agent `c1` (`aos req "$R/kernel/procs/k2" kernel exec --name c1 …`).
4. Checks with `aos-top "$R"` (the installed `$H/bin/aos-top`): exit 0; table has lines for `a1`, `b1` (`stopped`), `k2`, and an indented `c1`. With `-j`: every line parses as JSON (use `python3 -c`), `a1` has `agent` `idle`, `b1` has `status` `stopped`, `c1` has `depth` 1; no row has `in` 0 when the agent made no call (absent, not 0).
5. Silent kernel: `aos-top "$W/nope"` exits 1 within 10 s (wrap in `timeout 10`), prints one `!` line.
6. `aos-top -x` exits 2 with an `error:` line.

Last line through `finish` (`top: P pass, F fail`).

## Done means

Your file written; answer with one line: path, size, and anything in this sheet you could not follow and why.
