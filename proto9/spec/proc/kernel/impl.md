This file is the implementation file of the kernel spec: how long exec waits, the proc id it picks, how the standard kernel kills a proc, how it tells an old process is still alive, one kernel per endpoint, a registry list it cannot read, and the env it drops at start.

# kernel: implementation

← [kernel](readme.md)

Nothing in this file is required by the spec: another kernel may choose other signals, numbers, and checks.

## exec

The kernel waits at most 0.8 seconds for `P/.sock` to appear before it answers, so the reply is out within one second.

## exec --name

Without `--name`, the proc id is the target's file name, with characters other than letters, digits, `_`, `-`, and `.` turned into `_`. When it is taken, or is `help`, `-2`, `-3`, … is added.

## kill lets it stop itself first

- The kernel sends SIGTERM to the proc's process group, waits up to 5 seconds, then sends SIGKILL to the group and to every process below the proc's process, in any session. It stops them first so they cannot start another process between the scan and the kill. The scan does not reach a process already handed over to init because its parent ended.
- A proc whose instance has a `kernel/` folder (not a link) counts as a kernel itself and gets 20 seconds.

## When the kernel stops and starts again

The registry list keeps each proc's process `pid`, start time, and boot id from start until the kernel sees the process end, across every save, including after a restart while the old process may still live. The old process counts as alive when that pid is alive, matches the recorded start time if present, and has `AOS_PROC_SELF` set to this endpoint in its env, or when a connection to `P/.sock` does not fail with "no such file" or "connection refused" (a listener too busy to take it, and any other error, count as alive). A pid recorded under another boot id is dropped when the kernel starts. The kernel never kills an old process it cannot take back. The start time and boot id are private to the registry; `ls` does not print them. `ls -j` prints the retained pid only after the process is taken back as running.

The kernel can take back an old process when its pid, start time, and boot id match the registry and its env has `AOS_PROC_SELF` set to this endpoint. It opens a pidfd first, then checks the process identity. It watches and signals the process through that pidfd and signals its process group with `killpg` while it lives. A process known only by `P/.sock` is not taken back.

To find what is still alive under an instance, the kernel uses the same process scan as `aos-shutdown`. It looks for live processes whose environment at start names the instance or a path below it in `AOS_PROC_SELF` or `AOS_KERNEL`.

## One kernel per endpoint

- A kernel (the top one, one started by exec, or an agent carrying kernel) first locks `K/kernel/pid` with `flock` and writes its pid there, before it reads the registry list. The lock is not passed to the procs it starts.
- If another process holds the lock, it tries again for 2 seconds, then exits 3 with `error: kernel: K is served by another kernel already …`. `aos-boot` reads this exit code.
- The file is never deleted; a normal end empties it.

## A registry list it cannot read

When the registry list is not JSON, not an object, or an entry lacks `kind`, `target`, `cwd`, or `status` or has the wrong type, the kernel exits 1 with one `error:` line and leaves the file as it is. This line and the lock's are printed before the output goes to the log or `/dev/null`, so whoever started it sees them.

## srv

The form of a role name and the lookup of the nearest holder (`nearest`) are in `proto9/lib/base/aos_srv.py`. A role for an S below T is in the registry under `"srv_local"` (`{"role", "up"}`, `up`: how many kernels above X), not `"srv"`: a kernel from before it sees no role and links nothing at T; it drops the key when it writes the list. The top kernel looks for links to remove once as it starts and then every 2 seconds. Kernels of one tree take `flock` on the folder `S/kernel` to change a link or a role, waiting at most 1 second.

## Inherited env is dropped

When a kernel starts, it drops `AOS_AGENT_SELF`, `AOS_PROC_SELF`, `AOS_HOOK_EVENT`, and `AOS_KERNEL` from the env it inherited; its targets get only the `AOS_PROC_SELF` and `AOS_KERNEL` it sets.
