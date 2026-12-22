This file contains main of the install layout: what each folder in `$AOS_HOME` holds, what stays out, how to install, paths pointing in as an interface, and finding node interface definitions by name.

# home: main

← [home](readme.md)

The environment variable `AOS_HOME`: see "AOS_HOME" in aos-spec/base; interface: see "Interface" in aos-spec/base.

## What each folder holds

### bin/

`$AOS_HOME/bin/`: commands people type. Every name in it is `aos` or starts with `aos-`.

### bin/ holds only commands

`$AOS_HOME/bin/` holds only commands people type; they can be symbolic links, for example to programs in `lib/`. The programs themselves and libraries go in `lib/`.

### kernel is a command

kernel is a command and goes in `bin/`, as `aos-kernel`. `src/` holds the source folders kernel can start with exec.

### lib/

`$AOS_HOME/lib/`: libraries.

### src/

`$AOS_HOME/src/`: shipped sources (definitions).

### tool/

`$AOS_HOME/tool/`: shipped toolkits, one folder per kit: `tool/<kit>/<tool>`, where each tool is a file or a folder. Each tool matches the tooldef interface.

### The toolkit is called tool

The shipped toolkit is called tool, with no other name.

### spec/

`$AOS_HOME/spec/`: the aos specs, installed as they are: the whole tree of the English master, with the same folders and file names.

- The definition of a node interface is the folder of its spec, wherever that sits in the tree. Example: eca is `spec/agent/eca/`, and kernel is `spec/proc/kernel/`.
- Nothing is moved or renamed when installing.
- `$AOS_HOME/iface` is a symbolic link to `spec/`: the folder's name before 12-22, kept so paths written then still work (see "Paths pointing in are an interface"). New text names `spec/`, not the link.

### Finding node interface definitions by name

To find the definition of node interface `<name>` by name, first look in the folders listed in `AOS_SPEC_DEFS`, in order, then in `$AOS_HOME/spec/` (see "spec/"). The first one found counts.

In each of them, look through the whole tree, not only the first level: the definition is the folder named `<name>`. Example: `eca` gives `agent/eca/`.

A name that several folders of one tree carry is not chosen among: the lookup fails, and the caller writes the path from the top of the tree instead. Example: `kernel` is `proc/kernel/`, `llm/kernel/`, and `agent/eca/kernel/`; write `proc/kernel`.

### doc/

`$AOS_HOME/doc/`: documents.

## What stays out

### No running things

Running things (instances of running things, logs) do not go in `$AOS_HOME`; they go elsewhere, for example `~/aos/run/`.

### Programs do not write into it

Everything in `$AOS_HOME` is installed content; aos's programs do not write into it. The whole tree can be replaced or deleted at once.

### No keys or machine settings

Keys and machine-specific settings do not go in `$AOS_HOME` either.

## Install and switch versions

### Install

If the target folder is not empty at installation time, refuse and change nothing. To install a new version, delete the whole tree and install again (see "Programs do not write into it").

### Paths pointing in are an interface

Running trees remember absolute paths pointing into `$AOS_HOME`: `bin/<command>`, `src/<name>`, `tool/<kit>/<tool>`, and files in `lib/` that something links to.

These paths are an interface:

- Renaming or removing one means the trees that use it must be rebuilt.
- If the paths stay unchanged, trees connect again without changes after switching versions.
