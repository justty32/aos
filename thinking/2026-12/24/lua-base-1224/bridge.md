Thinker B of lua-base-1224: how a file world and a code world coexist (both directions, the common divisor, the unit of source, isolation, analogies).

# bridge: can the file world and the code world live together

## 1. Conclusion

1. Yes. The meeting point is already in the spec: one request = (endpoint name, argv, stdin bytes) -> (output frames, exit code). The base spec already calls itself "aoslua" (objects, seven operations, metatables): the file tree is one implementation of an object model.
2. Cheap: a Lua/Python runtime that listens on `.sock` files and answers request frames is a legal aos object today; no FUSE, no spec change. And in code, an old folder is a proxy object whose methods are `aos req` (10 lines).
3. The trap: the runtime as the base with FUSE as the only door. Every `ls` then needs a healthy runtime, and rename, partial write, inotify, mmap, permissions each need an invented meaning. Keep FUSE a read-only window for people, as now.
4. "A folder you can exec" and "a module you can load" are one folder seen two ways (`.exec` beside `init.lua` / `__main__.py`), if the truth stays on disk and the heap is only a cache; then restart and version swap work as today.
5. An untrusted agent's code stays out of the shared process. Lua can fence trusted-but-clumsy code (own `lua_State`, step and memory limits); Python cannot fence at all. bwrap per process stays the real wall.

## 2. Pictures

**P1. The narrow waist (the greatest common divisor)**
```
 shell   agent(LLM CLI)   Lua code   MCP tool   FUSE window
     \        |              |          |          /
      +------ request: name + argv + stdin --------+
      +------ reply: o/e frames + exit code -------+
     /              |                  \
 folder+process   object in a runtime   another machine (peer)
```
many callers, many backings; only the thin middle is standardised.

**P2. Shape (i): files stay the base, hot spots move behind sockets**
```
 root/                         one runtime process
  kernel/.sock  ------------>  [ kernel obj ]
  mail/.sock    ------------>  [ mail obj   ]  call each other
  timer/.sock   ------------>  [ timer obj  ]  as functions
  agent-x/.sock --> own process (bwrap), as today
  */state.json  <-- runtime writes; ls/cat/grep still work
```
one event loop, N sockets; outside nothing changed. Reachable in small steps.

**P3. Shape (ii): runtime is the base, the mount is the window**
```
 ls mnt/x -> Linux -> /dev/fuse -> runtime (busy or hung)
                                      |
 shell hangs <-------- no answer -----+   cat, grep too
```
the tools you would debug with go through the thing that broke.

**P4. Shape (iii): one description, each object picks its backing**
```
 interface (decl + a schema per verb)
        |                |                  |
  [folder+process]  [table in runtime]  [remote peer]
     caller sends the same request to all three
```
(i) plus one rule: what fits the interface is the object (decl fit, already in the spec).

**P5. One folder, two ways in**
```
 X/ .exec        aos exec X    -> new process, serves X/.sock
    init.lua     require "X"   -> a table in my process, no socket
    state/*.json the truth, read by both
```
process or in-process is chosen at start, not written in the source.

**P6. The wall ladder, weak to strong**
```
 same Lua state, cut-down env < own lua_State + limits < WASM
   < own process < process + bwrap (today) < VM
 Python in-process: not on the ladder
 untrusted agent code: process + bwrap or stronger
```

## 3. Examples

**E1. Old proc used from new code (file world as object)**
Today: `aos req P agent say good morning`
```lua
local function obj(path)              -- any aos folder becomes an object
  return setmetatable({}, {__index = function(_, verb)
    return function(args, stdin)      -- returns stdout, stderr, exit code
      return aos.req(path, verb, args, stdin)
    end
  end})
end
local P = obj("/path/to/P")
local out, err, code = P.agent({"say", "good", "morning"})
```
(`aos.req` speaks the `.sock` frames. Python: `__getattr__`.)

**E2. New object served to the old world (code world as files)**
```lua
local counter = { n = 0 }
function counter.help() return "inc [--by N]\n", 0 end
function counter.inc(a) counter.n = counter.n + (tonumber(a.by) or 1)
  save("counter/state.json", counter); return "", 0 end
runtime.serve("root/counter/.sock", counter)  -- one more listener, same loop
```
Callers, unchanged: `aos req root/counter inc --by 2`, `cat root/counter/state.json`.

**E3. The folder is the module (`X/.exec`)**
```sh
#!/bin/sh
exec lua "$(dirname "$0")/init.lua" "$@"      # Python: exec python3 "$(dirname "$0")"
```
`init.lua` returns the object table: run as main it serves its own `.sock`; `require`d by a runtime it is hosted with no process. Python: `python3 X/` runs `X/__main__.py`, `import X` loads `X/__init__.py`.

Restart and swap: the file world kills one process, which re-reads its files. A runtime can reload one module, but old closures and half-updated tables linger; the clean swap restarts the runtime and every object in it (Erlang swaps live only with explicit state migration).

**E4. What a FUSE view would have to mean**
```
cat mnt/counter/n        read  -> render counter.n as text at that instant
echo 2 > mnt/counter/ctl write -> the request "inc --by 2"; error only at close
cat a; cat b             two instants: no snapshot across files
mv, vim (temp+rename), tail -f, sqlite, git   no honest meaning
```

## 4. Candidates for the common divisor, judged

| Candidate | Verdict |
|---|---|
| 9P | Closest: name tree + fixed verbs (the spec took six). Open verbs need `ctl` files; aos chose argv |
| /proc, sysfs | Text drawn from live structures at read time. Good for looking, poor for commands |
| FUSE | A transport, not an interface. Fine as a window |
| D-Bus | Object path + interface + typed method: right shape, too heavy (daemon, types, no `cat`) |
| LSP / MCP JSON-RPC | Method + JSON params + schema: the LLM's native tongue; no name tree, no byte stream |
| Erlang ports | An OS process dressed as a native one: the proxy direction (E1) is old and sound |
| COM | "Ask the object which interfaces it has" = decl fit; avoid its binary ABI |

**Pick:** the request as it is today (name in a tree, argv, stdin bytes -> frames, exit code; `help` mandatory), with the six 9P operations as well-known verbs every backing answers, so a file window can be generated mechanically. A JSON Schema per verb is a description kept in the interface folder, never a requirement of the wire.

## 5. Analogies

- Plan 9 vs Smalltalk: both are "a name plus a message". Plan 9 kept talking to the world; the Smalltalk image became an island.
- Houses vs open-plan office: a fire stays in one house; in the office you just speak, but one alarm empties the floor.
- `/proc`: no process is stored as files; the kernel draws it when asked. A file view is a drawing; keep it read-only.
- git: the object store is the truth, the working tree a checkout. Two views are fine if exactly one is the truth.
- Neovim: Lua plugins inside, remote plugins over RPC, one API. Shape (iii) exists and works.
- Redis + Lua: still a socket server; Lua only where a step must be dense and atomic. Shape (i).
- Game engine + script VM (Godot, cited in the spec): scripts are trusted; untrusted mods are where engines got hurt.
- Browser: years of in-process fences, then one process per site. For untrusted code even the richest teams chose processes.
- Unix `#!`: the kernel never asks the language. `.exec` is the folder's `#!`; the contract is already language-free.

## 6. Uncertain; needs an experiment

- Is speed a real pain? One `aos req` round trip (Python start + socket; my guess tens of ms) vs an in-runtime call (microseconds); but agents wait seconds on the LLM. Move nothing until measured.
- The wire carries no target name (the socket is the target): a runtime hosting N objects needs N listening sockets (cheap) or a wire change.
- Plain Lua has no sockets (needs luv or C glue); Python has asyncio built in.
- Lua limits: step hooks do not interrupt a long C call (a bad string pattern); memory caps need a C allocator. Good for accidents, not attackers. Python subinterpreters split the GIL, not trust.
- FUSE, all unsure: per-operation cost on WSL2; whether inotify sees changes made inside the server (I think not); binding the mount into a bwrap namespace.

## 7. Decisions only the user can make

1. Where is the truth?
   - [ ] Files on disk; the heap is a cache (my pick: `cat`, git, backup stay as today)
   - [ ] The live heap; files are a drawn view (densest, loses the above)
   - [ ] Per object, declared in its folder
2. May an agent's own code run inside the shared runtime?
   - [ ] Never: own process + bwrap, as today (my pick)
   - [ ] Small hooks only, in a fenced Lua state, the owner's own risk
   - [ ] Yes, through WASM only
3. What is the mount allowed to be?
   - [ ] Read-only window for people, as now (my pick)
   - [ ] Plus `ctl` writes that turn into requests
   - [ ] A full read-write file system that agents work through
