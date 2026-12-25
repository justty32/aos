This file is the main block of the namespace spec: the namespace, list, components, merging, nested restrictions, startup failures, proc behavior, and record.

# ns: main

← [ns](readme.md)

proc, what starts it, target, `ctl stop`, `state`, how absolute paths are recognized: see aos-spec/proc. Endpoint, sock, request: see aos-spec/base/req. Run (exec), `AOS_HOME`: see aos-spec/base. Below, X is a proc's endpoint.

## Namespace and list

### What a namespace is

A proc's namespace defines what it can see and use: paths, write access, network access, other processes, memory and CPU, and environment variables.

A proc not shut in has the same namespace as what starts it, apart from usage limits set on it.

### Shutting in

What starts the target can give it a list. A list shuts the proc in: the target and everything it runs inside get only what the list gives.

A list whose merged keys are only `mem` and/or `cpu` limits use and shuts nothing in. Except for that cap, the proc is like one not shut in: env, paths, network, programs run from outside, mail, `ls -j`. Its record is still written. Every other list shuts in, `{}` too, also when merged with such a list.

- Apply the list at start; it stays unchanged while running. To change it, edit the list and restart.
- After a stop, apply the current list again.
- A proc shut in cannot change its own namespace.
- The spec of what starts it states whether to shut it in and where the list comes from.
- Non-procs can also be shut in: whoever runs a program (exec) can use the same kind of list.

### The list

The list is a JSON object. Each key controls one component. Absent keys leave that component as it is for what starts it, so components combine freely.

| Key | What it controls |
|---|---|
| `"fs"` | Visible and writable paths |
| `"net"` | Network access |
| `"ps"` | Visibility of other processes |
| `"ipc"` | Shared memory outside files |
| `"mem"`, `"cpu"` | Maximum memory and CPU usage |
| `"env"` | Environment variables passed down |
| `"shell"` | What a command of the agent's shell tool gets besides files |

Example: see only `/data/ref` (read only) and `/data/out` (writable), with no network and at most 2 GiB of memory.

```
{"fs": {"ro": ["/data/ref"], "rw": ["/data/out"]}, "net": "off", "mem": "2G"}
```

## Components

### fs: which paths can be seen

`"fs"` is an object with four optional keys:

| Key | Value | Meaning |
|---|---|---|
| `"rest"` | `"hidden"`, `"ro"`, `"open"` | Unlisted paths: hidden, read only, or as outside. Defaults to `"hidden"` |
| `"ro"` | A list of paths | Visible, read only |
| `"rw"` | A list of paths | Visible, writable |
| `"hide"` | A list of paths | Hidden |

- A path covers all its contents. A separately listed child follows its own entry: `/data/out` may be `rw` under `ro` `/data`.
- Within one list file the deepest entry wins, and `hide` wins a tie: `{"hide": ["home"], "rw": ["home/work"]}` gives that one folder of the hidden home folder.
- A `hide` in one file beats the `ro` and `rw` entries at or under it in every other file. A hide that must hold against what others add goes in a file of its own.
- Use an absolute path or place name: `sys` (system programs and libraries), `home` (home folder), `home/<rest>` (a path in the home folder).
- Hidden paths cannot be opened or listed. Their names may still appear as empty or inaccessible entries.
- Writes to unwritable paths fail immediately. Do not stage them or ask a person.

### What fs always gives

With `"fs"` present, give these without listing them:

- Its own endpoint X: writable.
- Its cwd: writable, unless a list names exactly it in `ro` and none in `rw`. If it is or holds the kernel that starts it, without that ("A working folder is no way round the list" in kernel).
- Its own temp folder: empty at each start.
- Runtime requirements, read only: the target, its source folder, `$AOS_HOME`, and `sys`.

`hide` cannot hide these, even through a hidden parent path, except the cwd when named itself: an empty folder.

### Paths do not change

Shutting in does not change visible paths. A path points to the same thing inside and outside.

Except the usual temp path: inside, it is the private temp folder.

### net: network

`"net": "off"`: no network access.

Requests to visible socks still work.

### ps: processes

`"ps": "own"`: see and access only its own process tree: the target and what it starts inside.

### ipc: shared memory outside files

`"ipc": "own"`: no memory or keyring shared outside. `"shared"`: as what starts it. Not written: `"own"` with `rest` `"hidden"`, else `"shared"`.

### mem and cpu: usage limits

- `"mem"`: maximum memory for the whole process tree. Example: `"2G"`.
- `"cpu"`: maximum CPU for the whole process tree, in CPUs. Examples: `2`, `0.5`.

Past `mem`, the system refuses more memory or kills it. At the `cpu` limit, it slows down but is not killed.

### env: environment variables

`"env"` lists names to pass from the env of what starts it. Example: `["PATH", "HOME", "LANG"]`.

- Do not pass unlisted variables to the target.
- Still pass extra variables supplied for just this proc.
- `[]`: pass none.
- For a proc shut in, without `env` in any list, pass only the default names in main-detail (same heading), not the whole env.

### shell: the shell tool

`{"net": "on", "sock": ["/x/.sock"]}`: a command run by the shell tool of an agent shut in gets the files its list names, but the network and socks only when named here.

## Rules

### Merging

Merge lists by combining access and taking stricter limits:

| Key | How it is merged |
|---|---|
| `ro`, `rw`, `hide` of `fs` | Combine each list, without the `ro` and `rw` entries another file's `hide` beats |
| `rest` of `fs` | Take the stricter value: `hidden` is strictest, `open` loosest |
| `net`, `ps` | Apply if present in any list |
| `ipc` | `"own"` if any list says or defaults to so |
| `mem`, `cpu` | Take the smaller value |
| `env` | Combine names |
| `shell` | Combine `sock`; `net` is `"off"` if any list says so, or has top-level `net` |

If only one list has `fs` or `env`, use it. Interpret the merged list per "fs: which paths can be seen".

### Only narrower

A proc shut in can give things it starts or shuts in only access it has itself:

- It cannot give invisible paths or write access to read-only paths.
- It cannot restore network access it lacks.
- `mem` and `cpu` apply per level, to the process tree they were set on. This spec does not guarantee that an outer limit covers an inner namespace with its own `mem` or `cpu`.

To set path and network boundaries that no inside list can loosen, shut in what starts things.

### Not started when it cannot be done

Do not start the proc if any part of the list cannot be applied:

- The list is unreadable, invalid, or has unknown keys or values.
- A path in `ro` or `rw` is absent.
- This machine cannot support a listed component.

Return a non-zero exit code; say in English on stdout which key of which list failed and why. Never leave part of it out silently.

### A proc shut in is still a proc

Shut in or not, follow aos-spec/proc:

- Answer `ctl stop` and write `X/state`.
- Keep entry points (`.sock` and the like) under X so callers outside can send requests.
- What starts it can kill it and its entire process tree inside.
- When the target ends, kill remaining processes inside.

### The record is at X/ns/list.json

At each start with a list, what starts it writes the actual merged list to `X/ns/list.json`. A proc shut in can only read it.

- A caller outside also looks at it to know that X, or an instance above it, is shut in: the record is there and is not a list that only limits use. A record that cannot be read counts as shut in (see "Words that need the caller's side" in aos-spec/base).
- A start that shuts nothing in replaces the old record, or without a list removes it, only once the target runs: a refused start leaves the proc counted as shut in.
- From then on, what it wrote while shut in runs from outside like any proc's programs.
- This is a record; actual restrictions are those applied by what starts it.
- Keep all ns files under `X/ns/`. ns accepts no requests.
