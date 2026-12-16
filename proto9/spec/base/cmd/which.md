This file covers "explain only" split off from the branch "the aos command" of the base spec: `aos which` says which metatable an operation would run, and runs nothing; details at the end of the file.

# base: the aos command explaining without executing

← [cmd](readme.md)

"How arguments are split", "aos mv": see [main.md](main.md); metatable, meta: see main of base. Below, X is the target object.

## aos which

Explains only, runs nothing: it runs no metatable and sends no request.

### Explain by operation word

`aos which <operation word> [arguments…]`: the arguments are the same as in the command you would actually run, for example `aos which rm X/a`. Accepted operation words: stat, ls, read, cat, write, create, touch, mkdir, remove, rm, wstat, mv, exec.

- Uses the same lookup as "How arguments are split" through "aos mv", printing one line per path.
- Returns 0 if there is a metatable, 1 if not. With several paths, returns 0 if any has one.

### -a: list the places tried

`aos which -a <operation word> [arguments…]`: for each path, lists every place tried, in order.

### --any: does this folder have one

`aos which --any <folder>`: returns 0 if this folder has a metatable for any of the seven operations (one the meta points to also counts), otherwise 1. Prints nothing.

## Details

### Explain by operation word

The line printed for each path:

- With a metatable: `<operation> <path>: <absolute path of the metatable file>`. When X's meta points to it (see "File names and lookup" in main of base), add ` (mapping in <absolute path of the meta>)` at the end of the line.
- Without: `<operation> <path>: default (<default command>)`.

### -a: list the places tried

- One `<place> <yes|no>` per line. yes means the place counts (see "What counts" in the details of main of base); no means it is not there or does not count. The first yes in order is the one that would run.
- The place the meta points to comes first. The end of the line is the same as in "Explain by operation word".
