This file covers "explain only" split off from the branch "the aos command" of the base spec: `aos which` says which metatable an operation would run, and runs nothing.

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
