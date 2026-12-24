This file covers the "rename" branch of the kernel spec: change the proc id of a proc under it; details are at the end.

# kernel: rename

← [kernel](readme.md)

proc id, instance, state (`running`, `stopped`, `sleeping`), added procs: see main. `--cwd`, `--env`: see the branch [exec.md](exec.md); `--log`: see the branch [log.md](log.md). X is the kernel's endpoint.

## rename

`rename <proc id> <new name>`: change the proc id of a proc under this kernel to `<new name>`. On success, return exit code 0 with empty stdout.

Afterward, `X/kernel/procs/<new name>` is its instance, and the old path is gone.

- The instance is the same one; its contents stay unchanged. The target, `--cwd`, `--env`, `--log`, and state recorded on the registry list stay the same.
- A successful rename clears `staging` from the registry entry.
- For a proc started by exec, only `stopped` and `sleeping` procs can be renamed. A `running` proc must be stopped first.
- For an added proc, only the name of the link under `X/kernel/procs/` changes; the instance is not touched.
- Either the rename completes or nothing changes.
- Only this call counts as renaming.

## Details

### rename

What stays the same:

- The instance's contents: its log, what each domain stored, and the procs under it with their own proc ids.
- State: `stopped` stays `stopped`; `sleeping` stays `sleeping`, and what happens to it when the kernel starts again follows "When the kernel stops and starts again" in main.
- The kernel does not change the values of `--cwd` and `--env`. If they point inside the old instance, that is the caller's responsibility.
- `--log` records the name the caller gave, resolved against the current endpoint at each start (see "exec --log" in the branch [log.md](log.md)), so after renaming it still writes to that file inside the new instance.

In each of these cases, return a non-zero exit code, explain in English on stdout, and change nothing:

- A `running` proc: explain that it must be stopped first (`kill` or `sleep`). Its `AOS_PROC_SELF`, open `.sock`, and the `AOS_KERNEL` of the procs under it all use the old path, and the kernel does not change them for it.
- One proc does one thing at a time: while an `exec`, `start`, `wake`, `kill`, or `sleep` call on it has not finished replying, `rename` treats it as `running`.
- Something under the old instance is still alive: it did not clean up fully itself (the old process still alive, in the details of "When the kernel stops and starts again" in main), or, as a kernel, procs it started are still alive ("The kernel dies before cleaning up" in main, for example after it was killed by `kill -9`). How to check is up to the implementation; a program shut in (aos-spec/proc/ns) that only says in its env that it belongs to the old instance does not count.
- `<new name>` does not fit the rules (the same rules as "exec --name" in the branch [exec.md](exec.md)).
- A proc with the same name already exists, or `X/kernel/procs/<new name>` already exists; this includes a new name identical to the old one.
- There is no proc `<proc id>`.

An added proc can be renamed whether or not it is running. Its starting and stopping are not the kernel's business.

Either the rename completes or nothing changes:

- If it fails partway, the registry list and the instance stay as they were.
- If the kernel dies partway, it finishes or rolls back the unfinished rename on restart; how is up to the implementation. Never both names, never neither.
- When saving the registry list is switched off (see the branch [registry.md](registry.md)), there is no completion or rollback. After restarting, the kernel does not know the proc anyway; whichever name is on disk is its name.

Only this call counts as renaming: moving a folder under `X/kernel/procs/` directly (for example with `aos mv`) does not update the registry list; do not do it.

The kernel handles only its own level:

- Old paths recorded elsewhere (mounts, notes, this proc's path in another proc's settings), and files inside the instance that record its own path, are not the kernel's to change; each domain handles its own.
- The top-level kernel (one not started by anything else) has no level above to call `rename` on it and is outside this rule.
