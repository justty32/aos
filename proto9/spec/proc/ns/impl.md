This file records the namespace implementation's system-specific mechanisms and nested Linux memory and CPU limits, and where the Windows implementation differs; each section but the last uses the corresponding rule's heading.

# ns: implementation

← [ns](readme.md)

Nothing here is required by the spec. Another implementation may use different mechanisms, provided the proc gets what the list gives.

## fs: which paths can be seen

- On Linux: user and mount namespaces, for example bwrap. This requires unprivileged user namespaces. A hidden path under a visible path appears as an empty folder or file that cannot be opened or listed; other hidden paths do not exist. Each writable folder on the way to a hidden path is bound onto itself, so it is a mount point inside and cannot be renamed or removed. A device is bound with `--dev-bind`: an ordinary bind is `nodev`, and the device could not be opened.
- On Windows: permissions, for example AppContainer. Access to hidden paths is denied.
- On other unix systems (for example macOS): the system sandbox blocks reads and writes. Access to hidden paths is denied.

On Linux, a tool that runs code a model writes (the shell tool, in an agent that is itself shut in) does it in a box one level further in, made by `lib/proc/ns/nsinner.py` as an extra bwrap inside the first: the files, socks and network that "shell: the shell tool" in main-detail gives it, a fresh empty folder as `/tmp`, its own pid, ipc, uts and cgroup namespaces, no further user namespaces, `/proc` only if a fresh one can be mounted there (never the outer one), and before it runs `oom_score_adj` 1000, at most 256 processes and files of at most 1 GiB. When this box cannot be made, the tool runs nothing and says why.

Before each command it looks through the cwd and the listed folders, what is near first and following no link, for kernel folders, socks and request pipes, and covers what it finds: a folder by an empty one, a sock by `/dev/null`. So does it with a folder that cannot be listed (the command might open it with `chmod`). It looks for at most 6 seconds in all, 3 of them in the cwd; a folder not looked through by then, or with more than 500 finds, is too big. In a cwd that has more than 500, or that cannot be listed itself, nothing runs. The writable folders on the way to the cwd, to a listed path and to what is covered are bound onto themselves, so a command cannot move one. The look holds for the start of the command: a sock made, or made anew by its owner, while it runs is not covered. `"net": "on"` leaves the command in the agent's network namespace, where abstract unix sockets are reachable too.

What a probe for bwrap or `systemd-run` finds is remembered only when it succeeds; a failure is tried again at the next start.

What is mounted outside later (`rest` `"hidden"`): the binds bwrap makes still receive the mounts made outside, writable whatever the bind is. So the program is started through `unshare --user --map-current-user --mount --propagation private` inside the box; a mount made outside while the box is being made (some milliseconds) still gets in. Around bwrap instead, or with `rest` `"ro"`, it would keep every mount of the machine in use for as long as the proc runs. Needs util-linux's `unshare` in the system folders and one more level of user namespaces.

## net: network

On Linux: a network namespace. On Windows: the system sandbox, for example AppContainer, blocks connections outside this machine.

## ps: processes

On Linux: a pid namespace; `/proc` shows only its own processes.

With `rest` `"hidden"` the pid namespace is always made (its `/proc` is its own). Without one, what the proc left running after `setsid` is found by the box's mount namespace and killed when the proc is killed or ends, also when what starts the proc is itself killed with SIGKILL (a small watcher outside the proc's process group does it). Whoever kills keeps the namespace open until it is done: the system gives the number of a namespace that is gone to a new one at once, so a look by number alone could kill another box.

## ipc: shared memory outside files

On Linux: an ipc namespace (bwrap `--unshare-ipc`) for `"own"`. With `"shared"` the proc keeps the namespace of what starts it. The keyring calls are refused by a seccomp filter (bwrap `--seccomp`), as container runtimes do by default: a new session keyring alone leaves the user keyring in reach, since its number is in `/proc/keys` and any process of the account can link it into its own. The filter knows the calls of x86_64, aarch64 and riscv64; on another machine `"own"` cannot be done. The new session keyring counts against the account's key quota.

## mem and cpu: usage limits

On Linux: cgroup v2 with a cgroup delegated to this account (for example a systemd user session). Without one, these limits are unavailable. Past `mem` the system kills the biggest process of the unit; the unit's others go on (the scope is made with `OOMPolicy=continue`: by default systemd stops the whole unit). On systemd 254 and later the scope's command is passed with `--expand-environment=no`, so a `$` in a path is not expanded. On Windows: a job object.

On Linux, a start whose list only limits use makes no bwrap and needs none: only the scope, with the proc's own process in it.

## Only narrower

On Linux with a systemd user session, an inside proc that can reach the session gets a cgroup beside the outer one, not under it. Outer `mem` and `cpu` limits therefore do not count it. The CLI of an eca is such a proc when its list has only `mem` and `cpu` and allows more memory than the CLI's own limit; it takes the smaller `mem` and the same `cpu` with it (see "Under a mem or cpu cap" in aos-spec/agent/eca/kernel/impl/mem). Without session access, it cannot apply `mem` or `cpu` at all. To preserve the outer limit, hide the session (`/run/user/<uid>`).

## The Windows implementation

Where the shipped Windows implementation (win-proc, win-kernel) differs from main:

- `net` and `ps` must come with `fs`; alone, the proc is not started. With `fs`, other programs are never visible, even without `ps`.
- `fs.rest` can only be hidden; an `fs` cannot nest another `fs`.
- The temp folder is the one Windows gives, not `X/ns/tmp`.
- If the current folder is the home folder or above it, the proc is not started, unless `rw` lists it.
- The user's registry settings can still be read, and the screen can still be captured.
- If a folder given by `fs` contains the kernel's folder K, the proc is not started (from the time K was kept away whatever the list said; still to be removed there).
- When the kernel is killed, every proc under it ends; on its next start it starts again those that were running. When a proc ends, the child programs it left end too.
