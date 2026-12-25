A trial that can be deleted as one folder: one Python process ("the host") that holds many small objects, each an ordinary named place in the tree.

# tool/lualib/trial-host

← [lualib](../README.md) | plan: [lua-plan-1225, T3](../../../../thinking/2026-12/25/lua-plan-1225/steps.md) | results and how to try it, in Chinese: [py-host-1225](../../../../thinking/2026-12/25/py-host-1225/README.md)

Not installed, and no finished interface: every name here is open. Nothing else in proto9 knows this folder.

## Files

| File | What |
|---|---|
| `.exec`, `hostlib.py` | the host, a proc of the kernel: `kernel exec --name h --log log <this folder>` |
| `held/.exec` | one object as a proc of the kernel, served by the host: `kernel exec --name c --log log -- <this folder>/held <host root> FILE [ARG...]` |
| `agentobj.py`, `measure` | the one crowd there is: N unmodified idle agents, a process each against one host (`measure 11 <kernel root>`); for measuring only |
| `check` | the tests: `check <kernel root>`, in a scratch tree; `bad.py` is the misbehaving object for them |

## An object

A Python file with `new(dir, *args)` -> `call(argv, stdin, out)` -> exit code (the file's stem is the domain word, `dir` is `X/<word>`), or with `proc(root, *args)` -> a `proclib.Proc`. `../trial/counter-py/counter.py` is used unchanged.

- Calls to one object run at the same time, one thread each: the object locks its own changes.
- What must last is a file it writes before it answers. A value it keeps is changed by asking it. Both are assumptions, written at the top of `hostlib.py`.
- The host keeps nothing else. A changed file is taken at the next load; objects of the same version of a file share its module, so its globals too.

## Two doors

| | inside | held |
|---|---|---|
| start | `X host load NAME FILE [ARG...]` | `kernel exec ... held ...` |
| where it is | `X/host/objs/NAME` | `K/kernel/procs/NAME`, as any proc |
| listed by | `X host ls` | `kernel ls`, and `X host ls` |
| stop, start, forget | its `ctl stop`; `load NAME`; `unload NAME` (the folder stays) | `kernel kill`, `start`, `rm` |
| after the host starts again | back, unless it was stopped | stopped with the host; `kernel start`, or `--end-behavior always` on both (all back 2.4 s after a `kill -9`) |
| log | in the host's log | its own `X/log` |
| `state` after `kill -9` of the host | still says `running` until the host is back | gone |
| cost | two threads | the same and one small `socat` |

An object that opens its sockets itself (`SERVES = True` on its `Proc`, as `agentobj.py`) is not guarded call by call. What a hosted agent does not get: `--env` and `--cwd` of its own `kernel exec`, and log lines under its own name.

## What one process cannot keep apart

Kept apart: an object that raises, calls `sys.exit`, returns nonsense, waits for ever, loops in Python, or runs out of memory (`AOS_HOST_DATA_MB`, 1024 for the whole host: the call that hits it fails, usually the eater's, but any other may) costs its own call.

Not kept apart:
- `os._exit` or a crash ends all of them; what was answered is on disk.
- One long C call (a bad regular expression) stops all of them until it returns.
- A thread cannot be ended. An object that hangs can be stopped, but not loaded again while its old call lives (it might still write); only a restart of the host clears that. Threads an object started itself are not counted.
- Environment, limits, memory cap, namespace box and Linux user are the host's.

So: only code we wrote, nothing that needs a box, nothing written by a model.
