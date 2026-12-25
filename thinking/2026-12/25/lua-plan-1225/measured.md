This file holds the measured numbers of line lua-plan-1225 (2026-12-25): requests, live objects, two writers, boot, an agent round, memory, and the probe made after the design.

# Measured

Home machine, 12 cores, ten other lines at work: load 8-18, during the probe (sections 8-11) 26-40. "Lowest" is the lowest batch mean and the number to compare; medians moved up to 55% with load. Code: HEAD of 11:24-11:55 in a scratch aos. Python 3.14, Lua 5.4/5.5, LuaJIT 2.1. INFERRED marks what was not measured. Scripts are in [try/](try/); "not kept" means the script was left out. `bench.py`, `agentbench.py`, `mem.py`, `timer.py` were trimmed after their runs and since then only checked for syntax.

## 1. One request, one process per call (`bench.py`, `tiny.c`, `tinyjit.lua`)

ms wall, 10 batches of 100, two runs.

| Caller | Lowest | Median |
|---|---|---|
| `aos req K kernel ls` | 16.8 | 20.7 / 25.5 |
| `python3 -c pass` | 5.7 | 6.5 / 7.4 |
| Python `-I -S`, 45-line client (not kept) | 4.8 | 6.8 / 5.9 |
| Lua 5.4 / 5.5 + small C module (not kept) | 0.70 / 0.58 | 0.7-1.0 |
| LuaJIT FFI client | 0.59 | 0.6-0.95 |
| C client (71 lines) | 0.34 | 0.4 |
| same request from a process already running | 0.26 (`ls`), 0.04 (`help`) | 0.28, 0.06 |

- Of the 17 ms: Python start 5.7, imports and the rest about 11.
- The tiny clients gave the same output and exit code on 7 requests. They leave out path lookup, `.in/.out`, pointer files, stdin forwarding, the terminal filter and `aos`'s error texts.

## 2. A live object behind `.sock` (`counter.py`; `counter.lua` + `obj.lua`)

| | Python | LuaJIT |
|---|---|---|
| lines | 199 | 190 (socket, JSON, signals by hand) |
| memory, Pss | 6.4 MB | 1.3 MB |
| `get`, lowest | 0.027 ms | 0.020 ms |
| `inc` with a whole-file write, lowest | 0.031 | 0.046 |
| start to ready, median | 21 ms | 1.2 ms |

`kernel exec`, `req`, `help`, `ls`, `kill`, `start` worked on both with no change to aos.

## 3. Many objects in one process (`host.py`, `hostserve.py`; C host not kept)

| Host, N=1000 | KB per object | Total Pss | Start |
|---|---|---|---|
| Python, one loop | 1.1 | 7.1 MB | 40-47 ms |
| Python, repo's `aos_serve` (a thread per socket) | 25 | 34 MB | 235-260 ms |
| C host, a Lua 5.4 state per object | 31 | 31 MB | 41-58 ms |

- A 5 s busy object made another wait 4.5 s in one loop, 0.04 s under `aos_serve`.
- An uncaught `exit` kills a one-loop host with all its objects; under `aos_serve` Python's `sys.exit` ends only that call. A raised error fails only its request.
- With 1024 fds: one loop stops near 1020 objects, `aos_serve` at 511.
- Lua states with an 8 MB cap and a 200 ms hook stopped endless loops and memory eaters, not a long C call: one `string.find` blocked the host for over 40 s.

## 4. A person and the object change `count` at once (`race.py`, `race2.py`; run twice, within about 10%)

200 rounds: the "person" reads the file, thinks 0-20 ms, writes the whole file by rename. The object does `inc` about every 5 ms.

| The object | Person's edits lost | Object's changes lost |
|---|---|---|
| never re-reads | 200 of 200, silent | 0 |
| re-reads when the file changed | 0-4 | about 380 of 475, silent |
| overwrites, keeps theirs beside | 200, nearly all kept in `.theirs` | 0 |
| version + hash | about 180, nearly all kept beside | 0 |
| lock, person ignores it | 1 | about 380, silent |
| lock, person takes it too | 0 | 0 |
| person asks `inc` | 0 | 0 |
| person asks `get`, thinks, `set` | 0 | about 390, silent |
| person asks `set --if-version` | 0 | 0, after about 5 retries a round |

- A write placed exactly between check and rename is lost silently 100 of 100. That gap is 2-11 microseconds.
- A write costs 0.010-0.015 ms, no fsync; 0.23-0.31 with 100 KB of state.
- vim and nvim warn at `:w` that the file changed; answering `y` overwrites.

## 5. Boot, 10 boots each (not kept)

10 Python procs: 0.40 s lowest, 0.42 median; 20: 0.68 / 0.89; none: 0.25 / 0.28. Fixed waits: 0.1 s in every `aos-boot`, up to 0.8 s for each proc without `.sock`.

## 6. An agent round without a model (`agentbench.py`, fake llm)

No tool call: 64-84 ms lowest, 91-102 median, 12 processes. One tool call: 125 / 186, 25 processes. Tests: of 66 s in 8 harnesses about 80% is waiting; Python starts are 5-12% (INFERRED).

## 7. Memory (`mem.py`; live tree read only), Pss in MB

| | MB |
|---|---|
| kernel, or llm kernel | 12 each |
| Python proc / socat proc | 5.8 / 1.2 |
| idle fsm agent = agent 18.3 + timer process 8.1 | 26 |
| live tree, 127 processes | 1423 |
| of it 30 `agent-src` / 36 `timerproc` | 555 / 374 |

Counted later the same day: of the 36 timer lists on the live tree, 32 were empty, then 31 (one agent had added a timer).

## 8. Probe: one counter, three backings (scripts not kept; the counters are close to section 2)

| `aos call X <word>` | Script folder | Live, bare handler | Live on `Proc` |
|---|---|---|---|
| `get`, `inc` | value / empty, 0 | same | same |
| `help` | 2 lines, 0 | same | 6 lines (adds the proc words) |
| unknown word, no word | one text, 2 | same | other texts, 2 |

- `aos req` on a script folder: 127. `aos exec` on a live one: 126. `aos call` on a stopped one: 126. `.exec` and `.sock` in one folder: `aos call` refuses, 2.
- `X counter get` on `Proc` reached the handler with no override.
- The design's script, `flock` on the replaced file, 200 `inc`, 8 at once: 183, 187, 178. With a lock file that stays: 200, 200, 200. The script in [interface.md](interface.md) run directly: 200, three times.

## 9. Probe: fit against `spec/proc`, 22 checks

`counter.py`, `counter.lua`, an `aos_serve` object: 20 pass, 2 fail (`log`, the form of `help`). A bare handler: 1. On `Proc`: 22. A script folder: none, it takes no requests.

## 10. Probe: the timer folded into the agent (`fold.py`, `timer.py`), 3 agents each

| Idle fsm agent, MB | Agent | Timer process | Total |
|---|---|---|---|
| separate | 18.8 | 8.3 | 27.1 |
| folded | 19.4 | - | 19.4 |

- Saves 7.7 MB; after one fired timer 29.8 against 19.6, so 10.2. For 36 agents 280-370 MB (INFERRED).
- Timers fired in both. During a 30 s model call: at most 0.07 s late.
- `kill -9` of the agent with a target running: separate, the target ended; folded, it lived on.
- `kill -9` of the timer process: started again, list kept.

## 11. Probe: LuaJIT coroutines (`co.lua`, 93 lines; `co.py`)

20 requests wait 5 s on a fake server; `get` in a loop meanwhile. ms:

| Pending | Median | p99 | Worst |
|---|---|---|---|
| 0 | 0.014 | 0.064 | 4.4 |
| 20, run 1 / run 2 | 0.031 / 0.036 | 1.58 / 0.061 | 9.1 / 10.0 |

All 20 answered at 5.30 s; Pss 0.8 to 1.05 MB (1.3 in a later run); `aos req` works on it.

## Not measured

An in-process call; a real model or CLI round; the whole test suite; boot with namespace lists; a person at human speed; a full host on `Proc`; WSL; requests with stdin or large replies through the tiny clients; P1a.
