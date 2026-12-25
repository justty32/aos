This file contains the details of the kernel spec for starting again: edge cases of some rules in main-restart.md; each section uses the corresponding rule's heading from main.

# kernel: details (starting again after a stop)

← [kernel](readme.md)

X is the kernel's endpoint, and P is the instance of a proc under it.

## Kept after stopping

When saving the registry list is switched off (see the branch [registry.md](registry.md)), the registry list is kept only for the current kernel run. After restarting, the kernel does not know the proc: `ls` does not list it, and `start` and `rm --kill` cannot find it. The instance folder stays on disk; the kernel does not touch it.

## Where the list and state are stored

When saving the registry list is switched off (see the branch [registry.md](registry.md)), the registry list and state live only in the kernel's memory; no file is written or read.

## When the kernel stops and starts again

When the kernel restarts, it takes back a proc still recorded as `running` if it can identify the live process from the earlier run. The proc stays `running` with the same `since`; the kernel neither starts it again nor kills it at startup, whatever its `--boot-behavior` says. The kernel manages it like any other running proc for `kill`, `sleep`, `kill --if-since`, and kernel shutdown.

When a proc taken back ends on its own, the kernel cleans up as usual and records `stopped` with `by` set to `self` (`sleeping` when `--end-behavior` starts it again). It leaves out `exit` because it cannot read the exit code of a process it did not start. It tells an orderly stop by the proc's own `state` file: present when taken back, and gone or saying `stopping` once it ended; then it records `clean` (see [ls.md](ls.md)). It does not record it for a proc shut in. If other processes are still alive on the instance after it ends, the kernel lists them in its log, and `start` and `wake` fail while they live. Procs under that instance do not count when it is itself a kernel: `start` works, and it takes them back (see "A kernel under a kernel").

When the lists of a proc shut in cannot be applied, the kernel tries again:

- Kernels of one tree wake their procs side by side. A list may name a path that exists only once another kernel's proc runs, such as the sock of a service.
- The first try is made with the other procs, in their order. The later ones hold up nothing: not the other procs, not `started` of an agent that carries the kernel.
- The lists are read again at each try. How often is up to the implementation; it tries for at least 5 minutes.
- It stops for a proc that is no longer `sleeping`, that ran in between, or that is set to `--boot-behavior stay`, and for all when the kernel stops.
- One line in the kernel's log tells of the first failure, of another reason, and of the end; `ls -j` shows the reason as `unwoken`.
- Only this failure is tried again. After any other, and after the last try, the proc stays as it is until `wake`, `start`, or the kernel's next start.

A start that fails before the proc runs (a missing or not executable target, a missing cwd, ...) never changes its state, whether a waking kernel, `start`, `wake` or `--end-behavior` asked.

A proc that a starting kernel wakes and that ends by itself soon after, neither with exit code 0 nor told to by a signal, and before it takes requests, did not wake: it stays `sleeping`, with `by` `self`. How soon is up to the implementation. An `--end-behavior` that asks for another start goes first. After a `start` or `wake` that someone called it is `stopped`.

Told to stop by SIGTERM, "just before" is at most 1 second. A logout, or a scope being stopped, signals all processes at once in no set order, so a proc may end before its kernel has heard: it counts when it ended with exit `SIGTERM` within that second. One that someone killed on its own stays `stopped`, as does one left `stopped` because its `--end-behavior` tries were used up. This holds for an agent that carries the kernel domain too.

An implementation may end a proc shut in when its kernel is gone (ours does). When the restarted kernel still finds such a proc alive, it is about to end: once it has, the kernel records `sleeping` instead of `stopped` and, unless `--boot-behavior stay`, starts it again.

A proc still recorded as `running` whose old process is gone is recorded `sleeping` and treated as those are (with `--boot-behavior stay` it is not started). Before starting a proc, first make sure the old process is gone. If the kernel finds an old process alive but cannot take it back (for example, it knows it only by `P/.sock`), these rules apply:

- If the old process at the same endpoint is still alive, do not start a second one or kill the old one. That start counts as failed: record `sleeping` and write one English sentence in the kernel's log.
- Later `start` or `wake` calls fail the same way while the old process is alive: return a non-zero exit code and explain in English on stdout.
- `kill` and `rm --kill` on that proc fail the same way while the old process is alive: return a non-zero exit code, change nothing (the proc keeps its state, its instance is not deleted), and say on stdout which old process is alive. `kill` on it would not stop it, and `rm --kill` would delete the instance of a live process.
- How to check whether the old process is there is up to the implementation.

On Windows, a proc ends with its kernel (a job object), so nothing is left to take back: a platform difference.

When saving the registry list is switched off (see the branch [registry.md](registry.md)):

- After restarting, the kernel does not know earlier procs and wakes none of them, whether they were recorded as `sleeping` or still recorded as `running`. Their instance folders stay; the kernel does not touch them.
- When the kernel dies before cleaning up, for example from `kill -9`, any procs it started that are still alive are unknown to it after restart and out of its reach. It writes in its log the processes still alive under `X/kernel/procs/`, but does not take them back, clean them up, or kill them, and `ls` does not list them. People must stop them themselves.

## Cleanup when a proc ends

Ending includes stopping by itself, being killed by `kill` or `sleep`, being killed when the kernel stops, crashing, or being killed by force by someone else (for example SIGKILL).

Remove these entries, looking only at these two levels:

```
P/.sock          P/.in          P/.out
P/<name>.sock    P/<name>.in    P/<name>.out
P/<name>/.sock   P/<name>/.in   P/<name>/.out
```

- Do not touch entries under `P/kernel/procs` (belonging to procs it started).
- The kernel does not remove a domain's own state file (for example `P/<domain>/status`): whoever writes it removes it. On a normal stop, the writer removes it; anything left after a SIGKILL or similar event is not handled. If `P/state` is absent, do not trust the domain's state file.
- `kill` and `sleep` wait for the proc to end per "kill lets it stop itself first" (at most 5 seconds; longer for a proc that is itself a kernel), then clean up, and answer only after cleanup.

## The kernel dies before cleaning up

Starting procs still recorded as `running`, and taking back live ones, is not cleanup.

## A kernel under a kernel

- What starts it may also be an agent that carries the kernel domain (see the branch [as-kernel.md](as-kernel.md)).
- What starts it opens and connects its log per `--log` (see the branch [log.md](log.md)); if no log is given, there is none, and the proc does not open its own.
- When its own saving of the registry list is switched off (see the branch [registry.md](registry.md)), it does not know earlier procs when `start`ed or `wake`d by the level above, and none under it wake. The chain downward breaks there.
- When a kernel under another ends without putting its procs to sleep, the kernel above writes one log line listing what is still alive under that instance. It does not kill them. Starting the lower kernel again lets it take back its own procs as described in "When the kernel stops and starts again".
