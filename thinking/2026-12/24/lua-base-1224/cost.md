Thinker C of lua-base-1224: what a language-runtime base costs and buys, Lua versus Python, and migration in steps; all numbers are estimates.

Thinker C (cost) of lua-base-1224.

# cost: Lua or Python base, the migration

Code read, nothing run; every number is an estimate (est.).

## 1. Conclusion

1. One `aos req` costs about 40-80 ms (est.); over 99% is starting Python and importing about 12 modules, the socket trip is 0.1 ms. A fast client gets most of the speed without touching the foundation.
2. Speed matters for tests (192 shell harnesses), boot, hooks/timers/tools (each a fork+exec) and many small procs; not for an agent turn, where the model takes 2-60 s.
3. "Denser logic" is real for bookkeeping only (registry, mail, timers, wake order, routing). LLM CLIs stay OS processes in bwrap, so the process and namespace code (a large share of the hard code) stays.
4. Lua wins on embedding and sandboxing, Python on libraries, the 310 existing modules, and what agents write well. Shape: Python host, Lua only as a small sandboxed policy language.
5. The valuable part is one interface description with two possible backings (folder or code). It needs no new language; do it first.

## 2. Pictures

**P1. Where 60 ms goes (one `aos req K kernel ls`, est.)**
```
fork+exec python3      | 1 ms
interpreter start      |######## 15-25 ms
import 12 aos modules  |############ 20-40 ms (bytecode cached? unsure)
find X: ~10 stat/open  | 0.1 ms
connect+send+reply     | 0.1 ms
kernel handler thread  | 0.1-1 ms
same call in-process   . 0.001 ms
```
Caption: the cost is client start, not files or sockets.

**P2. Does the speed matter?**
```
agent turn      |==== model 2-60 s ====|tool 0.1 s|   no (<5%)
test suite      |aos|aos|aos|aos| ... thousands    yes (minutes -> seconds)
boot, 10 procs  |py+bwrap| x10, wake retry 0.5-15 s yes
hook/timer/tool fork+exec 30-60 ms each             yes if >10/s
1000 small procs 1000 Pythons x ~12 MB = 12 GB      too heavy today
```
Caption: speed buys a faster development loop and many small procs, not faster agents.

**P3. Complexity that exists because state is spread over processes and files**

| Today (real code) | Why it is hard | In one runtime |
|---|---|---|
| Boot-wake race: `kernwake.py`, retries 600 s | kernels wake their procs side by side; a list named a link made 0.3 s later (12-24) | wait on "service X is up"; no polling |
| Who is alive, who poses: `kernold.py` 359 lines | guessed from `/proc/<pid>/environ`, start time, pidfd, mount namespace | the runtime holds the object; identity is a reference |
| Registry: `kernreg.py` 265 lines, rename journal | whole file rewritten per change; a failed write stopped other retries (12-24) | one table, one save point |
| Never follow a link: `kernfd.py`, `mailput._walk`; 168 such lines | a shut-in proc writes where the kernel reads | no paths, no link tricks |
| Kill trees: `aos_kill.py`; `.sock` polled each 10 ms | pid reuse, sessions, zombies | cancel a coroutine; CLIs still need all of it |

In the code: 120 whole-file writes, 71 process starts, 47 threads, 42 sleeps, 231 lines on `/proc` or pidfd.

**P4. What gets worse in one runtime**
```
today: [kernel][mail][timer][agent]   one dies, the rest live; ps, kill, cgroup, bwrap per box
after: [ kernel+mail+timer+agents ]   one bug, loop or blocking call stops all
```
Lost: `ps`/`kill` per proc, memory and CPU caps per proc, namespace shut-in (a language sandbox is far weaker against hostile code), upgrading one proc by restarting it. Lua softens this (separate states, a memory cap per state, an instruction-count hook that stops a loop); Python cannot.

**P5. Lua versus Python for this project**

| | Lua 5.4 / LuaJIT | Python 3 | Winner |
|---|---|---|---|
| Embedding | 300 KB C library, made for it | heavy, one per process | Lua |
| Sandbox | separate states, `_ENV`, caps | none that holds | Lua |
| Coroutines | cheap, stackful | asyncio, coloured functions | Lua |
| Speed | start 1 ms; 2-5x CPython, JIT 10-50x (est.) | start 20 ms + imports | Lua |
| HTTP/TLS, JSON, subprocess, pty | thin; luarocks C builds hurt on WSL | all there | Python |
| FUSE | no kept binding (unsure) | `tool/p9ft/fuselow.py`, no libfuse | Python |
| What agents write well | fair: 1-based, nil holes, globals, 5.1/5.4/JIT split | best | Python |
| Types, schema tools | LuaLS notes, Teal; thin | hints, jsonschema, pydantic | Python |
| Existing 310 modules, 47k lines | rewrite: months | reuse in place | Python |

Caption: Lua is the better kernel language, Python the better language for this project today. Hybrids: (a) pure Python with an in-process object bus: cheapest, first; (b) Python host + embedded Lua (lupa; not installed here) for user hooks, gates, routes; (c) small C/Rust/Go host + Lua: the clean end shape, a full rewrite, only if step 3 proves the need. `tool/lualib` already turns Lua tables into aos folders.

**P6. Migration stairs (each step leaves a working system)**
```
0 measure (2-3 d)  -> 1 interface description (1-2 wk) -> 2 one domain in-process (1-2 wk)
  -> 3 procs of one kernel folded (3-6 wk) -> 4 folder tree becomes a view (4-8 wk+)
```
| Step | Proves | If it fails, throw away |
|---|---|---|
| 1 `iface.json` for kernel, mail, timer; help, argument checks, MCP tools generated | today's words fit a schema | nothing: better help stays |
| 2 mail door + timer as objects in the kernel process, same `.sock` words, folder kept as dump | one contract, two backings | a flag turns it back |
| 3 procs with no outside CLI become coroutines; folders still written | density; crash containment | the runtime; folders never left |
| 4 state lives in the runtime, FUSE read-write | the end picture | costly; enter only on step 3's numbers |

Sizes: agent-weeks (est.). The 192 test harnesses speak through `aos`, so they survive every step.

## 3. Examples

**E1. Mail: today, versus step 2 inside one kernel**
```
$ aos req /t/kernel/procs/bob agent mail put < letter.json
  # python start, walk bob's folder (no links), door .sock or spool file, rename
bus.call("bob", "mail.put", letter)   -- ~1 us; from a shell the same aos req line still works
```
**E2. Boot order: today a retry loop, in a runtime a wait**
```python
WAKE_WAITS = (0.5, 1, 2, 4, 8, 15)   # kernwake.py: try again until the path is there
```
```lua
await(up "eca-kernel")   -- sketch: the runtime knows when a service is up
start(proc)
```
**E3. Reading state when it is not a file**
```
today:  cat K/kernel/registry.json | grep sleeping
after:  aos req K dump kernel.registry | grep sleeping   # or cat on the FUSE view
```

## 4. Analogies

- Redis: one process, tables in memory, Lua scripts inside (as in Neovim, nginx), still a text protocol and a dump file. Closest to the target.
- Erlang: thousands of cheap procs with mailboxes in one runtime; a supervisor catches a crash. Step 3.
- `/proc`, `/sys`: the kernel is code, the files are a view. Step 4.
- SQLite versus a folder of CSVs: consistent, fast, but `cat` is gone; a `sqlite3` shell had to exist.

## 5. Uncertain, needs an experiment

- The real split of the 60 ms; whether the install has bytecode (`sys.dont_write_bytecode` is set, `install/install` shows no compile step).
- First experiment (2-3 days), measure: (a) 1000x `aos req K kernel ls`, wall time, split by `python -X importtime` and `strace -c`; (b) the same words from a tiny C/Lua client; (c) test suite wall time and the share spent starting `aos`; (d) boot time by phase. If (b) is 10x faster and tests 3x, take the baseline first.
- Whether a Lua sandbox holds against an agent that writes its own hook: needs an attack test.

**Tools agents need once state leaves files** (three new, 2-3 weeks est.): keep `aos req`; NEW help and MCP tools generated from the schema (`aos-mcp` already asks `tools ls -j`); NEW `dump`/`load` per domain (text out and in: grep, diff, backup, hand edits); the FUSE view (read-only exists); logs stay real files; NEW an `eval` door for the owner. Lost unless rebuilt: `cp -r` to copy an agent, path lists as the permission language.

**Keep plan9 style, speed up hot paths only: verdict**
- Speed: about 80-90% (est.) comes from a fast client (C or Lua, ~2 ms), bytecode, events instead of sleep loops. No new base needed.
- Density: partly, by folding bookkeeping into the kernel process in Python; isolation is the price either way.
- Not available this way: one checked interface description with two backings. That is the real gain; it needs no new language.

## 6. Decisions only the user can make

- What is this for? [ ] speed of today's tree (take the baseline) [ ] thousands of small procs (step 3) [ ] the interface with two backings (step 1, then decide) [ ] all, in that order
- Where may Lua enter? [ ] nowhere yet, Python in-process first [ ] only as a sandboxed policy language for hooks, gates, routes [ ] as the new base, rewrite accepted
- Is the folder still the truth, and may one crash take several procs? [ ] folder always, one process per proc stays [ ] per domain: bookkeeping may fold, agents never [ ] the runtime is the truth, folders are a view, a supervisor restarts
