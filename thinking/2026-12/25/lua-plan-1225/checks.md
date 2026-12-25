This file checks the plan against the specs and the wf rules (contradicts, needs a new sentence, fine), and lists the open holes and the names still to choose.

# Checks and holes

Paths are under `proto9/spec/` unless they say otherwise. Quotes are exact. "Decide" = what would have to be settled; nothing is settled here.

## Contradicts

| What in the plan | Where | Quote | Decide |
|---|---|---|---|
| P1b, the folded timer | `agent/timer/main.md`, "When the agent is gone" | "timer makes no more calls and nothing of it remains running" | a guard while a target runs, or loosen the rule. P1a avoids it |
| Q2, truth in the heap | `proc/main.md`, "state" | "`X/state` is a readable file. Read it directly" | that sentence, or a mount under each object |
| Q3, Lua as the base (way C) | `base/main.md`, "aoslua" | "It is not a Lua interpreter; no language needs to be installed." | the sentence, if way C is ever chosen. L0-L4 beside aos do not touch it |
| Q4, commands written into `ctl` | `base/main.md`, "Nothing else is an operation" | "it does not turn into writing to that object and then reading it" | a new kind of write; and the file name, since `ctl` belongs to proc |
| Q5, last writer wins | `claim/write.md`, "Write mode" | "is `owner`, `compare`, or `merge`" | a fourth mode |

Two contradictions of the design are already taken out in [interface.md](interface.md): one folder with `.exec` and `.sock` (`base/req/main.md`, "No falling back between run and request": "`aos call` chooses neither and reports an error asking which one"), and many `.theirs` files (`proc/main.md`: "Its files should not keep growing the longer it runs while nothing cleans them up").

## Needs a new sentence

| What | Where | Quote today | Decide |
|---|---|---|---|
| Lua code | `impl/readme.md` | "py and cpp are subdomains with their own main" | a page for Lua before L1: which Lua (LuaJIT is 5.1), whether FFI is allowed, file names, how to check. L0 can go without |
| Sockets and JSON by hand | `impl/main.md`, "Standard library first" | "Before writing substantial code, look for an existing open-source library." | nobody looked yet. L0 starts with that; a library means an install on both machines |
| A hosted object as a proc | `proc/main.md`, first lines | "A proc is a runtime instance." | may several procs share one process? I found no sentence for or against |
| Its log | `proc/log.md`, "Where the content comes from" | "only stdout and stderr from this proc's long-running process" | a hosted object has no log and `X log` names the host's. This passes the check |
| Its cleanup | `proc/main-detail.md`, "state" | "is cleaned up by what starts it" | say that the host is "what starts it" |
| A value taking `inc` and `set --if-version` | `claim/write.md`, "Write mode" | "One variable has one mode." | is a request with a version `owner` or `compare`? |
| Which words only look | `base/main-metatable.md`, "Looking operations stay light" | "A suggestion, not a hard rule" | hole H2: where an object says it. `get`, `ls`, `status`, `help` could count by default |
| P1a | `agent/timer/impl.md`, "timer when agent stops and starts" | "then sends `started`, then starts the timer proc" | one sentence in a file that binds nobody |
| Lua in the tool folder | `proto9/tool/README.md`, first line | 「只用 Python 標準庫（lua lib 除外）」 | widen the exception |
| A new tool folder | `proto9/install/install` | `tool_not_installed="blueprint docs llm lualib quotes speccheck"` | add the name, else the installer ends with 3 |
| A host or world inside the install, later | `impl/main.md`, "One folder per program" | "the code for the spec `spec/<path>` lives in `lib/<the same path>`" | a spec page first. Not before T3 or L3 has a real user |
| A light agent (L4) | `base/main.md`, "Inheriting" | "It requires the other one whole, then adds." | another interface name; it must not claim `aos-spec/agent` |

## Fine

- **A hosted object with its own folder is an object:** "a target a unix path can point to, either a file or a folder" (`base/main.md`). One without a folder is a level of its host: "A name within a domain can also be a level if its spec says so." (`base/call.md`)
- **Timer freedom:** "Whether it runs in a proc of its own is up to the implementation." (`agent/timer/main.md`) Both P1 ways may use it.
- **The domain word:** "Name a domain with the word after the object" (`base/call.md`). Values in `X/counter/` follow "Other domains' things should go under `X/<domain>/`." (`base/req/top.md`)
- **Hosted Python code never exits:** "Request handlers never call `sys.exit` or allow libraries to do so." (`impl/py/main.md`)
- **Write by rename:** "Replace, do not overwrite in place" (`impl/main.md`).
- **Install:** nothing goes into `$AOS_HOME`, so "Programs do not write into it" and the `aos-` names of `bin/` are not touched. No compile step is needed; the C client would need one.
- **wf rules:** code under 900 lines and 24 KB; English output; names and places are defaults that can be changed, not constants (`wf/workflows/common/conventions/01-程式碼慣例.md`, 12-23), so W's name, the llm kernel's path and the model are options. New work and names he sees are asked first (`wf/workflows/common/user.md`).

## Holes in the design, not patched

- **H1. The path changes with the backing.** A script folder is called at its source, a live object at its instance. "A caller need not know" holds for words, not for the address. Callers could hold a link; not tested.
- **H2. The contract cannot say which words only look.** Without it an object waiting on `llm()` is deaf, or a second call sees half a change.
- **H3. After a hard end of the host, hosted `state` files still say `running`** and old `.sock` files stay until the host starts again. The kernel cleans only the host's own. Also open: does an object that was unloaded stay unloaded after a restart?
- **H4. Two objects that ask each other wait for ever.** Only a time limit on every wait ends it.
- **H5. The host has no user.** No crowd of small objects exists. T3 proves a thing nobody asked for yet, except through his order of 12-24.

## Not checked

LuaJIT on the company machine; a stopped or hosted object seen through the mount; a hosted object under `kernel rename`; the four timer tests against P1a or P1b; ns boxes with a folded timer; a person editing at human speed.

## Names he would see, all open

The tool folder; the example's name (`counter`) and its words; `--if-version`; `.theirs`; the host and its load and unload words; the world and its proc id (W here); `llm()`, `agent()`, `open`, `read`, `write` in Lua; the library file (`aos.lua` and `require "aos"` already belong to `tool/lualib`).
