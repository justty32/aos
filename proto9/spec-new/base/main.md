This file contains main of the base spec: objects, domains, interfaces, `.aosm`, a domain's meta, aoslua, the seven base operations and metatables, and `AOS_HOME`.

# base: main

← [base](readme.md)

9P is the file protocol of Plan 9. Below, X is an object, usually a folder; `X/<name>` is a name under it.

## Objects and domains

### The file system and objects

aos works with the file system. The basic concepts are:

- unix path: an ordinary unix path.
- object: a target a unix path can point to, either a file or a folder.
- `d` / `-`: marks whether an object is a folder or a file.
- read, write, exec: the common functions of an object; they may be left unimplemented.
  - write: write a string of bytes into the object; no address can be given.
  - read: read a string of bytes out of the object.
  - exec: start a process, give it an environment and arguments, and let the object run.

### What a domain is

A domain is a named set of rules. Its name is the domain name; its rules are written in its own spec. A domain can be split into more domains, called subdomains. A subdomain is also a domain, and the rules of this spec apply to it too.

### Objects have domains

When an object does what a domain's spec says, it has that domain. One object can have several at once. Compare Godot: the object is like a node, and its domains are like child nodes under it, for example CharacterBody2D with CollisionShape2D, Sprite2D, and AnimationPlayer under it, each handling one part. A subdomain is a child node under a child node. The child items under an object (subfolders, files) can also be described by domains, or as aspects, just as each child node handles one part. For example, things for a domain of folder X often go in the subfolder of the same name, `X/<domain name>/`.

The difference: in Godot, adding a child node gives that ability and removing it takes the ability away. In aos, whether an object has a domain depends on what the object can actually do, not on whether that subfolder exists or where it is recorded as having the domain. A subfolder's presence does not mean the object has that domain, and an object without the subfolder may still have it. What is written is only a record.

### Interface

Use one object A to describe what another object B should look like. A and B can be anything.

## .aosm and meta

### .aosm is the reserved name

`X/.aosm` under object X is the only reserved name.

- Every process that walks everything underneath skips `.aosm`.
- To describe the object `.aosm` itself, use `.aosmi`; one level further, `.aosmii`; and so on.
- The `.aosm` series of objects can be used for anything, but do not overuse them.

### Running a folder

To run folder X, `X/.exec` is the suggested entry. How `X/.exec` is used is open: run it, write to it, or read it as a script.

### Read .aosm first

When folder X has `X/.aosm`, read it first. Its format is not fixed yet; it may be JSON. It is used to point names that have a special use in the folder (for example `.exec`) to other paths, or to replace those names.

### A domain's meta

Each domain can have its own meta: an ordinary file (not a reserved name) whose content is a JSON object holding that domain's settings for a folder.

- The domain's spec defines which keys it accepts.
- Settings go in the meta, not in `.aosm`; `.aosm` only points.
- Different folders can each use their own meta or point to the same one.

### The meta key in .aosm

Folder X points to its meta with the `"meta"` key of `X/.aosm`. When the value is an object, each entry points to one meta: `"."` points to X's own meta; a key that is a domain name points to that domain's meta. A string is shorthand for filling in only `"."`: `"meta": "m.json"` is the same as `"meta": {".": "m.json"}`; both are valid.

- Each domain looks only at its own entry.
- It is not passed down: a subfolder that wants it must point to it in its own `.aosm`.
- When nothing points (no `.aosm`, no `"meta"`, `{}`, no `"."` in the object), X's meta is `X/meta.json`. A domain's meta has no default: if nothing points to it, there is none. A domain that wants a default states it in its own spec.

Example: with the `X/.aosm` below, the meta of `a` is `X/a.json`, that of `b` is `/etc/b.json`, and X's is the default `X/meta.json`.

```
{"meta": {"a": "a.json", "b": "/etc/b.json"}}
```

## Base operations

### aoslua

aoslua is a semantic model: objects, the seven base operations, and metatable lookup. It is not a Lua interpreter; no language needs to be installed.

You can follow only part of it. When another spec requires following all of it, something that follows only part must not claim to follow all of it.

### The seven base operations

stat, read, write, create, remove, wstat, exec.

- The names and meanings of the first six are taken from 9P; exec is added by aos.
- read and write work on the whole string; there is no offset.

### Nothing else is an operation

There are only these seven base operations. If exec cannot run, it fails; it does not turn into writing to that object and then reading it.

## metatable and exec

### metatable

A folder can hold a program for an operation; performing that operation runs the program instead. Files have no metatable.

- Which metatable to look for: stat, read, write, exec look for the target folder's own metatable. create, remove, wstat act on a name inside a folder, so they look for the metatable of the folder containing the name, not the name's own. Example: remove `X/a` looks for X's, not `X/a`'s.
- Lookup does not go upward, and metatables are not passed down.

### Default behavior

Without a metatable, each operation does this:

| Operation | Default |
|---|---|
| stat | An ordinary stat |
| read | A file: read its content. A folder: like an ordinary ls, list the names in it |
| write | A file, or a path that does not exist: the string written becomes its content (create it first if it does not exist). A folder: fails. A unix socket: fails |
| create | Make a file or a folder (like touch, mkdir) |
| remove | Like rm |
| wstat | Rename within the same folder, or change permissions (like chmod) |
| exec | An executable file: run it. A folder: report that it cannot be run |

### File names and lookup

Whoever performs these seven operations uses the same lookup rules.

- File name = prefix + operation name. The operation names are those seven; read also accepts `ls`, and within one prefix `ls` is tried before `read`.
- Before looking at prefixes, check whether X's meta (see "The meta key in .aosm") points this name somewhere.
  - `"mapping"` in the meta is a JSON object: each key is a name under X, and its value is that name's actual location. Values are relative to X, not to the folder containing the meta; absolute paths are used as they are.
- The prefixes come from the environment variable `AOS_MTPP`: a list of prefixes separated by `:`, tried in order. The default `.` is always tried once more, last.
- Only when none of these exists is "Default behavior" used.

### Who runs the metatable program

The caller itself runs the metatable program: env, cwd, and permissions are the caller's, and the process it starts counts as part of the caller.

### Recursion guard

While a metatable is running for an object and an operation, performing the same operation on the same object inside it uses "Default behavior" and does not run the metatable again.

### Looking operations stay light

A suggestion, not a hard rule: for operations that "look", such as stat and read, the metatable should be fast, change nothing, and cost nothing. Anything that cannot meet this should not be tied to a "look"; make it a separate, explicit action instead, for example exec.

### A metatable is not a lock

A metatable is the object author's suggestion, not a lock. Programs that do not go through this lookup (for example typing `ls` or `rm` directly) perform ordinary file operations and ignore metatables.

### exec

Whoever runs it decides where stdin, stdout, and stderr go. The exit code is that program's.

The process that starts counts as the runner's, as in "Who runs the metatable program": env, cwd, and permissions are the runner's.

## Where the installed aos is

### AOS_HOME

`AOS_HOME` is an environment variable whose value is the folder where aos is installed.

- The value is an absolute path with no spaces.
- It must be in the environment; programs do not guess it.
- A process that starts gets the runner's env (see "exec"), so every process further down gets it too.
