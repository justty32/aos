This file covers the "set" branch of the kernel spec: change what a stopped or sleeping proc keeps, for its next start; details are at the end.

# kernel: set

← [kernel](readme.md)

proc id, instance, state (`running`, `stopped`, `sleeping`), added procs, `start`, `wake`: see main. `--cwd`, `--env`, `--boot-behavior`, `--end-behavior`, `--grace-wait`, the target's arguments: see the branch [exec.md](exec.md); `--log`: see the branch [log.md](log.md); `--ns`: see the branch kernel of aos-spec/proc/ns. X is the kernel's endpoint, and P is the instance of a proc under it.

## set

```
set <id> [--env NAME=VALUE|'']... [--log <name>|''] [--ns <list file>|'']... [--cwd <abs>|'']
         [--boot-behavior wake|stay|always] [--end-behavior stay|on-failure|always] [--grace-wait <seconds>|''] [-- <target> [<argument>...]]
```

Change what this proc keeps: env, log, `--ns` lists, cwd, target, arguments, `--boot-behavior`, `--end-behavior`, `--grace-wait`. The proc id, instance, history, state, and `since` stay, and so does everything not given. Either all of it changes or nothing. It counts from the next start (`start`, `wake`, or waking when the kernel starts again).

- `--env NAME=VALUE` sets that name; the other names stay. `--env ''` takes away all the proc had and all given before it on the line.
- `--ns` may be repeated and gives the whole new list of files. `--ns ''` takes away the files the proc had and those given before it; alone, it leaves no list.
- `--log`, `--cwd`, and `--grace-wait` replace what was kept. `''` takes it away: no log, the instance as cwd, the default wait.
- `--boot-behavior` replaces what was kept; `wake` is the default.
- `--end-behavior` replaces what was kept; `stay` is the default. It counts from the next end, so given alone it also works on a running proc.
- `-- <target> [<argument>...]` replaces the target and all its arguments.
- A new source for an updatable proc: after the next start `src` names it, the history stays, and the base stays what was taken from the old source. `src diff` lists what differs, and nothing is taken until `src merge` (a tool or hook that is a file in the source differs by its path alone). See aos-spec/proc/updatable.

On success, return exit code 0. stdout is empty except for the warning of "exec --env" and the note of "set on a proc that ran shut in".

## set on a proc that ran shut in

When the record `P/ns/list.json` says the last run was shut in, and `--ns` or `--cwd` really changes, stdout has one line starting with `note:` that says so.

- `set` does not touch the record. It goes only when a start without a box has succeeded; till then, those outside still treat the instance as shut in.
- A next start that is not shut in runs with all the proc wrote while shut in (programs, hooks, settings).

## Details

### set

In each of these cases, return a non-zero exit code, explain in English on stdout, and change nothing:

- There is no proc `<id>`.
- The proc was added: the kernel keeps no settings for it.
- The proc is `running`: stop it first (`kill` or `sleep`). `--end-behavior` alone is accepted.
- An `exec`, `start`, `wake`, `kill`, or `sleep` call on it has not finished replying. `--end-behavior` alone is accepted.
- Nothing is given, a flag is unknown, `--` has nothing after it, or the value of `--boot-behavior`, `--end-behavior`, `--grace-wait`, or `--log` does not fit: exit code 2.
- A value does not fit the rules `exec` has for that flag, or the new target cannot be run.

What only a start can tell (whether the lists can be applied) is checked at the next start, as for any start.

`set` may change a staging entry; it stays staging.

On a `sleeping` proc whose lists could not be applied, the kernel's later tries use the new settings, and `--boot-behavior stay` ends them.

### set on a proc that ran shut in

The note is said only when the list files or the cwd differ from what was kept. Changing other things says nothing.
