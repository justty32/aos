This file covers the branch "the aos command" of the base spec: how the shipped `aos` command dispatches by the seven base operations, sends requests on behalf of the user, and explains without executing, plus the special mode entered by typing just `aos` (in cmd-shell.md).

# base: the aos command

← [base](readme.md)

Main defines the model; `aos` is the shipped command that follows it. It is a tool, not the base operations themselves; other implementations can provide their own. This file defines only the visible behavior; how it works is up to the implementation.

"Main" means main of base (main.md); metatable, `AOS_MTPP`, `AOS_OBJ`, `AOS_OP`, `AOS_MT_BUSY`: see "File names and lookup", "Who runs the metatable program", and "Recursion guard" in main. Request, endpoint, and frame: see aos-spec/base/req. Below, X is the target object; P is the path of the name to create, remove, or rename.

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
| `aos req X [argv…]` | Not a base operation: sends a request; see "aos req" |
| `aos which …` | Explains only, runs nothing; see "aos which" |
| `aos` (no arguments) | Special mode; see "Entering and leaving special mode" in [cmd-shell.md](cmd-shell.md) |

- For an unknown subcommand, print usage and exit with code 2.
- `aos` provides no way for others to add subcommands.

### Its own output and exit code

- Errors and notes that `aos` prints itself are always in English, on one line starting with `aos: `, on stderr.
- Output from the program being run and the reply to a request go to stdout as usual.
- Usage is printed for `aos -h`, `aos help`, and usage errors, with one subcommand per line.

| Exit code | When |
|---|---|
| 2 | Usage error or refusal |
| 125, 126, 127 | See "Find and run", "aos exec", "aos req", and "Entering and leaving special mode" in cmd-shell.md |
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
- Once the file to run is found, `aos` replaces itself with that program and leaves no wrapper layer. Signals and the terminal therefore behave as if it were run directly.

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
- Words after X are not joined into a path: in `aos exec X a b`, `a b` are always arguments. To run something deeper, write out its path.
- If X is a folder with an exec metatable, run it (see "Find and run"); "Recursion guard" does not apply.
- If X is an executable file, run it, removing the inherited `AOS_OBJ` and `AOS_OP`.
- For the program being run, stdin, stdout, and stderr connect directly to the caller's; stderr is not mixed into stdout (see "exec" in main).

## Send requests on behalf of the user

### aos req

`aos req X [argv…]`: sends a request to X per aos-spec/base/req.

#### Find where requests are accepted

Look in this order:

- X itself is a sock.
- The `.sock` that X's meta points to (see "Two ways to send a request" in aos-spec/base/req).
- `X/.sock`.
- `X.sock`.
- `X/.in` plus `X/.out`.
- `X.in` plus `X.out`.

#### Send and receive

- Write the first line per "Two ways to send a request" in aos-spec/base/req, then send stdin.
- Split the reply into frames as it arrives (see "Exit codes and frames" in aos-spec/base/req): print `o` frames to stdout and `e` frames to stderr as soon as data arrives. The N of the end frame is the exit code.

#### When aos req fails

The note is printed on stderr per "Its own output and exit code".

| Case | Exit code |
|---|---|
| No place that accepts requests | 127 |
| Cannot connect: the sock refuses the connection, or `.in` / `.out` cannot be opened | 126 |
| Incomplete reply: no end frame, an unreadable frame header, or something after the end frame | 125 |

#### No switching to run

It does not check whether X has a `.exec`: if X does not accept requests or cannot be connected to, it never switches to running (see "No falling back between run and request" in aos-spec/base/req).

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
