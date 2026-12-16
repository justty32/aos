This file contains the details of the kernel spec: edge cases of some rules in main (main.md, main-restart.md); each section uses the corresponding rule's heading from main.

# kernel: details

← [kernel](readme.md)

X is the kernel's endpoint, and P is the instance of a proc under it.

## exec

- stdout may contain more; only the last line is specified.
- Finishing the reply means printing the proc id on the last line, followed by the end frame (see "Exit codes and frames" in aos-spec/base/req).
- When `<target>` is a folder, find the exec metatable per "File names and lookup" in aos-spec/base, using `AOS_MTPP` from the kernel's own env.
- `AOS_PROC_SELF` is an absolute path chosen by the kernel. The kernel spec adds it; it is not part of the default behavior of the base operation exec.
- The kernel never gives a target argv. A target that is a folder, run by someone with the single word `help`, becomes no proc: it prints how it is started and ends with exit code 0 (see "A folder run with help only prints" in aos-spec/base).
- When the kernel starts a proc (`exec`, `start`, `wake`, or waking on restart), env does not carry `AOS_MT_BUSY` (see "Recursion guard" in aos-spec/base).
- More exec flags: `--cwd`, `--name`, `--env` in the branch [exec.md](exec.md); `--log` in the branch [log.md](log.md).

## target exits right after start

- The kernel decides how soon an exit counts as exiting right after start.
- If the proc does not count as started, its instance (P, including the log) is not kept.

## AOS_KERNEL

- Also carried by `start` and `wake` when starting again.
- Like `AOS_PROC_SELF`, the kernel spec adds it; it is not part of the default behavior of the base operation exec.

## kill lets it stop itself first

- How the proc is told to stop is up to the implementation, for example by sending SIGTERM. Killing by force means, for example, sending SIGKILL. On a system without signals (Windows), for example: send it the request `ctl stop`; kill by force with the system's call that ends a process.
- `sleep` (which kills the same way as `kill`) and killing the procs still running in "When the kernel stops and starts again" also follow this rule.
- When the proc being killed is itself a kernel, 5 seconds is not enough: before ending, it first kills the procs under it per this rule. How long it gets is up to the implementation, but must be long enough to kill those under it and then end; kill it by force only if it has not ended by then. This covers two kinds of kernel: "A kernel under a kernel", and an agent that carries the kernel domain (see the branch [as-kernel.md](as-kernel.md)).
- Exit code and output follow "kill". Thus `kill` can take a little over 5 seconds to answer; when the proc being killed is itself a kernel, it waits longer per the point above.

## Commands do not print to stderr

This rule governs the commands' replies. The kernel's long-running process logging to its own stderr does not break this rule; see "Where the content comes from" in the log of aos-spec/proc.

## add and rm

An object with only `.exec` (runnable, but not accepting requests) is not accepted: return a non-zero exit code and explain in English on stdout that it does not accept requests. Start such an object as a proc with `exec`.

## ls

To get only part at a time, or details for each proc, use `-c`, `-p`, `-j`; see the branch [ls.md](ls.md).

## procs

The kernel replaces the proc's end frame with its own (see "Exit codes and frames" in aos-spec/base/req).

## An exec-started instance lives here

The underlying storage location is up to the implementation; the spec does not fix it. For example, it may live directly in this folder; with FUSE, it may also map directly to `/proc/<PID>`.

## Kept after stopping

When saving the registry list is switched off (see the branch [registry.md](registry.md)), the registry list is kept only for the current kernel run. After restarting, the kernel does not know the proc: `ls` does not list it, and `start` and `rm --kill` cannot find it. The instance folder stays on disk; the kernel does not touch it.

## Where the list and state are stored

When saving the registry list is switched off (see the branch [registry.md](registry.md)), the registry list and state live only in the kernel's memory; no file is written or read.

## When the kernel stops and starts again

Procs still recorded as `running` on the registry list (not cleaned up in time on the previous run) are also started as usual when the kernel restarts, together with those recorded as `sleeping`.

Before starting them as usual, first make sure the old process is gone:

- If the old process at the same endpoint is still alive, do not start a second one or kill the old one. That start counts as failed: record `sleeping` and write one English sentence in the kernel's log.
- Later `start` or `wake` calls fail the same way while the old process is alive: return a non-zero exit code and explain in English on stdout.
- How to check whether the old process is there is up to the implementation.

When saving the registry list is switched off (see the branch [registry.md](registry.md)):

- After restarting, the kernel does not know earlier procs and wakes none of them, whether they were recorded as `sleeping` or still recorded as `running`. Their instance folders stay; the kernel does not touch them.
- When the kernel dies before cleaning up, for example from `kill -9`, any procs it started that are still alive are unknown to it after restart and out of its reach. It does not clean them up or kill them, and `ls` does not list them. People must stop them themselves.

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
- Timing: a proc is a child process started by the kernel, so the kernel knows at once when it ends.
- `kill` and `sleep` wait for the proc to end per "kill lets it stop itself first" (at most 5 seconds; longer for a proc that is itself a kernel), then clean up, and answer only after cleanup.

## The kernel dies before cleaning up

Starting procs still recorded as `running` as usual, as specified in the details of "When the kernel stops and starts again", is starting, not cleanup.

## A kernel under a kernel

- What starts it may also be an agent that carries the kernel domain (see the branch [as-kernel.md](as-kernel.md)).
- What starts it opens and connects its log per `--log` (see the branch [log.md](log.md)); if no log is given, there is none, and the proc does not open its own.
- When its own saving of the registry list is switched off (see the branch [registry.md](registry.md)), it does not know earlier procs when `start`ed or `wake`d by the level above, and none under it wake. The chain downward breaks there.
