This file covers the branch "the aos command" of the base spec: how the shipped `aos` command dispatches by the seven base operations and explains without executing, plus sending requests on behalf of the user (in req.md) and the special mode entered by typing just `aos` (in shell.md).

# base: the aos command

← [cmd](readme.md)

Main defines the model; `aos` is the shipped command that follows it. It is a tool, not the base operations themselves; other implementations can provide their own. This file defines only the visible behavior; how it works is up to the implementation.

"Main" means main of base (main.md and main-metatable.md one level up); metatable, `AOS_MTPP`, `AOS_OBJ`, `AOS_OP`, `AOS_MT_BUSY`: see "File names and lookup", "Who runs the metatable program", and "Recursion guard" in main. Request, endpoint, and frame: see aos-spec/base/req. Below, X is the target object; P is the path of the name to create, remove, or rename.

## Subcommands and output

### Subcommands

| Typed | Does |
|---|---|
| `aos stat [options] [X]` | stat |
| `aos ls [options] [X]` | read |
| `aos read X`, `aos cat X` | read; when X is a folder, same as `aos ls X` |
| `aos write X` | write; the content comes through stdin |
| `aos create [-d] P`, `aos touch P`, `aos mkdir P` | create; `create -d` and `mkdir` make a folder |
| `aos remove [options] P`, `aos rm [options] P` | remove |
| `aos wstat P name=<new name>`, `aos wstat P mode=<octal>` | wstat |
| `aos mv A B` | wstat; see "aos mv" |
| `aos exec X [argv…]` | exec; see "aos exec" |
| `aos req X [argv…]` | Not a base operation: sends a request; see "aos req" in [req.md](req.md) |
| `aos call X [argv…]` | Not a base operation: looks at X, then sends a request or runs it; see "aos call" in [req.md](req.md) |
| `aos help [X [words…]]` | Not a base operation: says what can be called on X; see "aos help" in [help.md](help.md) |
| `aos which …` | Explains only, runs nothing; see "aos which" |
| `aos` (no arguments) | Special mode; see "Entering and leaving special mode" in [shell.md](shell.md) |

- For an unknown subcommand, print usage on stderr and exit with code 2.
- `aos` provides no way for others to add subcommands.

### Its own output and exit code

- Errors and notes that `aos` prints itself are always in English, on one line starting with `aos: `, on stderr.
- Output from the program being run and the reply to a request go to stdout as usual.
- Usage has one subcommand per line: on stdout for `aos -h` and `aos help`, on stderr for a usage error.

| Exit code | When |
|---|---|
| 2 | Usage error or refusal |
| 125, 126, 127 | See "Find and run", "aos exec", "aos req" and "aos call" in req.md, and "Entering and leaving special mode" in shell.md |
| 1 | An unexpected error; for exit codes 0 and 1 of `aos which`, see "aos which" |
| 130 | Ctrl-C |
| Anything else | The exit code of the program that ran, or of the request |

### How arguments are split

For stat, ls, read, cat, remove, rm, create, touch, mkdir: everything not starting with `-` is a path; everything after `--` is a path; the rest are options, kept in their original order.

- With no path given, ls and stat target cwd.
- write takes only one path; more than one is a usage error.
- wstat takes P plus one `name=…` or `mode=…`.
- For mv see "aos mv"; for exec see "aos exec".

## Dispatch by the seven base operations

### Find and run

- Per "metatable" and "File names and lookup" in main, find whose metatable to use and which file; `AOS_MTPP` comes from the caller's env.
- If one is found and "Recursion guard" does not stop it, run it instead of the default.
- Before running, set `AOS_OBJ` and `AOS_OP` per "Who runs the metatable program", and add an entry to `AOS_MT_BUSY` per "Recursion guard" (not for exec).
- Once the file to run is found, `aos` hands over to that program and leaves no wrapper layer: stdin, stdout, stderr, the terminal, and the exit code are the program's, as if it were run directly. Where the system allows it, `aos` replaces itself with the program, so signals also reach it directly.

### The argv a metatable gets

For `aos`, the argv in "Who runs the metatable program" in main is:

- stat, ls, read, cat, write: the remaining arguments from the user (other than paths), unchanged and in the same order.
- exec: everything after X.
- create, touch, mkdir, remove, rm, wstat: the first argument is the name (P without its folder); when create makes a folder, the second is `-d`; the remaining options follow. wstat gets the name plus `name=…` or `mode=…`.

### Without a metatable

For "Default behavior" in main, `aos` does this:

| Operation | What `aos` does |
|---|---|
| stat, ls | `stat`, `ls` on PATH, with the arguments passed unchanged |
| read, cat | If X is a file, print its content unchanged to stdout. If X is a folder, do the same as ls |
| write | Write all of stdin as X's content; create X if it does not exist. If X is a sock or a folder, or X does not exist and its folder has a create metatable, do not write; exit with code 2 |
| create, touch | `touch`; `create -d` and mkdir use `mkdir` |
| remove, rm | `rm` |
| wstat | `name=<new name>`: rename within the same folder; a new name containing `/` is a usage error (exit code 2). `mode=<octal>`: `chmod` |
| exec | See "aos exec" |

The commands named are the unix ones; for a system without them, see details.

### Several paths at once

- If none has a metatable, pass the whole list unchanged to the ordinary command. read and cat have no matching ordinary command, so handle each path in turn per "Without a metatable" (a file prints its content, a folder works like ls).
- If any would go through a metatable, refuse, do nothing, and exit with code 2.

### aos mv

`aos mv A B`:

- Rename within the same folder (A and B in the same folder, B not an existing folder): go through wstat, using the metatable of the folder containing A. If there is one, run it with argv `<name of A> name=<name of B>`, without options; if not, use ordinary `mv` with the arguments unchanged.
- Any other case (across folders, or B is an existing folder): if the source folder or destination folder (B itself when B is an existing folder) has any remove, create, or wstat metatable, refuse and exit with code 2. Only if neither has one, use ordinary `mv` with the arguments unchanged.

### aos exec

`aos exec X [argv…]`:

- X must be given; omitting it is a usage error (exit code 2). Every word after X is argv; `aos` does not parse it.
- Words after X are arguments and are not joined into a path. The one exception is the attached program, two rules down.
- If X is a folder with an exec metatable, run it (see "Find and run"); "Recursion guard" does not apply.
- If X is a folder with no exec metatable, and the first word after X names a folder `X/<word>` that has one, run that one with the words after `<word>` as argv (see "Words that need the caller's side" in [call.md](../call.md)). Only the first word is looked at: `aos exec X a b` never runs `X/a/b`.
- If X is an executable file, run it, removing the inherited `AOS_OBJ` and `AOS_OP`.
- For the program being run, stdin, stdout, and stderr connect directly to the caller's; stderr is not mixed into stdout (see "exec" in main).

## Explain only

### aos which

Explains only, runs nothing: it runs no metatable and sends no request.

#### Explain by operation word

`aos which <operation word> [arguments…]`: the arguments are the same as in the command you would actually run, for example `aos which rm X/a`. Accepted operation words: stat, ls, read, cat, write, create, touch, mkdir, remove, rm, wstat, mv, exec.

- Uses the same lookup as "How arguments are split" through "aos mv", printing one line per path.
- Returns 0 if there is a metatable, 1 if not. With several paths, returns 0 if any has one.

#### -a: list the places tried

`aos which -a <operation word> [arguments…]`: for each path, lists every place tried, in order.

#### --any: does this folder have one

`aos which --any <folder>`: returns 0 if this folder has a metatable for any of the seven operations (one the meta points to also counts), otherwise 1. Prints nothing.
