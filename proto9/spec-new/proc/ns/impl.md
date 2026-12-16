This file is the implementation file of the namespace spec: what the standard implementation relies on in each system for each component, and how nested `mem` and `cpu` come out on Linux; each section's heading is that rule's heading.

# ns: implementation

← [ns](readme.md)

Nothing in this file is required by the spec: another implementation may shut a proc in by other means, as long as the proc gets what the list gives.

## fs: which paths can be seen

- On Linux: a user namespace plus a mount namespace, for example bwrap. It cannot be done where the system turns off unprivileged user namespaces. A hidden path that lies under something the proc can see shows as an empty folder or file that cannot be opened or listed; any other path not seen does not exist.
- On Windows: permissions, for example AppContainer. A path not seen gives no permission.
- Other unix systems (for example macOS): the system's sandbox blocks reads and writes. A path not seen gives no permission.

## net: network

On Linux: a network namespace. On Windows: the system's sandbox, for example AppContainer, giving no network outside this machine.

## ps: processes

On Linux: a pid namespace, and `/proc` holds only its own.

## mem and cpu: usage limits

On Linux: cgroup v2, with a cgroup handed to this account (for example a systemd user session); without one it cannot be done. On Windows: a job object.

## Only narrower

On Linux with a systemd user session: a proc inside that reaches the session gets a cgroup beside the outer one, not under it, so the outer `mem` and `cpu` do not count it; one that cannot reach the session cannot do `mem` or `cpu` at all. To keep the outer limit whole, keep the session out of reach (hide `/run/user/<uid>`).
