This file contains main of the base spec: objects, domains, interfaces, `.aosm`, a domain's meta, aoslua, and the seven base operations; metatables, exec, and `AOS_HOME` are in main-metatable.md.

# base: main

← [base](readme.md)

9P is the file protocol of Plan 9. Below, X is an object, usually a folder; `X/<name>` is a name under it.

## Objects and domains

### The file system and objects

aos works with the file system. The basic concepts are:

- unix path: an ordinary path in the file system of the machine, spelled the way that system spells paths. It is called "unix path" on every system; the spelling on each system is in details.
- object: a target a unix path can point to, either a file or a folder.
- read, write, exec: the common functions of an object; they may be left unimplemented.
  - write: write a string of bytes into the object; no address can be given.
  - read: read a string of bytes out of the object.
  - exec: start a process, give it an environment and arguments, and let the object run.

### What a domain is

A domain is a named set of rules. Its name is the domain name; its rules are written in its own spec. A domain can be split into more domains, called subdomains. A subdomain is also a domain, and the rules of this spec apply to it too.

### Objects have domains

When an object does what a domain's spec says, it has that domain. One object can have several at once. Compare Godot: the object is like a node, and its domains are like the child nodes it carries, for example CharacterBody2D carrying CollisionShape2D, Sprite2D, and AnimationPlayer, each handling one part. A subdomain is a child node carried by a child node. The child items under an object (subfolders, files) can also be described by domains, or as aspects, just as each child node handles one part. For example, things for a domain of folder X often go in the subfolder of the same name, `X/<domain name>/`.

The difference: in Godot, adding a child node gives that ability and removing it takes the ability away. In aos, whether an object has a domain depends on what the object can actually do, not on whether that subfolder exists or where it is recorded as having the domain. A subfolder's presence does not mean the object has that domain, and an object without the subfolder may still have it. What is written is only a record. How the record is written is up to the object; nobody checks whether it matches reality. Whether to trust it is up to whoever reads it, and each side bears its own risk. A later spec will cover this.

### Interface

An interface is the decl files, the spec pages and the program of one spec folder, kept together in the spec tree (see [decl.md](decl.md)). Its name is its address, the path of that folder: `aos-spec/<path>`.

An object fits an interface when every required require and every executable check of it passes on the object and no decl file is bad (see "A spec folder" in [decl.md](decl.md)). The check runs only when someone asks; whoever relies on a fit bears the risk, as with any record (see "Objects have domains"). A new meaning is a new interface at a new address; adding to a text is covered in "An address without a version".

#### Inheriting

An interface inherits another when it keeps every rule of the other, checked or prose only, so whatever fits it also fits the other. It requires the other one whole, then adds. What it adds binds the object, never the caller: everything a caller of the other one could do still works. An interface that drops or loosens a rule, or accepts less from a caller, does not inherit.

#### An address without a version

An address without a version names the text now in that folder; it does not point at the newest version. Before the official release of aos, new required requires and checks may be added there directly, with no new address, as long as the old text's rules all stay (see "Inheriting"). Callers are not affected. An object that fitted before may stop fitting until it does what was added; a check then says so, and no object is exempt.

#### An address with a version

An address that carries a version writes it `<name>-x.y.z` on the folder's name, for example `aos-spec/agent/timer-1.0.0`. A version that inherits the one before it raises `y`; one that does not raises `x`; one that changes only wording, and no rule, raises `z`.

#### A variant

A variant is one version plus something of its own. It is written `<name>-x.y.z-<word>`, for example `aos-spec/agent/timer-1.2.0-cron`, and it inherits `<name>-x.y.z`. The word is only a name. It does not mark a pre-release, as the same spelling does in Semantic Versioning: `timer-1.2.0-cron` is not an early `timer-1.2.0`, and neither it nor another variant comes before or after it.

## .aosm and meta

### .aosm is the reserved name

`X/.aosm` under object X is the only reserved name.

- Every process that walks everything underneath skips `.aosm`.
- To describe the object `.aosm` itself, use `.aosmi`; one level further, `.aosmii`; and so on.

### Running a folder

To run folder X, `X/.exec` is the suggested entry. `X/.exec` is the metatable for X's exec (see "File names and lookup" in [main-metatable.md](main-metatable.md)).

### Read .aosm first

When folder X has `X/.aosm`, read it first. It is a JSON object used only to point the way: it points names that have a special use in the folder (for example `.exec`) to other paths, or replaces those names.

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
