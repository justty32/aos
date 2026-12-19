This file covers include, split off from the branch "declarations" of the base spec: how a declaration includes others, what an address is and reaches, `at`, what comes in, the same key twice, an include not found, a loop. Details are at the end of the file.

# base: including declarations

← [base](readme.md)

"One declaration", "File or folder", "Declaration keys", "A declaration is only a statement": see [decl.md](decl.md). "Interface": see [main.md](main.md). `$AOS_HOME`, `AOS_IFACE_DEFS` and the installed `iface/`: see aos-spec/base/home. What `aos decl --claims` prints: see the branch [cmd/](cmd/readme.md). Below, X is the declared object; "this declaration" is the one that writes the include.

## Include

`"include"` is an array. Each item is an address, or an object `{"path": <address>, "at": "<words>"}`.

```
{"decl": 1,
 "include": ["aos-spec/proc", {"path": "aos-spec/agent/timer", "at": "agent timer"}],
 "calls": {"req cwd": {"help": "print the folder the agent works in"}}}
```

- A string is an object with only `"path"`. Other keys of the object are ignored.
- Including is claiming: X says it does what each included declaration and its spec say (see "A declaration is only a statement").
- An item written wrong, or `"include"` not an array: that part declares nothing; the rest, and this declaration's own `"calls"`, still count (see details).

## Address

An address is read in this order:

| Starts with | Means |
|---|---|
| `/` | That path, as it is |
| `$AOS_HOME/` | The rest, under the installed home |
| `aos-spec/` | The rest, a path looked up under each folder of `AOS_IFACE_DEFS` in order, then under `$AOS_HOME/iface/`; the first that has it wins |
| Anything else | A path from the folder of the file that writes the include, as C's `#include "…"` |

- The name of an interface is its address (see "Interface" in main.md). Interfaces in the spec tree include each other as `aos-spec/…`, never by a relative path.
- A new meaning goes to a new address. An address need not carry a version; when it does, it is written `<name>-x.y.z` on the folder's name, for example `aos-spec/agent/timer-1.0.0`. A declaration has no field for it.

## What an address reaches

- A folder: the `decl.json` in it.
- A regular file: that file.
- A path passing through a regular file: the words after the file are keys inside its JSON, one object deeper each, for example `common/iface.json/a/b`.

What is reached is read as any declaration: `"decl"` is 1 and `"calls"` an object (see "One declaration"). Its own includes are expanded the same way.

## What comes in

The entries of the included declaration, its own includes expanded. Its `.` entry, `"from"`, `"version"` and `"spec"` do not come in: they are about that declaration, not about X.

### at

`at` mounts an included declaration under words: they go after the first word of each `exec` and `req` key that comes in. Example: `req help` included at `agent timer` comes in as `req agent timer help`.

- Nested `at` join, outer first: B included at `agent`, including C at `mail`, brings C's keys in under `agent mail`.
- Keys of the other six operations come in only through includes without `at`, all the way up: mounted under words, they would be about another place than X.

## The same key twice

- Inside one declaration, the included entries are merged first, in the order of `"include"`. Equal entries count once. Unequal ones give nothing for that key, with one line, unless this declaration's own `"calls"` has the key.
- Then this declaration's own entry is laid over the included one, field by field at the entry's top level: its own fields win, and a field is replaced whole.
- Between the files of one `.decl` folder, each already expanded: equal entries count once; unequal ones leave the key undeclared, with one line.
- Equal means equal as JSON values.
- `aos decl --check` lists each key left undeclared this way as a clash.

## Not found

An include not reached, or reached but not read as a declaration, is unresolved: it declares nothing, and the reader says one English line naming the file that writes it and why. Nothing is run to find it. The rest of this declaration still counts; `aos decl --claims` still lists it, and `aos decl --check` lists it as unresolved.

## A loop

A declaration already being expanded up the chain of includes declares nothing where it is met again, with one line. `aos decl --check` lists it as unresolved. The same declaration reached on two branches is not a loop: it comes in on each, and its equal entries count once.

## Details

### Include

- `"path"` must be a string that is not empty. `"at"` is words written as in a key: one blank between words, none at either end, no control character; an empty `"at"` is written wrong.
- For an item written wrong, or `"include"` not an array, the reader prints one English line on stderr naming the file and why. Such an item is no claim: `aos decl --claims` does not list it.

### Address

- `aos-spec/<path>` is joined to each folder as it is. The first folder where the path reaches a file, or a folder holding `decl.json`, wins. If what is there is not a declaration, the include is unresolved; the next folder is not tried.
- Unresolved: an `aos-spec/` address when `AOS_IFACE_DEFS` and `AOS_HOME` are both unset, or when an item of `AOS_IFACE_DEFS` is not an absolute path; a `$AOS_HOME/` address when `AOS_HOME` is unset.
- A relative address counts from the folder of the file that writes it, also in a file reached through another include.

### The same key twice

- Equal as JSON values: `true` and `1` differ, `1` and `1.0` do not, and the order of an object's keys does not matter.
- An own entry written wrong does not count (see "The fields of one call" in [decl-fields.md](decl-fields.md)): the included entry stands, or, if the includes disagree, the key gives nothing.

### Not found

Unresolved: a path that does not exist, a folder without `decl.json`, a file not read as JSON, a key missing on the way or reached but not an object, `"decl"` not 1, `"calls"` not an object. The line names the file that writes the include, the address as written, and why.

### A loop

The same declaration means the same file, links followed, and the same keys inside it. A declaration that includes itself is a loop.
