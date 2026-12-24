This file covers the "exec flags" branch of the kernel spec: `exec --cwd`, `exec --name`, `exec --env`, which let the caller give a proc a cwd, a proc id, and extra environment variables; details are at the end.

# kernel: exec flags

← [kernel](readme.md)

These three flags may be given together, in any order.

`exec` itself, target, proc id, `start`, `wake`, when the kernel starts again: see main. The base operation exec: see aos-spec/base. X is the kernel's endpoint.

## exec --cwd

`exec --cwd <absolute path> <target>`: use this path as the target's initial cwd.

Without `--cwd`, the target's cwd is its instance folder.

## exec --name

`exec --name <name> <target>`: use `<name>` as this proc's proc id; the kernel does not pick another. The last line of `exec`'s stdout prints it.

Without `--name`, the kernel picks the proc id itself.

## exec --env

`exec --env <name>=<value> <target>`: add this variable to the target's initial env.

- If the kernel's own env has the same name, use the given value.
- Several may be given: `--env A=1 --env B=2`.
- Reminder: the kernel does not expand `~`. A value that starts with `~/` or is just `~` is refused; for the home folder, write the expanded absolute path, for example `--env CLAUDE_CONFIG_DIR=$HOME/.claude`.
- This set of env variables stays with the proc: `start`, `wake`, and waking when the kernel starts again all carry the same set. It cannot be changed after start.

Without `--env`, nothing is added.

## Stopped instances

### exec --stopped

```
exec --stopped [--like <id>] [--staging] [--cwd D] [--name N] [--env …] [--log …] [--ns …] [<target>]
```

Make the instance folder, empty, and register the proc as `stopped`. Set `since`, but do not set `exit`, `ran`, or `by`. Save the registry, print the proc id, and return exit code 0. Run nothing.

Without `--stopped`, `exec` starts the proc as usual. If `--like` or `--staging` is given without `--stopped`, print usage and return exit code 2.

### exec --like

With `--stopped`, `--like <id>` copies the target, cwd, env, `nsopt` (the `--ns` list), and log from that proc's registry entry. The entry must exist and have kind `exec`; otherwise return exit code 1 and change nothing. With `--like`, do not give a target; giving both returns exit code 2. Without `--like`, give a target.

A given `--cwd` or `--log` replaces the copied value. Given `--env` flags replace the whole copied env, and given `--ns` flags replace the whole copied list. A copied null cwd stays null unless overridden.

If the resulting cwd points to the `--like` proc's folder `X/kernel/procs/<id>` or a folder below it, even through links, return exit code 1 and change nothing.

### exec --staging

With `--stopped`, `--staging` records `"staging": true` in the registry and shows it in `ls -j`. `start` and `wake` refuse a staging entry until `rename` succeeds and clears the flag. `--staging` and `--like` may be given independently.

## Details

### exec --cwd

- Only absolute paths are accepted, recognized per "How absolute paths are recognized" in aos-spec/proc.
- If the given path does not exist or is not a folder, return a non-zero exit code and explain in English on stdout.
- The target's own spec may define the cwd used without `--cwd`.
- `--cwd` stays with this proc: `start`, `wake`, and waking when the kernel starts again all keep it.

### exec --name

Rules for `<name>`:

- Only English letters, digits, and the characters `_`, `-`, `.` are accepted.
- The first character cannot be `-` or `.`.
- At most 64 characters, and not empty.
- It therefore never contains `/` or spaces and is never `.` or `..`.
- It is not `help`: the id is a level under `kernel procs` ("A user-chosen name used as a level cannot be `help`" in aos-spec/base/call-help).
- A name the machine's file system cannot hold as a folder name is refused too. On Windows: a name ending in `.`, and the reserved device names in any letter case, with or without an extension (`con`, `prn`, `aux`, `nul`, `com1` to `com9`, `lpt1` to `lpt9`; also `nul.txt`).

For a name that does not fit, return a non-zero exit code, explain in English on stdout, and start nothing. Do not create `X/kernel/procs/<name>` or list it in `ls`.

If a proc with the same name already exists (running, stopped, sleeping, or added all count), or `X/kernel/procs/<name>` already exists, return a non-zero exit code, explain in English on stdout, and start nothing. Do not rename it or add a number: the caller gave the name, and silently changing it would leave them unable to find the proc. Where the file system ignores letter case (Windows), a name that differs from an existing one only in case already exists.

### exec --env

The target's env starts with the kernel's own env (see "exec" in aos-spec/base), plus `AOS_PROC_SELF` and `AOS_KERNEL`, plus what `kernel/user.json` gives (which may override `--env`; see [user.md](user.md)), without `AOS_MT_BUSY` (see "exec" in the details of main).

Form:

- If the same name is given twice, use the later value.
- `<name>` accepts only English letters, digits, and `_`; the first character cannot be a digit, and the name cannot be empty.
- `<value>` is everything after the first `=`: it may be empty or contain more `=`, but cannot contain a newline.
- `<value>` cannot start with `~/` or be just `~`: passed on as it is, the program that uses it takes it as a relative path, a `~` folder under the cwd.
- For an `--env` argument that does not fit this form (including one with no `=`), return a non-zero exit code, explain in English on stdout, and start nothing.

These names are not accepted; if one is given, return a non-zero exit code, explain in English on stdout, and start nothing:

- `AOS_PROC_SELF`, `AOS_KERNEL`: the kernel sets these itself.
- `AOS_USER_ANSWERS`: comes only from `kernel/user.json`.
- `AOS_MT_BUSY`: the kernel does not carry it when starting procs.
- `AOS_OBJ`, `AOS_OP`: set by whoever runs the program (see "Who runs the metatable program" in aos-spec/base).

The given variables go only into the target's env:

- When the kernel finds the target's exec metatable, it uses its own `AOS_MTPP`. An `AOS_MTPP` given by `--env` does not affect this step.
- Variables dropped by the target's own spec at start follow that spec.

When the target is a kernel (see "A kernel under a kernel" in main), the procs it starts inherit the same set from its env, level by level downward.

A value may be a secret:

- The kernel does not print values: the log and failure explanations give only names. `ls` and `ls -l` do not list env; `ls -j` lists only names (see the branch [ls.md](ls.md)).
- The saved registry list can be read and written only by its owner. Its storage location is up to the implementation; see "Where the list and state are stored" in main.
- When saving the registry list is switched off (see the branch [registry.md](registry.md)), values live only in the kernel's memory and never reach disk. After restarting, the kernel does not know this proc, so there is no set to carry; no automatic waking occurs either.
