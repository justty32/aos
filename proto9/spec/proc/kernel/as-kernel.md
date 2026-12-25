This file covers the "as-kernel" branch of the kernel spec: level X carries one more domain, kernel; an agent that carries it is also a kernel, and the child agents it starts sit under it; details are at the end.

# kernel: as-kernel

← [kernel](readme.md)

agent: see aos-spec/agent. `ext`, sibling domains, the meta of the source folder: see aos-spec/base/ext. Below, X is that agent's endpoint.

## How to carry it

kernel is a sibling domain at level X (see "Each level manages its own" in aos-spec/base/ext), not an extension of agent. Any level can carry it; there is no precondition.

- If the top-level meta of the source folder lists `kernel` (see "What to write in the source folder" in aos-spec/base/ext), it is carried from the start.
- While running, `X ext add kernel` adds it immediately (see "Add now: add" in aos-spec/base/ext), without a restart.

The running instance of an agent that carries kernel also follows the kernel spec:

- It accepts requests at the same paths as a kernel (see "Where it accepts requests" in main). `X/kernel` is X's kernel aspect folder: it opens `X/kernel/.sock` and has no `X/kernel/.exec`; on removal `X/kernel/.sock` is taken away (see "Two spellings of one call" in aos-spec/base/ext).
- The child agents (or any procs) it starts sit at `X/kernel/procs/<proc id>`, that is, `$AOS_AGENT_SELF/kernel/procs/<proc id>`.
- The `AOS_KERNEL` its procs get is its own endpoint.
- When the agent stops, the procs it started stop with it. This is "when the kernel stops" in "When the kernel stops and starts again" in main: kill those still running, record `sleeping`, and wake them when the agent starts again.

## One more step when stopping and starting again

Add one step to each of the agent spec's stopping and restarting sequences:

- When the agent stops (`ctl stop`, `kill` by a kernel, `sleep`), first stop the timer, then stop the procs it started per "How to carry it".
- On restart, become able to receive messages, wake the procs it started, send `started`, then start the timer. Thus `started` is sent only after those procs are woken.

## Remove

While running, `X ext rm kernel` removes it immediately (see "Remove now: rm" in aos-spec/base/ext), without a restart; the agent keeps running.

- This acts as "when the kernel stops" in "When the kernel stops and starts again" in main: stop accepting kernel requests, kill the procs it started that are still running, and record `sleeping`.
- A start planned by `--end-behavior` is off, and the count begins again, as when the kernel itself stops.
- Keep `X/kernel/` (the registry list and each proc's instance); do not delete it. Added procs are not affected.
- Adding it back with `X ext add kernel` is "when the kernel starts again": the registry list stays as before, procs recorded as `sleeping` wake automatically, and `stopped` procs stay stopped.

## Its procs are cleaned up the same way

An agent that carries the kernel domain is also a kernel: the procs it started are handled the same way, per "Cleanup when a proc ends", "Added procs are not cleaned up", and "The kernel dies before cleaning up" in main.

## Details

### How to carry it

The switch for saving the registry list (see the branch [registry.md](registry.md)) is in `X/kernel/conf.json`. Read it when the agent's kernel part comes into being: when the agent starts up already carrying kernel, or on the first `X ext add kernel` while running.

When saving is switched off (`{"registry": "off"}`), the agent does not know the procs it started earlier after it restarts, and wakes none of them. Their instance folders stay under `X/kernel/procs/`.

### One more step when stopping and starting again

The whole stop follows "Answer pending calls before stopping" in aos-spec/proc and "kill lets it stop itself first" in main: each proc the agent started gets at most 5 seconds, and a proc that is itself a kernel gets longer per that rule. The agent is itself a kernel too; when killed, it gets longer per the same rule, not just 5 seconds.

### Remove

- Killing follows "kill lets it stop itself first" in main, so `X ext rm kernel` can take up to a little over 5 seconds; when a proc it started is itself a kernel, wait longer per that rule.
- After removal, the `AOS_KERNEL` its tools get reverts to the kernel that manages the agent (the value it got at start; see "AOS_KERNEL" in main); if there is none, none is given.
- If the agent stops and starts again after removal, it does not carry kernel; `X/kernel/` stays, and the procs there are not woken. They wake only when kernel is added again.

When saving the registry list is switched off (see the branch [registry.md](registry.md)):

- If `rm` is followed by `add` during the same run, the registry list in memory stays as before, and procs recorded as `sleeping` wake as usual.
- If the agent stops and starts again after removal, then kernel is added again, the registry list is empty, and none of the earlier procs wake.
