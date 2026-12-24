This file contains the details of the kernel spec: edge cases of some rules in main.md, and what each command does to each kind of proc; each section uses the corresponding rule's heading from main. The details of main-restart.md are in [main-detail-restart.md](main-detail-restart.md).

# kernel: details

← [kernel](readme.md)

X is the kernel's endpoint, and P is the instance of a proc under it.

## Success and failure

What each command does to each kind of proc under the kernel. The `running`, `stopped`, and `sleeping` columns are procs started by exec, by the state the kernel records.

| Command | `running` | `stopped` | `sleeping` | Added | No such proc id |
|---|---|---|---|---|---|
| `start` | Fails | Starts again | Starts again | Fails | Fails |
| `wake` | Fails | Fails | Starts again | Fails | Fails |
| `kill` | Kills it, records `stopped` | Fails | Records `stopped` instead | Tells it to stop | Fails |
| `sleep` | Kills it, records `sleeping` | Fails | Fails | Fails | Fails |
| `rm` | Refused | Refused | Refused | Removes the link | Fails |
| `rm --kill` | Kills it, then deletes the instance | Deletes the instance | Deletes the instance | Removes the link, then tells it to stop | Fails |
| `rm --mv` | Refused | Moves the instance | Moves the instance | Refused | Fails |
| `set` | Refused | Changes what it keeps | Changes what it keeps | Refused | Fails |
| `procs` | Passes the request on | Passes it on, plus a note | Passes it on, plus a note | Passes the request on | 127 |

- Fails, Refused: a non-zero exit code, explained in English on stdout. On success, `start`, `wake`, `kill`, `sleep`, and all forms of `rm` return exit code 0 with empty stdout. For `set`, see the branch [set.md](set.md).
- `kill` on a sleeping proc: it is no longer running, so there is nothing to kill; the kernel only records it as `stopped` instead. When the kernel starts again, it does not wake it.
- `kill` on an added proc: send it the request `ctl stop` and wait at most 10 seconds for the reply; if it answers 0, return 0. Do not wait for it to finish stopping and do not kill it by force; the kernel does not record its state either. If the request is not delivered or it does not answer 0, return a non-zero exit code and explain in English on stdout.
- `rm --kill` kills a `running` proc per "kill lets it stop itself first".
- `rm --kill` on an added proc: first remove the link and take it off the registry list, then send it the request `ctl stop` and wait at most 10 seconds for the reply. If it does not answer 0 (or does not answer in full), return a non-zero exit code and explain in English on stdout; it is off the registry list all the same.
- `procs` finds that proc's entry per "Two ways to send a request" in aos-spec/base/req, so a proc with only `.in`/`.out` is reached too.
- `procs` on a stopped or sleeping proc: its entries were removed (see "Cleanup when a proc ends"), so the request is not delivered, and the exit code is the 127 given on the caller's side. The kernel adds one English line on stdout saying that the proc is stopped or sleeping and that `start` runs it again.

## exec

- stdout may contain more; only the last line is specified.
- Finishing the reply means printing the proc id on the last line, followed by the end frame (see "Exit codes and frames" in aos-spec/base/req).
- When `<target>` is a folder, find the exec metatable per "File names and lookup" in aos-spec/base, using `AOS_MTPP` from the kernel's own env.
- `AOS_PROC_SELF` is an absolute path chosen by the kernel. The kernel spec adds it; it is not part of the default behavior of the base operation exec.
- The kernel gives a target no argv but the arguments given to `exec`. A target that is a folder, run by someone with the single word `help`, becomes no proc: it prints how it is started and ends with exit code 0 (see "A folder run with help only prints" in aos-spec/base).
- Exit code 0 means the process has started and is still alive when `exec` answers. It does not guarantee that `P/.sock` is open yet: whoever sends it requests waits for `P/.sock` to appear, or tries again when it cannot connect. The same goes for `start` and `wake`.
- When the kernel starts a proc (`exec`, `start`, `wake`, or waking on restart), env does not carry `AOS_MT_BUSY` (see "Recursion guard" in aos-spec/base).
- More flags: `--cwd`, `--name`, `--env`, `--boot-behavior`, `--end-behavior`, `--grace-wait`, and arguments in the branch [exec.md](exec.md); `--log` in the branch [log.md](log.md).

## target exits right after start

- The kernel decides how soon an exit counts as exiting right after start.
- For `exec`, the proc does not count as started, and its instance (P, including the log) is not kept.
- `start` and `wake` behave the same way: a non-zero exit code, stdout explains per this rule, and with `--log` the last lines of the log are included (see the branch [log.md](log.md)). The difference is that the proc stays on the registry list, its instance is kept, and it is recorded as `stopped`. For `start`, the explanation adds that it is kept and can be started again with `start` or deleted with `rm --kill`.

## AOS_KERNEL

- Also carried by `start` and `wake` when starting again.
- Like `AOS_PROC_SELF`, the kernel spec adds it; it is not part of the default behavior of the base operation exec.

## kill lets it stop itself first

- How the proc is told to stop is up to the implementation, for example by sending SIGTERM. Killing by force means, for example, sending SIGKILL. On a system without signals (Windows), for example: send it the request `ctl stop`; kill by force with the system's call that ends a process.
- `sleep` (which kills the same way as `kill`) and killing the procs still running in "When the kernel stops and starts again" also follow this rule.
- `--grace-wait` gives a proc its own wait.
- When the proc being killed is itself a kernel, 5 seconds is not enough: before ending, it first kills the procs under it per this rule. Its default is up to the implementation, but must be long enough to kill those under it and then end; kill it by force only if it has not ended by then. This covers two kinds of kernel: "A kernel under a kernel", and an agent that carries the kernel domain (see the branch [as-kernel.md](as-kernel.md)).
- Exit code and output follow "kill". Thus `kill` can take a little over that wait to answer.

## Commands do not print to stderr

This rule governs the commands' replies. The kernel's long-running process logging to its own stderr does not break this rule; see "Where the content comes from" in the log of aos-spec/proc.

## add and rm

An object with only `.exec` (runnable, but not accepting requests) is not accepted: return a non-zero exit code and explain in English on stdout that it does not accept requests. Start such an object as a proc with `exec`.

## rm --mv

- The instance is moved to `<folder>` by one rename, so all or nothing. Bringing it back is not offered.
- Refused (as above), and nothing changed, when: the proc was added; it is `running`; a call on it has not finished replying; something under P is alive; P is not a folder; `<folder>` is relative (exit code 2), exists, has no parent folder, is on another file system, is where a kernel keeps instances (`.../kernel/procs/...`), or is inside a shut-in instance; or P has no record itself but is in a shut-in instance.
- `--mv` with `--kill` returns exit code 2.
- A kept shut-in instance stays marked: those outside go on treating it as shut in, and no link in it is followed.

## ls

To get only part at a time, or details for each proc, use `-c`, `-p`, `-j`; see the branch [ls.md](ls.md).

## procs

The kernel replaces the proc's end frame with its own (see "Exit codes and frames" in aos-spec/base/req).

The kernel passes the bytes on as they come, also from a proc shut in. Showing them safely on a terminal is up to the caller (see "Send and receive" in aos-spec/base/cmd).

## An exec-started instance lives here

The underlying storage location is up to the implementation; the spec does not fix it. For example, it may live directly in this folder; with FUSE, it may also map directly to `/proc/<PID>`.
