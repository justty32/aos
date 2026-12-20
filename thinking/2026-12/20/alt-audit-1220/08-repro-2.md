Second reproduction batch of alt-audit-1220, part 2: the kill‖start race recipe, the tool findings and the agent-core findings (setup and verdict table in 08-repro.md).

# 08 — reproductions, part 2

Same env and conventions as 08-repro.md.

## 6. kill ‖ start race — smallest deterministic recipe

`t/slow.sh`: appends `$$` to `$AOS_PROC_SELF/pids`, `exec sleep 300` (dies at once on SIGTERM). `race3.py ROOT ID dead [D]` (in-process `aosreq.capture`, no `aos` start-up cost): a thread sends `kernel kill ID`; the main thread spins on `/proc/<old pid>/stat` until the old process is a zombie or gone, sleeps D, then sends `kernel start ID`. `try.sh` makes sure ID runs first, runs one try, waits 1 s, prints `kernel ls -l` status and which pids in `pids` are alive.
```
aos req $R kernel exec --name r1 $E/t/slow.sh
8 × try.sh r1 dead       → every try: kill (0,'') at 1.5 ms, start (0,'') at 0.806 s, status=stopped, one more live pid
                           after 8 tries: status=stopped, 8 live `sleep 300` (ppid = the kernel)
aos req $R kernel kill r1 → "r1 is stopped already" rc=1        (none of them reachable)
D=0.0005 → 2/2 race lost (stopped + extra process);  D=0.001 / 0.002 / 0.005 → 6/6 fine (running, one process)
```
So: start sent within about 0.5 ms after the old process dies, before kill has answered (kill answers at ~1.5 ms), always loses. A shell recipe (`aos req … kill & poll; aos req … start`) is too slow because `aos` itself takes ~40 ms to start. All orphans were killed by pid afterwards.

The window, file by file (repo lines, identical in the scratch copy):
- `lib/proc/kernel/kernlib.py:247-249` — `watch()` sees the process end and, under the lock, sets `status = e.pop('ending') or 'stopped'` → `stopped` is visible to everyone from here.
- `kernlib.py:252-253` — `save()` (json dump + file replace) and only then `done.set()`.
- `kernlib.py:274` — `terminate()` in the kill thread is still in `done.wait(5)` until that `done.set()`.
- `lib/proc/kernel/kerncalls.py:63-72` — `hold(i)` with no status: a start is let in while a kill on the same proc is in flight (the busy counter is not exclusion).
- `kerncalls.py:165` — `c_start` reads `e['status']` without the lock, sees `stopped`, calls `launch`.
- `kernlib.py:159-212` — `launch` holds the lock through Popen and sets `status='running'` at :212.
- `kerncalls.py:201-202` — after `terminate()` returns, `c_kill` takes the lock and writes `status='stopped'` unconditionally, over the new `running`. From then the new process is untracked, and the next `start` passes the check and runs another one on the same root.
The same shape is in `c_sleep` (`kerncalls.py:184-186`: `terminate`, then `status='sleeping'`), so sleep‖start would leave a running process recorded `sleeping` (not run).

## 7. 01-tool H1 — blueprint through a folder link

`B=$E/t/bp`: `B/outside/agent` = copy of fsm-text's `agent/`; `B/base` = fsm-text with `agent → B/outside/agent`, `.exec` → `home/lib/agent/agent-src`; `B/srcout/mine` made beforehand (`cp -a B/base`); `bp.py`: `mine = src('mine', B/base, system='NEW\n', ext_add={'agent':['zz']}); blueprint({'bpx': proc(mine)})`.
```
aos-blueprint build bp.py $R --src $B/srcout
  there write …/srcout/mine from …/base: system, agent ext +zz
  done aos req $R kernel exec --name bpx …/srcout/mine        rc=0
diff -r B/outside.orig B/outside:
  agent/meta.json:  {"ext": [... "llm-self"]}  →  {"ext": [... "llm-self", "zz"]}
  agent/system.md:  (7 lines)  →  NEW
```
REPRODUCED with the destination already there: the files outside `--src` were rewritten, and build reported `there` (nothing needed), because the comparison reads `dest` through the same link (see N4).

## 8–11. 01-tool M1, M2, M3, M4

M1, tools `t/tx124`, `t/tx130`, `t/tx3` print one line and exit with that code:
```
echo '{}' | aos req $X agent tools call tx124 → "printed by tx124" + "tools call: the agent stopped the tool (it ran out of its time (300 s)); …" rc=4, 0.13 s
… tx130 → "… the agent stopped the tool (the agent is stopping); …" rc=4
… tx3   → "printed by tx3" rc=4 (no extra line)
agent ask 'use tx124 {}' → "tool results: error (exit 124): printed by tx124"  (model path fine)
```
M2, folder tool `t/ftool`: `tooldef.json` ok, `.exec → run.sh` whose first line is `#!/nonexistent/interp`; hooks `tool` and `before_tool` = `t/evlog` (appends its stdin to `ev.log`).
```
echo '{}' | X agent tools call ftool → "tools call: the tool could not be called (…/ftool/.exec: No such file or directory) …" rc=1
  ev.log: before_tool only
X agent ask 'use ftool {}' → ev.log: before_tool, then tool {"ok": false, "exit": null, …}
```
M3, folder `t/ft2` with `.exec` that answers `tooldef` with description "FROM EXEC" and logs each run, plus `tooldef.json` "FROM JSON":
```
X agent tools add $E/t/ft2; tools get ft2 → "description": "FROM JSON"; the .exec log was never written
folder t/ft3: same .exec, no tooldef.json → tools add: "not a tool (tooldef v0.1.0): …/ft3/tooldef.json: [Errno 2] …" rc=1
```
M4:
```
X agent tools add $E/home/tool/base/leave_set
echo '{"time":"help"}' | X agent tools call leave_set → the program's 12-line usage, rc=0; no leave.json made
echo '{"time":"-h"}'   | … → same, rc=0
echo '{"time":"25:99"}'| … → "leave_set: error: ArgumentsBad …" rc=4   (ran, not refused before running)
printf '{"to":X,"title":"a\tb","text":"hi"}' | X agent tools call mail_send → "error: mail send: the title has a TAB …" rc=4
```
All REPRODUCED.

## 12–14. 01-tool M10, M11, M12 (p9ft, all inside `$E/t/p9`)

M10: `sleep 120 &` (pid 691239, mine) written into `mnt.pid`.
```
P9FT_MNT=$E/t/p9/mnt p9ft.sh up     → "already up: pid 691239, mounted on …" rc=0 (nothing mounted)
… status → "up: pid 691239, NOT mounted on …"
… down   → "unmounted …" rc=0; my sleep exited 143 (SIGTERM from p9ft.sh)
```
M11: `P9FT_MNT="$E/t/p9/a b/mnt" p9ft.sh up --root $R` → mounted (`/proc/self/mounts`: `…/a\040b/mnt fuse.p9ft`); `kill -9 <p9ft>`; 2 s later the watchdog has exited, the mount is still listed and `stat` gives "Transport endpoint is not connected". Control without a blank (`…/plain/mnt`): after `kill -9`, mount gone. I removed the dead one with `fusermount3 -u -z`. REPRODUCED.

M12: `aos-mount $R $E/t/p9/m12`; `kill -STOP <p9ft>`; `timeout 8 aos-unmount --lazy $E/t/p9/m12` → killed by the timeout after 8.0 s (rc 124), mount still there; after `kill -CONT`, `aos-unmount` → rc 0 in 0.09 s. REPRODUCED; whether a second aos-unmount waits on the lock was not checked.

## 15–20. 01-agent-core #2–#7

#2 (M2): agent `c1` with llm `t/mediallm` (runs fake-llm; on compact's summary request adds `"media":[{"mime":"image/png","path":…}]`; checked by hand: it does). Hooks `compacted`, `compact_failed` → evlog.
```
X agent compact -k 0 → "compacted 4 entries into 1, kept 0" rc=0; ev.log: compacted {"replaced": 4, "kept": 0}; no compact_failed
```
#3 (M3), c1 back on fake-llm:
```
agent say "slow 10" (t=0.03) ; agent ctl pause -t 1 → "pause timed out after 1s …" rc=3 (t=2.07)
agent compact -k 0 → "compacted 3 entries into 1, kept 1" rc=0 at t=2.17; status still busy, the round's fake-llm still running
10 s later: history = summary / slow 10 / echo: slow 10; status paused
```
#4 (M4), user node `u` with `ext add attention`:
```
echo '{"title":"build failed","text":"the build failed"}' | U attention notify --from $X → u1
U attention next --via test → shows u1
same notify again → u1 rc=0 (nothing new); ls -j: u1 state "shown", "ended" set; next → "this batch 0"
```
#5 (M5): notify A `{"title":"x","text":"ok go"}` (notes ["terms"], chars 2) and B (Chinese text, notes none, chars 25), same level normal. `next -j` order: A, then B — the noted one first.
#6 (M6): `U/attention/limits.json` = `[{"cost":"waiting","who":"each","per":"now","max":3,"then":"refuse"}]`; three asks q1–q3 from c1 → u2, u3, u4. Resend q1 → "over limit 1 (waiting each now): used 4, max 3" rc=5. After `rm u4`, resend q1 → u2. REPRODUCED.

#7 (L1): before_llm hook `-b -t 600` that sleeps 20 s.
```
(agent ask -t 120 "hello five") & ; 2 s later: aos req c1 ctl stop → rc=0 at 2.08 s
ask → "agent stopped. The message (id m6) is kept …" rc=3 at 20.06 s   (hook ran its full 20 s)
same with `kernel kill c1` at 2 s → ask: "reply … ended without its closing frame" rc=125 at 7.04 s; kill rc=0 at 7.04 s
```
REPRODUCED: ctl stop's "reply immediately" waits for the hook; under kill the waiting ask gets 125, not 3 (and see N1).
