This file is the "mem" branch of the standard eca kernel's implementation file: the memory limit of each CLI and what it starts, how the agent is told of kills, how it goes with a `mem` or `cpu` cap that is there already, and when it cannot be set; details are at the end.

# kernel: the memory limit of a CLI

← [implementation](readme.md)

Nothing here is required by the spec. `limits.json`, `"cost"`, `"who"`, `"per"`, `"max"`, `"then"`, `limit set`: see [main.md](main.md) in this folder and aos-spec/impl/std/limit. eca-run, the scope of a CLI: see the branch [run.md](run.md). Below, K is the endpoint of the eca kernel, and X the agent's endpoint in `AOS_AGENT_SELF`.

## The memory limit of a CLI

The scope of each CLI has a memory limit, 8G unless `limits.json` says otherwise, and no swap. It covers the CLI and everything the CLI starts. Past it, the system kills the biggest process in that scope; the others, the CLI too, go on.

A limit in `limits.json` with `"then": "kill"` sets it:

| Key | Value |
|---|---|
| `"cost"`, `"per"` | `"mem"`, `"now"` |
| `"who"` | `"each"`: every caller, each its own; or one name (as given with `--from`): only that one. `"all"` is another limit, on all ecas together: see the branch [total.md](total.md) |
| `"max"` | A size as `mem` in aos-spec/proc/ns (`"8G"`, or a number of bytes), or `null`: no limit |
| `"cli"`, `"how"` | Optional, as in the other limits |

- Which one holds: a limit naming the caller comes before one with `"each"`, larger or smaller; of several alike, the smallest. None fits: 8G.
- It never makes a caller wait and never refuses one.
- `limit set <number> <max>` takes the same values here: `16G`, a number of bytes, `null`.
- A change counts from the next CLI started. One that runs, such as an open screen's, keeps what it started with.
- eca-run reads the table and sets the limit when it starts the CLI (see "Starting the CLI in a scope" in the branch [run.md](run.md)); K kills nothing.

With no eca kernel in the eca's llm line there is no `limits.json`: the limit is the `mem` of the agent's own list (aos-spec/proc/ns) when it has one, else 8G. To raise it there, start the agent with a larger `mem`.

Nothing slows a CLI for its cpu, unless its agent's own list has `cpu`; no limit is set on `aos-eca.slice` itself. All ecas of K together have a memory limit only when `limits.json` sets one (see the branch [total.md](total.md)).

## Telling the agent

When programs are killed for passing the limit, eca-run counts them. A single kill is only a line in X's log. When it happens repeatedly, the agent gets one short English message in its conversation: that programs it started, or the CLI itself, were killed because they used too much memory, not for a bug and not by a person; how often and since when; the limit; and what to do: use less, split the work, or ask for a higher limit, and how one is given.

- Repeatedly: from the second kill within an hour. After a message, the next comes at the earliest 10 minutes later, and only when there were new kills.
- The message comes through a hook eca registers on the CLI, in the screen and in a round off screen: after a tool ends, else at the beginning of the next turn. Kills after the last tool of a turn, and those that ended the CLI itself, are told at the beginning of the next turn.
- A subagent of the CLI is not told: the agent is, at its own next step.
- Under the `mem` of the agent's own list, the kills are counted in that cgroup. In a box where `/sys` is hidden (`rest` `"hidden"`), the count cannot be read, and nothing is told.
- Not told, only logged: a CLI without these hooks (codex, pi, agy), flags with their own `--settings`, and a round off screen of an eca that does not carry claude.
- Not counted: kills after the CLI has ended, among programs that outlive it, and kills because the whole computer is out of memory.

When the CLI itself is killed in a round off screen, the round fails, and `ask` and `agent status` say why: `claude exited 137: killed for memory: the limit is 8G for claude and everything it starts together`. The same for codex and pi, and for agy with its own words in front. Killed by signal 9 otherwise, or when the count cannot be read: `killed by signal 9 (SIGKILL)`.

`X/eca/mem-kills` holds the kills of the last hour, the limit, and when the agent was last told; `X/eca/mem-tell` is there while there is something to tell.

## Under a mem or cpu cap

A cap here is a cgroup limit on memory or cpu at or above eca-run that a scope under `aos-eca.slice` would leave, for example from the agent's own `mem` and `cpu` (aos-spec/proc/ns). The CLI must not get more than either allows (while all ecas together have a limit, the first row differs: see [total.md](total.md)):

| The cap | The CLI |
|---|---|
| Its memory is not more than the CLI's memory limit, or the CLI has no limit | Stays under the cap, no scope |
| Its memory is more, or it is only on cpu, and it comes from the agent's own list of `mem` and `cpu` only | Its own scope, with the CLI's memory limit and the cap's cpu |
| The same, but it is around more than this agent, or the agent is shut in | Stays under the cap, no scope; said in the log |
| A cgroup eca-run cannot look at | Counts as a cap: stays, no scope; said in the log |

- Under a cap a screen's tmux server cannot ask systemd for a scope either, so its pane stays under the cap. The CLI gets `DBUS_SESSION_BUS_ADDRESS` as it was.

## When the memory limit cannot be set

The CLI starts all the same, as it would without a limit, and eca-run writes one line in X's log, when X keeps one: which limit is not in force, and why. For example there is no systemd user session, the memory controller is not given to this account, or the CLI is a Windows program.

It is written once for each reason, not at every start: `X/eca/mem-note` holds the last one, and goes away once a CLI has its limit again.

## Details

### The memory limit of a CLI

For example, 8G for everyone, 16G for one agent, and none for another:

```
[{"cost": "mem", "who": "each", "per": "now", "max": "8G", "then": "kill"},
 {"cost": "mem", "who": "/home/u/aos/run/kernel/procs/opus", "per": "now", "max": "16G", "then": "kill"},
 {"cost": "mem", "who": "/home/u/aos/run/kernel/procs/build", "per": "now", "max": null, "then": "kill"}]
```

- Why there is one: without it, one runaway program started by a CLI takes the memory of the whole computer. Limits on `mem` with `wait` do not stop it: they only judge at the door.
- Why the biggest process and not the whole scope: the runaway is nearly always the biggest, and the CLI lives on to be told. When the CLI itself is the biggest, for example beside many small programs, it is the one killed.
- Why the agent is told: a killed program often leaves only "Killed" or an exit code 137, so the agent looks for a bug, or runs the same thing again.
- Why eca-run counts: it is outside the CLI's scope, so it is there after the CLI itself is killed. It waits on the scope's `memory.events` with inotify and never polls.
- Why no names of the killed programs: they are only in the kernel's journal, which not every account may read.
- Why no swap: a program past the limit would push the computer into swapping before it is killed.
