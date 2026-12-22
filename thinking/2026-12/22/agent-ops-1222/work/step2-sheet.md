Task sheet for step 2 of line agent-ops-1222 (end facts in `kernel ls -j`, `start --if-since`, `kill --if-since`): spec, code and tests, one sol each.

# Step 2: end facts and conditional start/kill

Read first: `thinking/2026-12/22/agent-ops-1222/design.md` §2 items 1 and 3, `plan.md` step 2, `work/facts-kernel.md` §1–§3. Rules: `proto9/spec/impl/` (spec English only; code 900 lines / 24 KB a file, 200 chars a line). **Write only your own files.** Do not touch `~/aos/run`. You run no tests; opus reviews, a sonnet runs them.

## What it means (all three parts follow this exactly)

For exec procs (`kind` `exec`) only; added procs get none of these keys.

- `since`: UTC time with milliseconds, `YYYY-MM-DDTHH:MM:SS.mmmZ`, when the entry's current status began (exec, start, wake, and the moment it ended). Each new value of an id is later than its last: if the clock gives the same or an earlier time, use the last plus 1 ms.
- `pid`: the process id while `running`; absent otherwise.
- After a run ends (status `stopped` or `sleeping`): `exit` = the exit code (int), or the signal name (`"SIGTERM"`, `"SIGKILL"`, …) when it died by a signal; `ran` = the `since` of the run that ended; `by` = `"kill"` (kernel kill, rm --kill), `"sleep"` (kernel sleep), `"shutdown"` (the kernel stopping put it to sleep), else `"self"` (it ended on its own: ctl stop, crash, exit). These three stay until the next start, which removes them.
- Kept in the registry like the other entry fields; an old registry without them loads (keys absent). `ls -l` does not change. Tools never read `registry.json`; `ls -j` is the interface.
- `kernel start --if-since <since> <id>`: acts only if the entry is stopped or sleeping (as plain `start`) **and** its `since` equals `<since>`; `kernel kill --if-since <since> <id>`: acts only if the entry is running and its `since` equals `<since>`. Otherwise nothing changes and the call fails (exit 1, per "Success and failure" in `spec/proc/kernel/main.md`) with a reason saying the since differs. The check and the action happen under the same hold, so no other call can slip between them. Not `--if-pid`: the OS reuses pids.

## sol A: spec (`proto9/spec/proc/kernel/`)

- `ls.md`: add `since`, `pid`, `exit`, `ran`, `by` to the `-j` keys, with the rules above (one short paragraph each in Details).
- `main-restart.md`: in "Each proc's state" say an ending records `exit`, `ran`, `by`; in "Starting again" add `start --if-since`.
- `main.md` "kill": add `kill --if-since`; one sentence why not by pid.
Match the files' style (headings, one rule per `###`, short). Answer with one line: files and sections changed.

## sol B: code (`proto9/lib/proc/kernel/`)

`kerncalls.py` (`ls_json`, `c_start`, `c_kill`, `c_sleep`), `kernlib.py` (`launch`, `watch`, `shutdown`), `kernreg.py` (`KEPT`, `save`, `load`). Record `since`/`pid` at launch, the end facts in `watch` from `Popen.returncode` (negative → `signal.Signals(-rc).name`) and a `why` the caller set on the entry before it terminates the proc (`kill`, `sleep`, `shutdown`; unset → `self`). `--if-since` parsed in `c_start`/`c_kill`, checked inside the same `hold`. Keep every file under the limits.

## sol C: tests (`proto9/spec/proc/kernel/test/endfacts.sh` + `endfacts.json`)

Copy the frame of `rename.sh`/`rename.json` (same `kernel-lib.sh` helpers, `child`, cleanup, carrier skip line); register the test the way `rename` is registered (grep `rename` in `proto9/spec/proc/kernel/decl.json` and the test folder; do the same and nothing more). Cases, each one check:

1. exec a child; `ls -j` row has `since` (matches the format) and `pid` (int); no `exit`/`by`/`ran`.
2. the child exits by itself with code 3 → `stopped`, `by` `self`, `exit` 3, `ran` = the since from case 1, `since` newer; no `pid`.
3. `start` it → `since` new and different from all before; `exit`/`by`/`ran` gone.
4. `kill` it → `by` `kill`, `exit` is an int or a name starting `SIG`.
5. `start`, then `sleep` → `sleeping`, `by` `sleep`.
6. `start --if-since <stale>` on the sleeping one → exit 1, `ls -j` row unchanged; `start --if-since <its since>` → running.
7. `kill --if-since <stale>` → exit 1, still running; `kill --if-since <its since>` → stopped, `by` `kill`.
A child that exits by itself: use a small target script the test writes into its own temp folder (see how `child` makes one). Answer with one line: files written.

## sol B, second try (opus, after rejecting a rewrite): minimal edits only

The first code try rewrote shutdown, save and the start/kill paths and changed comments and messages; it was rejected (kept in the line's scratch as `step2-code-rejected.diff`). Do **only** these edits; change no other line, comment or message.

1. `kernreg.py`: append `'since', 'exit', 'ran', 'by'` to `KEPT` (keep its comment). Add `def stamp(e):` setting `e['since']` to now as `YYYY-MM-DDTHH:MM:SS.mmmZ`, or to the last value plus 1 ms when now is not later than `e.get('since')` (compare as datetimes). `save` and `load` stay as they are (missing keys are written null and read back as null; that is fine).
2. `kernlib.py`, new method `mark_ended(self, e, p, status)` (call it with `self.lock` held): if `e.get('popen') is not p` return; if `e.get('ended') is p`: only fill `e['exit']` when it is None and `p.poll()` is not None, then return. Else: `e['ended'] = p`, `e['status'] = status`, `e['ran'] = e.get('since')`, `e['by'] = e.pop('why', None) or 'self'`, `e['exit'] = exit_fact(p.poll())` (None if still None), `kernreg.stamp(e)`. `exit_fact(rc)`: int code, or `signal.Signals(-rc).name` for rc < 0 (`f'SIG{-rc}'` if unknown).
3. `kernlib.py` `launch`: where it sets `e['popen'], e['status'], …` add `kernreg.stamp(e)` and pop `'ended', 'exit', 'ran', 'by', 'why'` next to the existing pops. The two `e['status'] = 'stopped'` on a failed start: add `kernreg.stamp(e)` after each.
4. `kernlib.py` `watch`: replace `e['status'] = e.pop('ending', None) or 'stopped'` by `self.mark_ended(e, p, e.pop('ending', None) or 'stopped')` (the log line uses `e["status"]` as now). `shutdown`: next to `e.setdefault('ending', 'sleeping')` add `e.setdefault('why', 'shutdown')`; in its fallback `e['status'] = e.get('ending') or 'sleeping'` becomes `self.mark_ended(e, e['popen'], e.get('ending') or 'sleeping')`.
5. `kerncalls.py`: `c_sleep` sets `e['why'] = 'sleep'` next to `ending`; `c_kill` and the `rm --kill` branch set `e['why'] = 'kill'` next to `ending`. Their fallback `e['status'] = …` lines become `self.mark_ended(e, p, '<same status>')` (keep the `if e.get('popen') is p` guard).
6. `kerncalls.py` `--if-since`: in the `start|wake|sleep|kill` dispatch, accept `start --if-since S <id>` and `kill --if-since S <id>` (else the usage error as now, mentioning the flag for those two). Pass `expected=S` to `c_start` / `c_kill`. In `c_kill`, inside the existing `with self.lock:` before setting `ending`: if `expected` and `e.get('since') != expected` → release the lock and `return self.fail(out, f'{i}: since differs (expected {S}, found {e.get("since")}); nothing changed')`; also refuse an added proc there (`kind != 'exec'`). In `c_start`, pass `expected` into `launch(i, allowed, expected=None)`, which checks it right after the `allowed` check under its lock with the same message.
7. `ls_json`: for `kind == 'exec'` add `since` always, `pid` (from `e['popen'].pid`) when running, `exit`, `ran`, `by` when not running; only keys whose value is not None. Usage/HELP strings: add `[--if-since <since>]` to `start` and `kill`.
