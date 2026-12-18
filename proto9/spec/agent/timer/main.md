This file contains main of the timer spec: connecting the timer proc to agent; `add`, `rm`, `ls`; due, missed, and failed runs; log, busy agents, waking, and access.

# timer: main

← [timer](readme.md)

Request, where requests are accepted, end frame, "Programs to run later": see aos-spec/base/req. exec, "File names and lookup": see aos-spec/base. proc, `ctl stop`, log: see aos-spec/proc. The kernel's `kill`, `sleep`, `wake`, `X/kernel/procs`, `ls`: see aos-spec/proc/kernel. Event ids: see aos-spec/proc/hook. say, `--queue`, status, cwd, `AOS_AGENT_SELF`, `before_tool`, `started`, emit, park, "Carry on from the instance": see aos-spec/agent. Below, X is an agent's endpoint.

## Where it runs

### Where timer accepts requests

timer is called as `X agent timer <subcommand>` (see "Order of words" in aos-spec/base). `X/agent` takes the same words without the leading `agent` (`X/agent timer <subcommand>`): the same call, written by the path of X's agent aspect folder (see "Two spellings of one call" in aos-spec/base/ext). Specs and examples write `X agent timer …`. Keep everything under `X/agent/timer/`; list storage is up to the implementation.

### The timer proc

The agent starts its own proc to run timer. This is part of the agent itself, not another endpoint, and has no `ctl`, `state`, or log of its own.

- Do not record it in the kernel: it is not in `X/kernel/procs` or the kernel's `ls`, and the kernel's start, sleep, wake, and kill do not manage it.
- Requests for timer, at X or at `X/agent`, first reach the agent, which forwards them and replaces the end frame with its own, without waiting for idle. The connection between timer and agent is up to the implementation; other paths are not guaranteed.

## Hooking up to agent

### timer is carried on

timer follows the agent's "Carry on from the instance": keep the list, numbering, each timer's schedule and schedule grid, missed-run policy (`--missed`), and last exit code. Also keep one-time timers not yet called. On restart, handle missed runs per "Missed".

### timer when agent stops and starts

- When the agent stops (`ctl stop`, kernel kill, sleep), stop timer first: no further runs come due, and calls in progress are killed. The whole stop follows "Answer pending calls before stopping" in aos-spec/proc and the kernel's kill (at most 5 seconds).
- On restart, first become able to accept messages, then send `started`, then start timer. On the first start too, start timer only after sending `started`.
- Hold an `X agent timer …` request received before timer is ready (for example from a `started` hook) in the agent, then forward it once timer is ready.

### When the timer proc crashes

If the timer proc crashes, the agent restarts it. After three consecutive startup failures, stop trying and put a warning in status. Then `X agent timer …` returns non-zero with an English explanation on stdout.

The implementation defines startup failure. Reset the consecutive failure count when the agent stops and starts again.

### When the agent is gone

If the agent is gone (for example after `kill -9`), the timer proc ends by itself instead of remaining and making calls.

## Subcommands

### timer add

`add [--name N] [-t S] [--missed once|skip] (--every D | --after D | --at T [--every D]) -- <target> [argv...]`: run `<target> [argv...]` once when due (exec); this string is written per "Programs to run later" in aos-spec/base/req. Save add's stdin and pass it unchanged as stdin on each run. Exit code 0 means added; the last line of stdout is the name.

- `--every D`: call every D, first after D. `--after D`: call once after D. `--at T`: call once at T; with `--every D`, call every D starting at T.
- `--missed`: whether to make up missed runs (see "Missed"). `once` makes up one run; `skip` makes up none. Default `once`.
- `-t S`: wait at most S seconds per run, default 60. On timeout, kill the run and count it as a failure.
- Names follow event id rules. Without a name, assign `t1`, `t2`, …, continuing without reuse. A name clash causes failure.

For D, T, and `<target>`, see details.

### timer rm and ls

- `rm <name>`: remove the timer without killing a call in progress. If the name does not exist, return a non-zero exit code and explain in English on stdout.
- `ls`: one timer per line; columns in details. `-j`: one JSON per line.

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

For a call on every agent start, use a hook on `started`, not timer. The implementation defines how late counts as missed. (While timer keeps running, it cannot distinguish machine sleep from a clock set back; it only sees lateness.)

### Failure

On failure (non-zero exit code, cannot be called, timeout), do not retry; wait for the next scheduled run. For "cannot be called", see "Cannot be called, and ran and failed" in aos-spec/base/req. Use emit to send `timer_failed` with JSON content: `"agent"`, `"name"`, `"target"`, `"exit"`, and `"output"` (the last few lines of stdout). `"target"` prints the unreplaced form, like the target column of `ls`. When it cannot be called, `"exit"` is null and `"output"` explains why in English.

## log, busy agent, waking, who can use it

### timer's log

Keep no separate log. Connect the timer proc's stderr to the agent's stderr, recorded in the agent's `X/log`. Write lines as `<time> timer: <one sentence>` (per "Format" in the log of aos-spec/proc).

Record only failures, skips, missed runs (made up or not), and timer's own start and stop, not successes. Keep target output and saved add stdin out of the log.

### Calls go on when agent is busy

timer keeps calling while the agent is busy or paused. A say call follows the agent's "How many messages a round takes": add the message before the next llm call. To answer it separately, include `--queue` in argv.

With a parked round, a say from a due timer starts a new round per agent's park rules, without merging into the parked round.

### It cannot wake itself

While the agent is stopped or asleep, its timer is stopped too and cannot wake it. To wake it at a set time, add a timer on its managing agent (example in details).

If its manager is not an agent (it is at the top or under a kernel that is not an agent), nothing in aos can wake it on a schedule.

### Who can use timer

Anyone who can say to the agent can use timer, as with agent's emit.
