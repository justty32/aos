This file is the implementation file of the kernel spec: how long exec waits, the proc id it picks, how the standard kernel kills a proc, how it tells an old process is still alive, one kernel per endpoint, a registry list it cannot read, and the env it drops at start.

# kernel: implementation

← [kernel](readme.md)

Nothing in this file is required by the spec: another kernel may choose other signals, numbers, and checks.

## exec

The kernel waits at most 0.8 seconds for `P/.sock` to appear before it answers, so the reply is out within one second.

## exec --name

Without `--name`, the proc id is the target's file name, with characters other than letters, digits, `_`, `-`, and `.` turned into `_`. When it is taken, or is `help`, `-2`, `-3`, … is added.

## kill lets it stop itself first

- The kernel sends SIGTERM to the proc's process group, waits up to 5 seconds, then sends SIGKILL.
- A proc whose instance has a `kernel/` folder (not a link) counts as a kernel itself and gets 20 seconds.

## When the kernel stops and starts again

The registry list keeps a `pid` for each running proc. The old process counts as alive when that pid is alive and its env has `AOS_PROC_SELF` set to this endpoint, or when `P/.sock` still accepts a connection. The kernel never kills it.

## One kernel per endpoint

- A kernel (the top one, one started by exec, or an agent carrying kernel) first locks `K/kernel/pid` with `flock` and writes its pid there, before it reads the registry list. The lock is not passed to the procs it starts.
- If another process holds the lock, it tries again for 2 seconds, then exits 3 with `error: kernel: K is served by another kernel already …`. `aos-boot` reads this exit code.
- The file is never deleted; a normal end empties it.

## A registry list it cannot read

When the registry list is not JSON, not an object, or an entry lacks `kind`, `target`, `cwd`, or `status` or has the wrong type, the kernel exits 1 with one `error:` line and leaves the file as it is. This line and the lock's are printed before the output goes to the log or `/dev/null`, so whoever started it sees them.

## Inherited env is dropped

When a kernel starts, it drops `AOS_AGENT_SELF`, `AOS_PROC_SELF`, `AOS_HOOK_EVENT`, and `AOS_KERNEL` from the env it inherited; its targets get only the `AOS_PROC_SELF` and `AOS_KERNEL` it sets.
