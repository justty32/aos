This file contains main of the timer spec: connecting timer to agent; `add`, `rm`, `ls`; due, missed, and failed runs; log, busy agents, waking, and access.

# timer: main

← [timer](readme.md)

Request, where requests are accepted, end frame, "Programs to run later": see aos-spec/base/req. exec, "File names and lookup": see aos-spec/base. proc, `ctl stop`, log: see aos-spec/proc. The kernel's `kill`, `sleep`, `wake`, `X/kernel/procs`, `ls`: see aos-spec/proc/kernel. Event ids: see aos-spec/proc/hook. say, `--queue`, status, cwd, `AOS_AGENT_SELF`, `before_tool`, `started`, emit, park, "Carry on from the instance": see aos-spec/agent. Below, X is an agent's endpoint.

The shape of each call (its usage, flags and defaults) is what `X agent timer help` prints. [decl.json](decl.json) holds the read-only checks that X fits this spec, and `test/` the one that adds a real timer and waits for it (see aos-spec/base/decl). The rules below are what the calls mean.

## Where it runs

### Where timer accepts requests

timer is called as `X agent timer <subcommand>` (see "Order of words" in aos-spec/base). `X/agent` takes the same words without the leading `agent` (`X/agent timer <subcommand>`): the same call, written by the path of X's agent aspect folder (see "Two spellings of one call" in aos-spec/base/ext). Specs and examples write `X agent timer …`. Keep everything under `X/agent/timer/`; list storage is up to the implementation.

### The timer proc

timer is part of the agent itself, not another endpoint, and has no `ctl`, `state`, or log of its own. Whether it runs in a proc of its own is up to the implementation.

- Do not record it in the kernel: it is not in `X/kernel/procs` or the kernel's `ls`, and the kernel's start, sleep, wake, and kill do not manage it.
- The agent answers requests for timer, at X or at `X/agent`, with its own end frame, without waiting for idle. How the agent reaches timer is up to the implementation; other paths are not guaranteed.

## Hooking up to agent

### timer is carried on

timer follows the agent's "Carry on from the instance": keep the list, numbering, each timer's schedule and schedule grid, missed-run policy (`--missed`), and last exit code. Also keep one-time timers not yet called. On restart, handle missed runs per "Missed". Timers from the source are the one exception (see below).

### Timers from the source

The agent's source folder S (see the branch source of aos-spec/agent) may list timers in `S/agent/timer/timers.json`. Each time timer starts, before it is ready, apply that file by name, so editing the file changes the timers from the next start:

- A timer the file names is added as `add` would add it at that moment, unless the list already holds that name from the file with the same definition: that one is kept as it is (its schedule grid, missed runs per "Missed", last exit code).
- A timer of that name added with `add` is replaced by the file's; other timers added with `add` are kept.
- A timer from the file that the file no longer names is removed.
- `rm` of a timer from the file is kept with the list: no later start adds it again, even with a changed definition. `rm` says so and how to get it back.
- `add --name` of it (any definition) forgets the `rm`; that timer counts as added with `add` (the file's replaces it at the next start, its `rm` is not kept). A name a file that is there drops is forgotten too. `add` without `--name` skips kept names.
- No file means no timers from the source. The format, and what to do when it is wrong, are in details.

### timer when agent stops and starts

- When the agent stops (`ctl stop`, kernel kill, sleep), stop timer first: no further runs come due, and calls in progress are killed. The whole stop follows "Answer pending calls before stopping" in aos-spec/proc and the kernel's kill (at most 5 seconds).
- On every start, the first start included, no run begins before `started` is sent.
- Hold an `X agent timer …` request received before timer is ready (for example from a `started` hook), then answer it once timer is ready.

### When the timer proc crashes

When timer cannot run, `X agent timer …` returns non-zero with an English explanation on stdout, and the agent's status carries a warning. When it stops trying is up to the implementation.

### When the agent is gone

If the agent is gone (for example after `kill -9`), timer makes no more calls and nothing of it remains running.

## Subcommands

### timer add

`add` runs `<target> [argv...]` once each time it is due (exec); this string is written per "Programs to run later" in aos-spec/base/req. Save add's stdin and pass it unchanged as stdin on each run (see details). Exit code 0 means added.

- `--every D`: call every D, first after D. `--after D`: call once after D. `--at T`: call once at T; with `--every D`, call every D starting at T.
- A run that takes longer than `-t` allows is killed and counts as a failure.
- Names follow event id rules. Without a name, assign `t1`, `t2`, …, continuing without reuse. A name clash causes failure.

For D, T, and `<target>`, see details.

### timer rm and ls

- `rm <name>`: remove the timer without killing a call in progress. If the name does not exist, return a non-zero exit code and explain in English on stdout.
- `ls`: what the columns hold is in details.

## Due, missed, failed

### Due

A timer runs at most 1 second late.

- Remove a one-time timer from the list as soon as it is called, without waiting for the target to finish. If the agent stops while the target is still running, that run is lost and not made up.
- If a timer comes due before its previous call finishes, skip this run. Different timers run independently without waiting for one another.
- Run the target in the agent's current cwd, adding `AOS_AGENT_SELF` (as for tools) and `AOS_TIMER`=the name to env.
- Do not keep the target's stdout. Only the exit code decides success: 0 means success; anything else means failure.
- A due call does not go through `before_tool`. To block it, block add.

### Missed

If timer is not running when a run is due (the agent is stopped or asleep, the machine sleeps, the clock is set back), follow the `--missed` policy given to add:

- `once`: on return, make up one run regardless of how many were missed. Then schedule the next run on the original schedule grid.
- `skip`: make up no runs; schedule the next on the original schedule grid.
- One-time timers ignore `--missed`: however overdue, make up one run, then remove them.

For a call on every agent start, use a hook on `started`, not timer. The implementation defines how late counts as missed.

### Failure

On failure (non-zero exit code, cannot be called, timeout), do not retry; wait for the next scheduled run. For "cannot be called", see "Cannot be called, and ran and failed" in aos-spec/base/req. Use emit to send `timer_failed` with JSON content: `"agent"`, `"name"`, `"target"`, `"exit"`, and `"output"` (the last lines of stdout). `"target"` prints the unreplaced form, like the target column of `ls`. When it cannot be called, `"exit"` is null and `"output"` explains why in English.

## log, busy agent, waking, who can use it

### timer's log

timer keeps no log of its own: its lines go into the agent's `X/log`, per "Format" in the log of aos-spec/proc. Keep target output and saved add stdin out of the log.

### Calls go on when agent is busy

timer keeps calling while the agent is busy or paused. A say call follows the agent's "How many messages a round takes": add the message before the next llm call. To answer it separately, include `--queue` in argv.

With a parked round, a say from a due timer starts a new round per agent's park rules, without merging into the parked round.

### It cannot wake itself

While the agent is stopped or asleep, its timer is stopped too and cannot wake it. To wake it at a set time, add a timer on its managing agent (example in details).

If its manager is not an agent (it is at the top or under a kernel that is not an agent), nothing in aos can wake it on a schedule.

### Who can use timer

Anyone who can say to the agent can use timer, as with agent's emit.
