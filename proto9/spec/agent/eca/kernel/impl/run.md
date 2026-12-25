This file is the "eca-run" branch of the standard eca kernel's implementation file: `aos-eca-run`, the program put in front of every CLI start; getting and keeping a slot, starting the CLI in a systemd scope, exit codes, signals, and `X/eca/slot`; details are at the end.

# kernel: eca-run

← [implementation](readme.md)

Nothing here is required by the spec: another starter may ask the eca kernel in its own way. `take`, `adopt`, the scope line, "Which eca kernel is asked", "When the eca kernel starts again", "When the eca kernel cannot be reached": see the spec's main. `aos-eca.slice`, "Measuring": see [main.md](main.md) in this folder. Below, K is the endpoint given with `--eca-kernel`, and X the agent's endpoint in `AOS_AGENT_SELF`.

## eca-run

```
aos-eca-run [--eca-kernel <K>] [--nowait] [--how turn|screen] [--adopt <number> <key>] <cli> -- <argv...>
```

Run the command `<argv...>` as a CLI of kind `<cli>`, holding a slot of K while it runs. Its flags come before `<cli>`.

- Without `--eca-kernel`, nothing is asked or counted, and there is no `X/eca/slot`: eca-run only starts the CLI under its memory limit (see the branch [mem.md](mem.md)) and passes on signals and the exit code. The number in the scope's name is then 0.
- It first looks the command up on PATH; for one not found or not runnable it asks K nothing (127, 126).
- With `--eca-kernel` it asks `take <cli> --how <how>`, with `--from X` when X is set, and `--nowait` when given. With `--adopt` it asks `adopt <number> <key>` instead.
- An X that K would refuse as a name (see "take" in the details of aos-spec/agent/eca/kernel) is left out, so that the CLI still runs. This is said: one line of eca-run, and for a screen one line in X's log. K then shows `-`, and a limit on that name does not hold.
- Once the slot is given, it starts the CLI as its child, sends K the scope line, and waits for the CLI to end. stdin, stdout, stderr, and the terminal are the CLI's as they are: eca-run does not read or write them while the CLI runs.
- Its own words are on stderr, starting with `eca-run: `. When the CLI itself was killed in its memory limit, the last of them says so, with the limit: `eca-run: killed for memory: …`.

## When the eca kernel cannot be reached

Before the CLI starts, eca-run tries K again every second. After 30 seconds in a row without an answer, it gives up with 125 and the CLI is not started.

## When the eca kernel starts again

Once the CLI runs, a connection K drops (K stopped or died) leaves the CLI alone. Every 3 seconds eca-run asks `take <cli> --how <how> --again` (with `--from`) until a slot is given, then sends the scope line again.

When K ends the connection with 0, another connection adopted the slot: eca-run asks no more, and its CLI runs on.

## eca-run exit codes

| Exit code | Meaning |
|---|---|
| The CLI's | The CLI ended; 128+N when signal N ended it |
| 75 | K said not now: its 1 to `take` (no slot now with `--nowait`, stopping, a broken table) |
| 125 | K could not be reached for 30 seconds; K's 5 (blocked, dropped) or 2; any refusal of `adopt`; a wrong call to eca-run; another failure of its own |
| 126 | The command cannot be run |
| 127 | The command is not found |
| 128+N | Signal N ended eca-run while it waited for a slot; nothing was started |

## eca-run and signals

- SIGTERM and SIGHUP go on to the CLI.
- SIGINT and SIGQUIT go on only when another process sent them. One from the terminal has reached the CLI already, since the whole foreground group gets it; Claude Code would take a second Ctrl-C as quitting.
- eca-run ends when the CLI ends.

## Starting the CLI in a scope

eca-run starts the CLI in a systemd scope of its own:

```
systemd-run --user --scope --quiet --collect [--expand-environment=no] --slice=aos-eca.slice --unit=aos-eca-<number>-<pid of eca-run> -p MemoryMax=<bytes> -p MemorySwapMax=0 -p OOMPolicy=continue -- …
```

- While all ecas of K together have a memory limit, the slice is K's own (see the branch [total.md](total.md)).
- The three `-p` are the CLI's memory limit (see "The memory limit of a CLI" in the branch [mem.md](mem.md)); with `null` there, they are left out.
- On systemd 254 and later, eca-run adds `--expand-environment=no`, so a `$` in the CLI's arguments reaches the CLI unchanged; older systemd-run has no such option and never expands in a scope.
- A small sh between systemd-run and the CLI tells eca-run that the CLI is in the scope, and gives the CLI back the real stderr: systemd-run's own words go nowhere.
- Without `XDG_RUNTIME_DIR` in the env, eca-run gives systemd-run `/run/user/<uid>`; the CLI does not get it.
- No scope when there is no `systemd-run`, when systemd-run fails or says nothing within 10 seconds, for a Windows program (its file starts with `MZ`), or when the CLI stays under a cap that is there already (see "Under a mem or cpu cap" in the branch [mem.md](mem.md)). The CLI then starts without one, and the slot is not measured.
- When systemd-run fails with the three `-p`, eca-run tries once more without them.

## X/eca/slot

While X is a folder, eca-run writes `X/eca/slot`, one JSON line of mode 0600, through a temp file that has that mode from the start, and a rename. It removes the file when it ends, only while the file is still its own.

| Key | What it is |
|---|---|
| `"state"` | `waiting` or `held` |
| `"number"` | The slot's number; null while waiting |
| `"key"` | The slot's key, for `adopt`; null while waiting, the new one after `take --again`; eca-run prints it nowhere |
| `"since"` | Unix seconds when this state began; a new number after `take --again` keeps it |
| `"cli"`, `"how"`, `"kernel"` | As given, and K |
| `"pid"`, `"start"` | eca-run's pid and start time, so that a file left by a dead eca-run is told apart |

After 10 seconds of waiting, eca-run writes one line in X's log, when X keeps one.

## Details

### eca-run

A turn and a screen's CLI, for example:

```
aos-eca-run claude -- claude -p …
aos-eca-run --adopt 12 3f9a0c1d2e4b5a69 --how screen claude -- claude …
```

### X/eca/slot

For example:

```
{"state": "held", "number": 12, "key": "3f9a0c1d2e4b5a69", "since": 1766136600.123, "cli": "claude", "how": "turn", "kernel": "/home/u/aos/run/root/kernel/procs/eca-kernel", "pid": 4242, "start": "48211934"}
```
