This file records the namespace implementation's system-specific mechanisms and nested Linux memory and CPU limits, and where the Windows implementation differs; each section but the last uses the corresponding rule's heading.

# ns: implementation

← [ns](readme.md)

Nothing here is required by the spec. Another implementation may use different mechanisms, provided the proc gets what the list gives.

## fs: which paths can be seen

- On Linux: user and mount namespaces, for example bwrap. This requires unprivileged user namespaces. A hidden path under a visible path appears as an empty folder or file that cannot be opened or listed; other hidden paths do not exist. Each writable folder on the way to a hidden path is bound onto itself, so it is a mount point inside and cannot be renamed or removed. A device is bound with `--dev-bind`: an ordinary bind is `nodev`, and the device could not be opened.
- On Windows: permissions, for example AppContainer. Access to hidden paths is denied.
- On other unix systems (for example macOS): the system sandbox blocks reads and writes. Access to hidden paths is denied.

On Linux, a tool that runs code a model writes (the shell tool, in an agent that is itself shut in) does it in a box one level further in, made by `lib/proc/ns/nsinner.py` as an extra bwrap inside the first: the current folder writable, a fresh empty folder as `/tmp`, `$AOS_HOME` and the system folders read only, nothing else (not the agent's own instance or source folder, no socket), no network, its own pid, ipc, uts and cgroup namespaces, no further user namespaces, `/proc` only if a fresh one can be mounted there (never the outer one), and before it runs `oom_score_adj` 1000, at most 256 processes and files of at most 1 GiB. When this box cannot be made, the tool runs nothing and says why.

What a probe for bwrap or `systemd-run` finds is remembered only when it succeeds; a failure is tried again at the next start.

## net: network

On Linux: a network namespace. On Windows: the system sandbox, for example AppContainer, blocks connections outside this machine.

## ps: processes

On Linux: a pid namespace; `/proc` shows only its own processes.

With `rest` `"hidden"` the pid namespace is always made (its `/proc` is its own). Without one, what the proc left running after `setsid` is found by the box's mount namespace and killed when the proc is killed or ends, also when what starts the proc is itself killed with SIGKILL (a small watcher outside the proc's process group does it).

## mem and cpu: usage limits

On Linux: cgroup v2 with a cgroup delegated to this account (for example a systemd user session). Without one, these limits are unavailable. Past `mem` the system kills the biggest process of the unit; the unit's others go on (the scope is made with `OOMPolicy=continue`: by default systemd stops the whole unit). On systemd 254 and later the scope's command is passed with `--expand-environment=no`, so a `$` in a path is not expanded. On Windows: a job object.

On Linux, a start whose list only limits use makes no bwrap and needs none: only the scope, with the proc's own process in it.

## Only narrower

On Linux with a systemd user session, an inside proc that can reach the session gets a cgroup beside the outer one, not under it. Outer `mem` and `cpu` limits therefore do not count it. Without session access, it cannot apply `mem` or `cpu` at all. To preserve the outer limit, hide the session (`/run/user/<uid>`).

## The Windows implementation

Where the shipped Windows implementation (win-proc, win-kernel) differs from main:

- `net` and `ps` must come with `fs`; alone, the proc is not started. With `fs`, other programs are never visible, even without `ps`.
- `fs.rest` can only be hidden; an `fs` cannot nest another `fs`.
- The temp folder is the one Windows gives, not `X/ns/tmp`.
- If the current folder is the home folder or above it, the proc is not started, unless `rw` lists it.
- The user's registry settings can still be read, and the screen can still be captured.
- If a folder given by `fs` contains the kernel's folder K, the proc is not started (from the time K was kept away whatever the list said; still to be removed there).
- When the kernel is killed, every proc under it ends; on its next start it starts again those that were running. When a proc ends, the child programs it left end too.
