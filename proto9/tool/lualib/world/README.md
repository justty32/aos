A standing Lua world: one ordinary proc (LuaJIT) in which many small Lua programs run and wait for many agents at once; a trial, one folder, not installed.

# tool/lualib/world

← [lualib](../README.md) | needs [trial](../trial/README.md) (its `client.lua` and `json.lua`) | plan: [steps-lua](../../../../thinking/2026-12/25/lua-plan-1225/steps-lua.md) | how to try it, in Chinese: [lua-world-1225](../../../../thinking/2026-12/25/lua-world-1225/README.md)

No finished interface: every name here is open. Nothing else in proto9 knows this folder.

**No untrusted code.** A program here runs with your rights, in one process with all the others. The limits below catch mistakes, not intent. Code written by a model goes through your eyes first, or into a proc of its own.

## Files

| File | What |
|---|---|
| `.exec` | what `kernel exec <this folder>` runs |
| `world.lua` | the words of the world, start and stop |
| `runs.lua` | programs: start, stop, their record on disk, what a restart says |
| `objects.lua` | tables of words behind `W NAME word` |
| `sched.lua` | tasks that give way while they wait, and the limits on each |
| `net.lua` | requests in and out over sockets, and running `aos` where there is no socket |
| `sys.lua` | the system calls (FFI) and whole-file writes |
| `try`, `test`, `test.lua` | use it on a tree of its own; the tests with a fake model |
| `examples/` | programs and an object to start from |

W is the world's root, `K/kernel/procs/<name>`.

## Programs

A program is a file `W/world/programs/NAME.lua` (or a link to one). Put the file there, that is all; it is read at each start. Its first line is a comment that says what it does: `world ls` shows it.

| Word | What |
|---|---|
| `world ls` | the programs, one line each |
| `world start [-i] NAME [ARG...]` | start it, print the run's id (`five.12`), do not wait |
| `world run [-i] NAME [ARG...]` | start it, wait for its end; its output, its exit code |
| `world wait RUN` | wait for the end of a run; its output, its exit code |
| `world out RUN` | what it has printed so far |
| `world log RUN` | what it asked whom and what came back, one JSON line each |
| `world stop RUN` | end it now |
| `world status` | what runs and what waits for whom; then the last ended runs |
| `world get [-v] KEY`, `world set --if-version N KEY [VALUE...]` | a value the world keeps; see below |
| `world load OBJECT` | read `W/world/objects/OBJECT.lua` again |

`-i`: this call's stdin is the program's input. Without it the program's input is empty.

A program written for `lua` with `trial/client.lua` runs here unchanged: `require "client"` gives the same functions, but a wait stops only this program. `print`, `io.write`, `io.read`, `arg`, `os.exit(N)` and `os.getenv` are its own or as usual. Two functions more:

- `aos.all{f1, f2, ...}` runs the functions at the same time and returns a list of their results, in order. When one fails, the others are waited for and then the first error is raised.
- `aos.sleep(seconds)`.

And `require "world"`: `get(key)` -> value, version; `set(key, value, version)`.

Not here, because they would stop everybody: `io.popen`, `os.execute` (use `aos.open(path):call(...)`), `require "ffi"`. No `ask` inside a function given to `string.gsub` or `table.sort`: LuaJIT cannot wait there and says so.

## Objects

An object is a file `W/world/objects/NAME.lua` that returns `function(dir) return {help = "word\tsentence\n...", word = function(...) end} end`, as in `trial/counter-lua/counter.lua`, which runs here unchanged. It answers at `W NAME word [ARG...]` and at `W/NAME word [ARG...]`. `dir` is `W/NAME`, for its files.

- A word gets its arguments as strings; what it prints and then what it returns is the output; `error("text", 0)` is exit 1.
- `looks = "get ls"`: these words only look. They run at once, also while another word of the object waits. All other words of one object run one after another.
- `input = "put"`: these words get the call's stdin, by `io.read("*a")`.
- `args = "add put"`: these words take arguments. Any other word with an argument is exit 2.
- A word that would wait for itself (through any chain of objects in this world) fails with a sentence.

## What is kept

These two choices stand in one place each, [lua-world-1225](../../../../thinking/2026-12/25/lua-world-1225/README.md) asks about them:

1. **What must last is a file on disk** (`runs.lua`, top). The start of a run, each question, each id, each answer and the end are written before anybody is told. Written to the file system, not forced to the disk: a crash of the world loses nothing, a power cut can.
2. **A value is changed by asking the world** (`world.lua`, `set_value`). `set` names the version it is based on (0: there is none yet); any other version is refused, exit 1, nothing changed. The file is `W/world/values/KEY`: the version on the first line, then the value.

Of ended runs the last 100 are kept.

## After a stop or a crash

A program is code in the middle of a line; that cannot be carried on. So the world never carries on and never starts again by itself:

- A run that had not ended is `interrupted`. `status` says for whom it waited, with the message's id, and the command that fetches that answer from the agent (`agent listen <id>`). Answers that had come are in `world log RUN`.
- Nothing is asked again unless you start the program again.
- A question to an agent is sent as `agent say`, so its id is on disk before the wait begins. A question to a model has no id: its answer is lost when the world dies.
- It is sent with `--queue`: many programs may ask one agent at once, and without it the agent takes them into one round and gives all of them the same mixed answer.
- A word of an object keeps no record. Its caller is still there and gets a reply cut short (125).

`world stop RUN` and `ctl stop` do the same: the run ends, a question already with an agent stays there, and the text says so.

## Limits

One faulty program is ended, the others go on. Each limit is a default, changed by an env variable at `kernel exec --env`.

| Limit | Default | Variable |
|---|---|---|
| computing without a wait, CPU seconds | 1 | `AOS_WORLD_CPU` |
| Lua memory of the whole world, MB; the run that holds most is ended | 64 | `AOS_WORLD_MEM` |
| runs at the same time | 200 | `AOS_WORLD_RUNS` |
| requests out at the same time | 500 | `AOS_WORLD_WAITS` |
| output of one run, MB | 1 | `AOS_WORLD_OUT` |
| questions of one run | 50 | `aos.max_calls` in the program |

While a program computes, nobody else is answered. Not caught: one long call into C, for example `string.find` with a bad pattern over a long text. It blocks the world; after 20 CPU seconds more than the limit the whole world ends itself (signal 27), because one that hangs cannot even say so. All its runs are then `interrupted`. Started with `kernel exec --end-behavior on-failure`, the kernel brings it back.
