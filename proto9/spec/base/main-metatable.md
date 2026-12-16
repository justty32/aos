This file is the second half of main of the base spec: metatables (default behavior, file names and lookup, who runs the program, the recursion guard, looking operations stay light, not a lock), exec, and `AOS_HOME`.

# base: main (metatable and exec)

← [base](readme.md)

Objects, the seven base operations, `.aosm`, a domain's meta, "The meta key in .aosm": see [main.md](main.md). Below, X is an object, usually a folder; `X/<name>` is a name under it.

## metatable and exec

### metatable

A folder can hold a program for an operation; performing that operation runs the program instead. Files have no metatable.

- Which metatable to look for: stat, read, write, exec look for the target folder's own metatable. create, remove, wstat act on a name inside a folder, so they look for the metatable of the folder containing the name, not the name's own. Example: remove `X/a` looks for X's, not `X/a`'s.
- Lookup does not go upward, and metatables are not passed down.
- exec itself looks only at X's own. Whoever runs X with words may add one step on top: when X has no exec metatable, hand over to the program attached at `X/<first word>` (see "Words that need the caller's side" in the branch [call.md](call.md)).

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
  - `"mapping"` in the meta is a JSON object: each key is a name under X, and its value is that name's actual location. Values are relative to X, not to the folder containing the meta; absolute paths are used as they are; a value starting with `$AOS_HOME/` has that part replaced by the value of `AOS_HOME`.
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
