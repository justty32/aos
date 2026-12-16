This file contains the details of the base spec: edge cases of several rules in main; each section uses the heading of the corresponding rule in main.

# base: details

← [base](readme.md)

## The meta key in .aosm

Paths are resolved the same way in the string and object forms:

- Absolute paths are used as they are.
- A path starting with `$AOS_HOME/` has that part replaced by the value of `AOS_HOME` (see "AOS_HOME" in main).
- Anything else is relative to the folder containing this `.aosm`.

Errors:

- `"meta"` is an empty string, or neither a string nor an object (a number, null, and so on).
- The `"."` entry of the object is an empty string or is not a string.
- The spec that reads it defines what happens on such an error or when `.aosm` cannot be read as a JSON object. For this spec, see "File names and lookup".

## aoslua

Running something on your own side is called "running it yourself" in this spec, or just "run" (exec).

## The seven base operations

The other operations of 9P:

- walk belongs to the user, so there is no cd.
- open, clunk, flush are folded into read and write.
- version, auth, attach are about mounting; this spec does not cover them.

## File names and lookup

### The mapping key in meta

- Currently accepted: `".exec"` (exec) and `".ls"` (read). This spec ignores other keys and does not count them as errors.
- The target is checked against "What counts"; if it does not qualify, treat the mapping as absent and continue with the prefixes.
- If the meta is absent, is not an ordinary file, cannot be read as a JSON object, or has no `"mapping"`, silently treat the mapping as absent.
- If `"mapping"` or one of its values is invalid, or `.aosm` cannot be read as a JSON object, explain in one English line and treat the invalid mapping as absent.
- If the `"meta"` key of `.aosm` is invalid (see "The meta key in .aosm"), explain in one English line; X has no meta for this operation, and no mappings apply.

Example: with `X/meta.json` containing `{"mapping": {".ls": "bin/list"}}` and `AOS_MTPP=.aos`, read looks in this order:

```
X/bin/list  X/.aosls  X/.aos/ls  X/.aosread  X/.aos/read  X/.ls  X/.read
```

### AOS_MTPP

- If the whole variable or one of its parts is empty, treat it as not written.
- A part starting with `/` or containing `..` is refused for now. The operation is not performed, and one English line says which part was refused.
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

An ordinary file (with links followed to the end) with execute permission. Anything else is treated as absent, and the next candidate is tried.

## Who runs the metatable program

What it gets:

- argv: for stat, read, write, exec, the remaining arguments from the caller, unchanged and in the same order. For create, remove, wstat, the first argument is the name (without the path), followed by the remaining arguments; creating a folder adds `-d`; wstat gets `name=…` or `mode=…`.
- stdin, stdout, stderr: connected directly to the caller's; whoever performs the operation does not touch or mix them. The content of write goes through stdin; the result of read goes through stdout.
- env: all of the caller's environment, plus two variables: `AOS_OBJ` = the absolute path of the folder whose metatable was found; `AOS_OP` = one of the seven operation names.
- cwd: the caller's, unchanged. A program that needs its own folder uses `AOS_OBJ`; when the prefix is `.aos/`, the program is not directly under the folder, so `$0` cannot be relied on.
- Exit code: whatever the program returns.

Also:

- When the program being run is not a metatable (exec of an executable file), remove the inherited `AOS_OBJ` and `AOS_OP`, so the program does not read someone else's values.
- Convention: when a read metatable (ls or read) is run with no arguments, its stdout has one name per line; with arguments, it decides how to print.
- Suggestion: the names a read metatable prints should be reachable when appended to the object. Unreachable names are not an error; what to list is up to it.

## Recursion guard

- How: before running a metatable, add an entry to `AOS_MT_BUSY` in env (one entry per line, `<operation> <absolute path>`). When about to run a metatable, if the same entry is already there, use the default.
- exec is exempt: a program running itself with different argv is normal use; running itself unconditionally is that program's own bug.
- Whoever starts a long-running process does not pass `AOS_MT_BUSY` down: the long-running process outlives that one operation, and old entries would mislead it.
- Inside a metatable program, to get results that were not changed, use ordinary commands (see "A metatable is not a lock").
