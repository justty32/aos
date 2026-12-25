This file is the second half of main of the kernel spec: registry list and state (what is kept after stopping, the state the kernel records and where it is stored, `ls -l`), starting again (`start`, `sleep`, `wake`, the kernel itself stopping and starting again), cleanup (when a proc ends, when the kernel dies before cleaning up), and nested kernels.

# kernel: main (starting again after a stop)

← [kernel](readme.md)

proc, state, `ctl stop`: see aos-spec/proc. Endpoint, the entries that accept requests: see aos-spec/base/req. `exec`, `kill`, `add`, `rm`, `ls`, proc id, `AOS_KERNEL`, `AOS_PROC_SELF`: see [main.md](main.md). Below, X is the kernel's endpoint, and P is the instance of a proc under it (`X/kernel/procs/<proc id>`).

## Registry list and state

### Kept after stopping

After a proc started by exec stops, `X/kernel/procs/<proc id>` and its contents are kept, and the proc stays on the registry list.

To delete it, use `rm --kill <proc id>`; for a stopped proc, this only deletes the instance.

`rm --kill` refuses while any process is still alive under the instance, for example a proc started by a kernel there that was cut off. The call returns a non-zero exit code and lists what is alive on stdout. Nothing is deleted, and the entry is kept, `stopped` if the call stopped it. When all of them belong to a kernel there, `start` the proc (that kernel takes back its own procs), `kill` it, and call `rm --kill` again. Otherwise (a detached child) end them yourself first; the message names the pids.

### Each proc's state

The kernel records a state for each proc started by exec:

| State | Meaning |
|---|---|
| `running` | Running |
| `stopped` | Stopped |
| `sleeping` | Asleep; woken automatically when the kernel starts again, unless `--boot-behavior stay`. Also one that ended by itself and is started again soon by `--end-behavior` |

After `kill`, it records `stopped`. A proc that ends by itself (`ctl stop`, a crash) is also recorded as `stopped`, unless its `--end-behavior` starts it again (see the branch [end-behavior.md](end-behavior.md)).

When the run ends, the kernel records `exit`, `ran`, and `by`. See [ls.md](ls.md) for these facts in `ls -j`.

### Where the list and state are stored

Where they are stored is up to the implementation; they are kept under `X/kernel/` (per "Wrap the endpoint's top level" in aos-spec/base/req).

### ls -l

`ls -l`: one proc per line, with TAB-separated columns, for most procs these three:

```
<proc id> TAB running|stopped|sleeping TAB <target>
```

A proc with an `--end-behavior` other than `stay` has a fourth column that says so in words:

```
on-failure: 1 of 3 restarts in 600 s
on-failure: gave up after 3 restarts
```

Its words are for people; programs read `ls -j`. Control characters in the target show as `?`.

`ls` without `-l` follows "ls": one proc id per line; stopped and sleeping procs are listed too.

### Added procs in ls -l

For an added proc, the second column of `ls -l` is `added`. The second column is therefore one of `running`, `stopped`, `sleeping`, `added`.

- The kernel does not record a state for added procs: "Each proc's state" covers only procs started by exec. Their starting and stopping are not the kernel's business.
- Listing does not touch them either: it does not read their `P/state` or call them.
- For an added proc's actual state, read its `P/state` yourself (see "state" in aos-spec/proc).

## Starting again

### start

`start <proc id>`: start the proc again using its existing instance. The proc id and instance stay the same; the target and startup method follow the original exec. This works for `stopped` and `sleeping`.

The exit code and one-second reply limit follow "exec"; on success, stdout is empty.

Both `start` and `wake` refuse a staging entry. Return exit code 1 and print `<id> is being written (staging): kernel rename publishes it` on stdout.

### start --if-since

`start --if-since <since> <proc id>` starts a stopped or sleeping exec proc only if its recorded `since` equals the given value. Check and start under the same hold so no other call can change the entry between them.

If either condition fails, change nothing and return exit code 1 under "Success and failure". Explain the refusal on stdout; if `since` is absent or different, say that it differs.

### sleep and wake

- `sleep <proc id>`: kill the proc now (the same way as `kill`) and record `sleeping`. During a `kill` of that proc it waits, then fails: the proc stays `stopped`.
- `wake <proc id>`: wake a `sleeping` proc, the same way as `start`. For a proc that is not `sleeping`, return a non-zero exit code; use `start` for a stopped proc.

### start, sleep, wake only for exec-started procs

- For an added proc, return a non-zero exit code. Its starting and stopping are not the kernel's business.
- `start` or `wake` on a running proc, or `sleep` on an already stopped proc, returns a non-zero exit code.
- On failure, stdout explains in English.

### When the kernel stops and starts again

- When the kernel stops, it kills all procs still running and records `sleeping`.
- Told to stop by a signal (SIGTERM), a kernel counts every proc it started that ends by itself from then on as put to sleep by this stop: `sleeping`, `by` `shutdown`. So does one the same signal ended just before. `ctl stop` changes nothing here, and a proc it `kill`ed stays `stopped`.
- A start that fails before the proc runs (its target or cwd is not there, ...) leaves its state as it was: a `sleeping` proc is tried again at the kernel's next start. `ls -j` shows why as `unwoken`.
- When the kernel starts again, it automatically wakes those recorded as `sleeping`. `--boot-behavior` changes this for a proc (see "exec --boot-behavior" in the branch [exec.md](exec.md)): `wake` is the default, `stay` leaves it `sleeping`, `always` also starts it when it is `stopped`.
- A proc shut in whose lists cannot be applied at that moment ("Shutting in again on a start after a stop" in the kernel branch of aos-spec/proc/ns) stays `sleeping`, and the kernel tries it again for a while. See details.

When the kernel dies before cleaning up (for example when killed by `kill -9`), it does not separately clean up what its procs left behind; see "The kernel dies before cleaning up".

## Cleanup

### Cleanup when a proc ends

As soon as a proc started by exec ends, the kernel removes the entries that accept requests left on its instance P (for the entries, see "Two ways to send a request" in aos-spec/base/req), along with `P/state` ("state" in aos-spec/proc: an ended proc leaves no state).

- At the `.sock` names, go by the name, not the file type: remove a unix socket or a regular file, since a sock can be a regular file (the pointer file in "sock" in the details of aos-spec/base/req). At the `.in` and `.out` names, remove only FIFOs. Leave folders and links alone. `P/state` is a regular file and is removed anyway.
- Clean up first, then record `stopped` or `sleeping`.
- A proc that stopped normally has already removed these itself; if the kernel finds nothing, that is fine and not an error.

### Added procs are not cleaned up

For an added proc, starting and stopping are not the kernel's business, and the kernel does not clean up for it.

### The kernel dies before cleaning up

When the kernel itself dies before cleaning up, what its procs left behind stays. The kernel does not sweep for it separately when it starts again.

## Nested kernels

### A kernel under a kernel

A kernel can itself be started by another kernel with exec, becoming a proc under it: per "exec", with no argv, and with `AOS_PROC_SELF` as its own endpoint.

- It answers the calls aos-spec/proc requires: `ctl stop`, `state` (`status`), `log`. So does the top-level kernel.
- The `AOS_KERNEL` its procs get is its own endpoint.
- Being `kill`ed or `sleep`ed by the level above, or receiving its own `ctl stop`, is "when the kernel stops": it first kills those still running, records `sleeping`, and then ends.
- Being `start`ed or `wake`d by the level above is "when the kernel starts again": it wakes its procs as in "When the kernel stops and starts again", level by level downward.
