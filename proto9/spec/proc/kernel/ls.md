This file covers the "ls paging and -j" branch of the kernel spec: printing `ls` output one page at a time, and `-j`, which prints one JSON object per line; details are at the end.

# kernel: ls paging and -j

← [kernel](readme.md)

`ls` and `ls -l` themselves, and proc id: see main. `--cwd`, `--env`, `--boot-behavior`, `--end-behavior`, `--grace-wait`, arguments: see the branch [exec.md](exec.md); `--log`: see the branch [log.md](log.md).

## ls paging and -j

```
ls [-l|-j] [-c <count> [-p <page>]]
```

- Sort by proc id, with `<count>` procs per page, and print page `<page>`. Pages start at 1; without `-p`, print page 1.
- Without `-c`, print all procs.
- `-j`: one proc per line, as one JSON object.

## Details

### ls paging and -j

Paging:

- Past the last page, print nothing and return exit code 0. With no procs under the kernel, page 1 is also empty.
- If `<count>` or `<page>` is not an integer of at least 1, `-p` is given without `-c`, or `-l` and `-j` are given together, return a non-zero exit code and explain in English on stdout.
- No total is printed; to find it, use `ls | wc -l`.
- If the registry list changes between calls, pages shift.

Keys of `-j`:

| Key | Value | When present |
|---|---|---|
| `"id"` | proc id | Always |
| `"kind"` | `exec` or `add` | Always |
| `"status"` | `running`, `stopped`, `sleeping`; added procs have `added` | Always |
| `"target"` | target | Always |
| `"cwd"` | Given by `--cwd` | Only if present |
| `"log"` | The name given by `--log` | Only if present |
| `"env"` | The variable names given by `--env`, as an array of strings sorted by name; no values | Only if present |
| `"args"` | The target's arguments, as an array of strings | Exec procs, only if present |
| `"nsopt"` | The `--ns` files the next start uses (`"ns"` is what the last start used) | Exec procs, only if present |
| `"boot_behavior"` | `stay` or `always` | Exec procs, only when not `wake` |
| `"end_behavior"` | `on-failure` or `always` | Exec procs, only when not `stay` |
| `"restarts"` | How many times it was started again within the window (integer) | With `"end_behavior"` |
| `"restart_tries"`, `"restart_window"` | The limits that hold: how many starts, in how many seconds (see [end-behavior.md](end-behavior.md)) | With `"end_behavior"` |
| `"restarting"` | `true` | Sleeping exec procs that ended by themselves and whose next start is to come |
| `"gave_up"` | How many starts were made before it was left stopped (integer) | With `"end_behavior"`, when it was left stopped because the tries were used up, until it starts again |
| `"grace_wait"` | Seconds given by `--grace-wait` (integer) | Exec procs, only if present |
| `"since"` | UTC time when the current status began | Exec procs, when recorded |
| `"pid"` | Process id (integer) | Running exec procs, when recorded |
| `"exit"` | Exit code or signal name | Stopped or sleeping exec procs, when recorded |
| `"ran"` | `since` of the run that ended | Stopped or sleeping exec procs, when recorded |
| `"by"` | Why the run ended | Stopped or sleeping exec procs, when recorded |
| `"clean"` | `true` | Stopped exec procs, only when a run taken back ended by an orderly stop |
| `"unwoken"` | Why its last start by this kernel failed (its target or cwd is not there, its ns lists cannot be applied, it ended at once, ...), in English | Sleeping exec procs whose last start by this kernel failed |
| `"staging"` | `true` | Only for a staging proc (see "exec --staging" in [exec.md](exec.md)) |

`since` is UTC in the form `YYYY-MM-DDTHH:MM:SS.mmmZ`. Record it on exec, start, wake, and when the run ends. Each new value for a proc id is later than its last one: if the clock would give the same or an earlier time, use the last value plus 1 ms. So a value never repeats.

`pid` is the process id while the entry is `running`. Omit it in every other state.

`exit` is the integer exit code or, if a signal ended the run, its name, such as `SIGTERM` or `SIGKILL`. Omit it for a run taken back after a restart (see "When the kernel stops and starts again" in [main-detail-restart.md](main-detail-restart.md)): the kernel cannot read that run's exit code.

`clean` is `true` when the exit of a run taken back is unknown and it ended by an orderly stop; it is present only then, and never for a proc shut in.

`unwoken` is not kept: a kernel that starts again has it only from its own tries. For a proc that ended at once it says how it ended, then what the proc said in its state file ("state" in the details of aos-spec/proc). The answer of `exec`, `start`, or `wake` for a proc that ended at once says the same.

`ran` is the `since` of the run that ended, not the time it ended.

`by` is `kill` for `kill` or `rm --kill`, `sleep` for `sleep`, and `shutdown` when the kernel stops and puts the proc to sleep, counting those a stop by signal ends (see "When the kernel stops and starts again" in [main-restart.md](main-restart.md)). It is `self` when the proc ends on its own, including on `ctl stop`, a crash, or an exit.

Keep these facts with the other registry fields. A registry without these keys still loads; omit unrecorded facts. Remove `exit`, `ran`, `by`, and `clean` when the proc starts again. Added procs have none of these six keys.

Keep `gave_up` with them too, and remove it when the proc starts again. `restarts` is not kept: a kernel that starts again counts afresh.

- An implementation may add fields of its own.
- The columns of `-l` follow "ls -l" and "Added procs in ls -l" in main.
- Tools read `ls -j`, not `registry.json`.
- To save the output, the caller redirects it to a file (for example `> procs.jsonl`); the kernel does not save it.
