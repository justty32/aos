This file contains the details of the base spec: edge cases of several rules in main; each section uses the heading of the corresponding rule in main.

# base: details

← [base](readme.md)

## The file system and objects

How a unix path is spelled depends on the system:

| System | Names are separated by | An absolute path starts with |
|---|---|---|
| unix | `/` | `/` |
| Windows | `\` or `/` | A drive letter and `:\` or `:/` (`C:\a\b`), or `\\` (`\\host\share\a`) |

On Windows:

- Where a rule speaks of `/` in a path or a name (for example "a name containing `/`"), `\` counts the same.
- Names that differ only in letter case are the same name.
- Some names cannot be used, for example `con`, `nul`, and a name ending in `.`.

## The meta key in .aosm

Paths are resolved the same way in the string and object forms:

- Absolute paths are used as they are.
- A path starting with `$AOS_HOME/` has that part replaced by the value of `AOS_HOME` (see "AOS_HOME" in main).
- Anything else is relative to the folder containing this `.aosm`.

Errors:

- `"meta"` is an empty string, or neither a string nor an object (a number, null, and so on).
- The `"."` entry of the object is an empty string or is not a string.
- The path starts with `$AOS_HOME/`, but `AOS_HOME` is not in env.
- The spec that reads it defines what happens on such an error or when `.aosm` cannot be read as a JSON object. For this spec, see "File names and lookup".

## aoslua

Running something on your own side is called "running it yourself" in this spec, or just "run" (exec).

## The seven base operations

The other operations of 9P:

- walk belongs to the user, so there is no cd.
- open, clunk, flush are folded into read and write.
- version, auth, attach are about mounting; this spec does not cover them.

## Default behavior

The unix commands named there (ls, touch, mkdir, rm, chmod) only say what each default does. On a system without them, the default does the same thing by that system's own means.

On a system whose files have no permission bits (Windows), wstat cannot change permissions: it fails and changes nothing.

## File names and lookup

### The mapping key in meta

- Currently accepted: `".exec"` (exec), `".ls"` (read), and `".decl"` (kept as a name; nothing in this spec reads it). This spec ignores other keys and does not count them as errors.
- The target is checked against "What counts"; if it does not qualify, treat the mapping as absent and continue with the prefixes.
- If the meta is absent, is not an ordinary file, cannot be read as a JSON object, or has no `"mapping"`, silently treat the mapping as absent.
- Invalid: `"mapping"` is not a JSON object; a value is an empty string or not a string; a value starts with `$AOS_HOME/`, but `AOS_HOME` is not in env.
- If `"mapping"` or one of its values is invalid, or `.aosm` cannot be read as a JSON object, explain in one English line and treat the invalid mapping as absent.
- If the `"meta"` key of `.aosm` is invalid (see "The meta key in .aosm"), explain in one English line; X has no meta for this operation, and no mappings apply.

Example: with `X/meta.json` containing `{"mapping": {".ls": "bin/list"}}` and `AOS_MTPP=.aos`, read looks in this order:

```
X/bin/list  X/.aosls  X/.aos/ls  X/.aosread  X/.aos/read  X/.ls  X/.read
```

### AOS_MTPP

- If the whole variable or one of its parts is empty, treat it as not written.
- A part containing `..` is refused for now. The operation is not performed; `aos` writes one English line on stderr naming the refused part
  and exits 2 (a refused call; see "Common exit codes" in aos-spec/base/call and "Its own output and exit code" in the branch cmd).
- A part starting with `/` is a place of its own, the same programs for every X: the two places below are without `X/`.
- For each part p, first strip leading `./` until none remains; if p is then empty, treat it as not written. Try two places in order:
  - `X/<p><name>`, joined directly.
  - When p does not end in `/`, also `X/<p>/<name>`.
- When p is `.` (written or the default at the end), only the first place is tried (`X/.ls`), not `X/./ls`; that would be the real child object `X/ls`.
- Suggested: write prefixes as folders ending in `/` (for example `.aos/`), so a name like `.aosmv` is not mistaken for `.aosm`.

Example: with `AOS_MTPP=.aos`, read looks in this order:

```
X/.aosls  X/.aos/ls  X/.aosread  X/.aos/read  X/.ls  X/.read
```

### What counts

An executable file (see "What an executable file is" under "exec"). Anything else is treated as absent, and the next candidate is tried.

## Who runs the metatable program

What it gets:

- argv: for stat, read, write, exec, the remaining arguments from the caller, unchanged and in the same order. For create, remove, wstat, the first argument is the name (without the path), followed by the remaining arguments; creating a folder adds `-d`; wstat gets `name=…` or `mode=…`.
- stdin, stdout, stderr: connected directly to the caller's; whoever performs the operation does not touch or mix them. The content of write goes through stdin; the result of read goes through stdout.
- env: all of the caller's environment, plus two variables: `AOS_OBJ` = the absolute path of the folder whose metatable was found; `AOS_OP` = one of the seven operation names.
  - This absolute path only completes the path the caller gave; links are not resolved. For a folder reached through a link, it is the path through that link.
- cwd: the caller's, unchanged. A program that needs its own folder uses `AOS_OBJ`; when the prefix is `.aos/`, the program is not directly under the folder, so `$0` cannot be relied on.
- Exit code: whatever the program returns.

Also:

- When the program being run is not a metatable (exec of an executable file), remove the inherited `AOS_OBJ` and `AOS_OP`, so the program does not read someone else's values.
- Convention: when a read metatable (ls or read) is run with no arguments, its stdout has one name per line; with arguments, it decides how to print.
- Suggestion: the names a read metatable prints should be reachable when appended to the object. Unreachable names are not an error; what to list is up to it.

## Recursion guard

- How: before running a metatable, add an entry to `AOS_MT_BUSY` in env (one entry per line, `<operation> <absolute path>`). When about to run a metatable, if the same entry is already there, use the default.
- That absolute path, like `AOS_OBJ`, does not resolve links. The same folder reached by another path through a link is another entry, so the metatable runs one more level.
- exec is exempt: a program running itself with different argv is normal use; running itself unconditionally is that program's own bug.
- Whoever starts a long-running process does not pass `AOS_MT_BUSY` down: the long-running process outlives that one operation, and old entries would mislead it.
- Inside a metatable program, to get results that were not changed, use ordinary commands (see "A metatable is not a lock").

## exec

### What an executable file is

"Executable file" means the same in every spec: an ordinary file (with links followed to the end) that the system lets the caller run.

- On unix: the file has execute permission. The system starts it, and reads a first line starting with `#!` itself.
- On Windows there is no execute permission. A file is executable when its first line starts with `#!`, or when it is a program file the system starts by itself (for example `x.exe`).
- On Windows the system does not read `#!`. Whoever performs exec reads that line and starts the program it names, passing the file's path and then the argv. How that program is found is up to the implementation.
