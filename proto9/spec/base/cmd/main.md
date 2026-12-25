This file covers the branch "the aos command" of the base spec: the subcommands of the shipped `aos` command, what it prints itself, and how it dispatches by the seven base operations; the other subcommands are split off: req.md, help.md, which.md, shell.md.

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
| `aos which …` | Explains only, runs nothing; see "aos which" in [which.md](which.md) |
| `aos` (no arguments) | Special mode; see "Entering and leaving special mode" in [shell.md](shell.md) |

- For an unknown subcommand, print usage on stderr and exit with code 2.
- `aos` provides no way for others to add subcommands.

### Its own output and exit code

- Errors and notes that `aos` prints itself are always in English, on one line starting with `aos: `, on stderr.
- Output from the program being run and the reply to a request go to stdout as usual.
- Usage has one subcommand per line: on stdout for `aos -h` and `aos help`, on stderr when the subcommand is missing or unknown.

| Exit code | When |
|---|---|
| 2 | Usage error or refusal |
| 125, 126, 127 | See "Find and run", "aos exec", "aos req" and "aos call" in req.md, and "Entering and leaving special mode" in shell.md |
| 1 | An unexpected error; for exit codes 0 and 1 of `aos which`, see "aos which" in which.md |
| 130 | Ctrl-C |
| Anything else | The exit code of the program that ran, or of the request |

### How arguments are split

For stat, ls, read, cat, remove, rm, create, touch, mkdir: everything not starting with `-` is a path; everything after `--` is a path; the rest are options, kept in their original order.

- With no path given, ls and stat target cwd.
- write takes only one path; more than one is a usage error. Without a metatable, write takes no options: any option is a usage error (exit code 2) and nothing is written.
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

write changes a regular file only after the end of stdin: a stopped input leaves X as it was (see details).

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
- X shut in (see "Words that need the caller's side" in [call.md](../call.md)): run nothing from inside it. Run only the program this install has for X, else for `X/<first word>` with the words after it. With none, where something inside would have run: exit code 126, one line: `<X> is in an instance shut in a namespace (<instance>/ns/list.json): a program from inside it is not run out here; to talk to it: aos req <X> ...`. The other operations refuse a metatable found in a shut-in folder: they neither run it nor skip it silently.
- For the program being run, stdin, stdout, and stderr connect directly to the caller's; stderr is not mixed into stdout (see "exec" in main).
