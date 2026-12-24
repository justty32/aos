This file covers "explain only" split off from the branch "the aos command" of the base spec: `aos which` says which metatable an operation would run, or which side `aos call` would choose, and runs nothing; details at the end of the file.

# base: the aos command explaining without executing

← [cmd](readme.md)

"How arguments are split", "aos mv": see [main.md](main.md); metatable, meta: see main of base; "aos call": see [req.md](req.md). Below, X is the target object.

## aos which

Explains only, runs nothing: it runs no metatable and sends no request.

### Explain by operation word

`aos which <operation word> [arguments…]`: the arguments are the same as in the command you would actually run, for example `aos which rm X/a`. Accepted operation words: stat, ls, read, cat, write, create, touch, mkdir, remove, rm, wstat, mv, exec.

- Uses the same lookup as "How arguments are split" through "aos mv", printing one line per path.
- For X shut in, `exec` shows what "aos exec" in [main.md](main.md) would run.
- Returns 0 if there is a metatable, 1 if not. With several paths, returns 0 if any has one.

### -a: list the places tried

`aos which -a <operation word> [arguments…]`: for each path, lists every place tried, in order.

### --any: does this folder have one

`aos which --any <folder>`: returns 0 if this folder has a metatable for any of the seven operations (one the meta points to also counts), otherwise 1. Prints nothing.

### call: which side aos call would choose

`aos which call X [words…]`: says which side `aos call X [words…]` would choose and what that rests on, per "aos call" (by the files). One line.

- Returns 0 if `aos call` would send a request or run something, 1 if it would not: X both runs itself and takes requests, the folder of an attached program is gone from a shut-in X, neither side answers, or X is not a folder and has nothing to run.
- An attached program is chosen, also when X takes requests.
- `-a` does not take `call`: a usage error.
- X is the first word after `call`; like `aos call`, `aos exec`, and `aos req`, it takes no flags: a word starting with `-`, and `--` too, is X.

## Details

### Explain by operation word

The line printed for each path:

- With a metatable: `<operation> <path>: <absolute path of the metatable file>`. When X's meta points to it (see "File names and lookup" in main of base), add ` (mapping in <absolute path of the meta>)` at the end of the line.
- Without: `<operation> <path>: default (<default command>)`.

### -a: list the places tried

- One `<place> <yes|no>` per line. yes means the place counts (see "What counts" in the details of main of base); no means it is not there or does not count. The first yes in order is the one that would run.
- The place the meta points to comes first. The end of the line is the same as in "Explain by operation word".

### call: which side aos call would choose

The line printed, `<X>` as typed:

- A side chosen: `call <X>: <exec|req>, by <absolute path>`: what `aos exec` would run, or where requests are accepted; `.in`/`.out` are written `<…>.in and <…>.out`.
- Refused: `call <X>: refused, both ways (exec: <…>; req: <…>)`. Each side is written as after "by" in the line above.
- Refused, the folder of an attached program gone from a shut-in X: `call <X>: refused (<the line of aos call>)`.
- Neither, X a folder: `call <X>: nothing (it takes no requests now, and there is nothing to run)`.
- X shut in, and only something inside it would run: `call <X>: nothing (<the line of "aos exec">)`.
- Neither, X not a folder: `call <X>: exec, default (<X>)`.
