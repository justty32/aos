This file records the namespace implementation's system-specific mechanisms and nested Linux memory and CPU limits; each section uses the corresponding rule's heading.

# ns: implementation

← [ns](readme.md)

Nothing here is required by the spec. Another implementation may use different mechanisms, provided the proc gets what the list gives.

## fs: which paths can be seen

- On Linux: user and mount namespaces, for example bwrap. This requires unprivileged user namespaces. A hidden path under a visible path appears as an empty folder or file that cannot be opened or listed; other hidden paths do not exist.
- On Windows: permissions, for example AppContainer. Access to hidden paths is denied.
- On other unix systems (for example macOS): the system sandbox blocks reads and writes. Access to hidden paths is denied.

## net: network

On Linux: a network namespace. On Windows: the system sandbox, for example AppContainer, blocks connections outside this machine.

## ps: processes

On Linux: a pid namespace; `/proc` shows only its own processes.

## mem and cpu: usage limits

On Linux: cgroup v2 with a cgroup delegated to this account (for example a systemd user session). Without one, these limits are unavailable. On Windows: a job object.

## Only narrower

On Linux with a systemd user session, an inside proc that can reach the session gets a cgroup beside the outer one, not under it. Outer `mem` and `cpu` limits therefore do not count it. Without session access, it cannot apply `mem` or `cpu` at all. To preserve the outer limit, hide the session (`/run/user/<uid>`).
