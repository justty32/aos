This file is the main part of the namespace spec: namespace and list (what it is, shutting in, the list), components (`fs`, `net`, `ps`, `mem` and `cpu`, `env`), rules (merging, only narrower, not started when it cannot be done, a proc shut in is still a proc, the record).

# ns: main

← [ns](readme.md)

proc, what starts it, target, `ctl stop`, `state`, how absolute paths are recognized: see aos-spec/proc. Endpoint, sock, request: see aos-spec/base/req. Run (exec), `AOS_HOME`: see aos-spec/base. Below, X is a proc's endpoint.

## Namespace and list

### What a namespace is

A proc's namespace is the world it can see and use: which paths are there, which can be written, whether the network can be reached, whether other processes can be seen, how much memory and CPU it may use, and which environment variables it gets.

A proc that is not shut in has the same namespace as what starts it.

### Shutting in

When what starts it starts the target, it can shut the target in by a list. The target and everything it runs inside have only what the list gives.

- It is set at the moment of start and does not change while running. To change it, change the list and start again.
- On a start after a stop, it is shut in again by the list as it is then.
- A proc shut in cannot change its own namespace.
- Whether it is shut in, and where the list comes from, is written by the spec of what starts it.
- What is not a proc can be shut in too: whoever runs (exec) a program can shut it in by the same kind of list.

### The list

The list is a JSON object. Each key is a component that controls one thing; a key not written controls nothing, and that thing stays the same as for what starts it. So components combine freely.

| Key | What it controls |
|---|---|
| `"fs"` | Which paths can be seen, and which can be written |
| `"net"` | Whether the network can be reached |
| `"ps"` | Whether other processes can be seen |
| `"mem"`, `"cpu"` | The most memory and CPU it may use |
| `"env"` | Which environment variables are passed down |

Example: it sees only `/data/ref` (read only) and `/data/out` (writable), cannot reach the network, and may use at most 2 GiB of memory.

```
{"fs": {"ro": ["/data/ref"], "rw": ["/data/out"]}, "net": "off", "mem": "2G"}
```

## Components

### fs: which paths can be seen

`"fs"` is an object; none of its four keys is required:

| Key | Value | Meaning |
|---|---|---|
| `"rest"` | `"hidden"`, `"ro"`, `"open"` | What happens to paths not listed: not seen, read only, as outside. Not written means `"hidden"` |
| `"ro"` | A list of paths | Seen, read only |
| `"rw"` | A list of paths | Seen, writable |
| `"hide"` | A list of paths | Not seen |

- A path covers everything under it. What is listed again below follows the entry below: under a `ro` `/data`, `/data/out` can be listed as `rw`.
- `hide` is strongest: under a hidden path, listing something again does not open it. Example: with `"hide": ["home"]`, `"rw": ["/home/u/work"]` does not open `/home/u/work`; the same holds when both name the same path. To give that folder, do not hide what contains it.
- A path is an absolute path, or the name of a place: `sys` (the system's programs and libraries), `home` (the home folder).
- Not seen means it cannot be opened or listed. Its name may still show, as an entry that is empty or cannot be opened.
- A write to a place that cannot be written fails at once. Nothing is kept aside for it, and nobody is asked.

### What fs always gives

When `"fs"` is written, these are there without being listed:

- Its own endpoint X: writable.
- Its cwd: writable.
- A temp folder of its own: empty at every start.
- What it needs to run, read only: the target and its source folder, `$AOS_HOME`, `sys`.

`hide` cannot hide these: when a hidden path contains them, they are still there.

### Paths do not change

Shutting in changes no path: what can be seen has the same path inside as outside. A path obtained inside points to the same thing outside, and the other way round.

The exception is its own temp folder: the path where the system usually keeps temp files points, inside, to its own.

### net: network

`"net": "off"`: the network cannot be reached.

Requests to a sock it can see still work.

### ps: processes

`"ps": "own"`: it can see and touch only its own tree of processes, that is, the target and what the target starts inside.

### mem and cpu: usage limits

- `"mem"`: the most memory the whole tree of processes may use together. Example: `"2G"`.
- `"cpu"`: the most CPU the whole tree of processes may use together, counted in CPUs. Examples: `2`, `0.5`.

Past `mem`, the system gives no more, or kills it. At the `cpu` limit it only gets slower; it is not killed.

### env: environment variables

`"env"` is a list of names: of the env of what starts it, only the variables listed are passed down. Example: `["PATH", "HOME", "LANG"]`.

- What is not listed is not passed; the target does not get it.
- What the one that starts it gives this proc in addition is still given, without being listed.
- `[]`: none is passed.

## Rules

### Merging

Several lists can be merged into one to shut a proc in. What is given adds up; of the limits, the stricter one is taken:

| Key | How it is merged |
|---|---|
| `ro`, `rw`, `hide` of `fs` | Each adds up |
| `rest` of `fs` | The stricter one: `hidden` is strictest, `open` is loosest |
| `net`, `ps` | Counts if one list writes it |
| `mem`, `cpu` | The smaller one |
| `env` | The names add up |

If one list writes `fs` or `env` and another does not, the one that writes it is used. The merged list is then read per "fs: which paths can be seen".

### Only narrower

When a proc shut in starts something or shuts something in, it can give only what it has itself:

- A path it cannot see cannot be given; a path it can only read cannot be given as writable.
- If it cannot reach the network, that cannot be turned back on.
- `mem` and `cpu` are counted per level: each limit covers the tree of processes it was set on. This spec does not promise that an outer limit also covers what is shut in again inside with a `mem` or `cpu` of its own.

So for a boundary on paths and the network that no list written inside can loosen, shut in the one that starts things.

### Not started when it cannot be done

If one thing on the list cannot be done, the proc is not started:

- The list cannot be read, is written wrong, or has an unknown key or value.
- A path listed in `ro` or `rw` does not exist.
- This machine cannot do a component that is written.

Return a non-zero exit code and explain in English on stdout which key of which list, and why. Never quietly leave one thing out.

### A proc shut in is still a proc

Shut in or not, it follows aos-spec/proc:

- It still answers `ctl stop` and writes `X/state`.
- Its entry points (`.sock` and the like) are still under X, and those outside still send it requests.
- What starts it can still kill it, together with the whole tree it started inside.
- When the target ends, the processes still left inside are killed with it.

### The record is at X/ns/list.json

Before every start, what starts it writes the list actually used this time (the merged one) to `X/ns/list.json`. Inside, it can only be read, not changed.

- For a start that is not shut in, the old `X/ns/list.json` is removed before the start.
- This is a record: how it is really shut in is what the one that starts it did.
- Everything of ns goes under `X/ns/`. ns accepts no requests.
