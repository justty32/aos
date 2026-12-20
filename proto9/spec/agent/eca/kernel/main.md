This file is the main block of the eca kernel spec: its role, slots (`take`, how long one is held, `orphan`, `adopt`, when none is free), stopping, starting again, being unreachable, and exit codes.

# kernel: main

← [kernel](readme.md)

proc, state, log, `ctl stop`: see aos-spec/proc. Request, endpoint: see aos-spec/base/req. `exec --env`: see aos-spec/proc/kernel. eca, its CLI adapter, the screen, "Joining a running turn": see aos-spec/agent/eca. Slot numbers, `eca-kernel queue`, `drop`, `move_to`: see the branch [queue.md](queue.md). Below, K is the endpoint of the eca kernel, and a CLI is a coding CLI run for an eca (for example Claude Code, codex, pi, agy): one process, from its start to its end.

## Role

### What the eca kernel is

The eca kernel is the kernel of the CLIs on one computer: it decides how many run at once and measures their cpu and memory. A slot is the right to run one CLI. One computer has one eca kernel.

It does not manage procs and has none of the `exec`, `kill`, `ls`, or `procs` commands from aos-spec/proc/kernel.

### K is a proc

K is a proc under a kernel of a tree on that computer, normally its root kernel. K itself accepts requests (`.sock`); `state`, log, and `ctl stop` follow aos-spec/proc.

### Where K accepts requests

Call K with words starting with `eca-kernel`: `K eca-kernel <word>`. The words are `take`, `adopt`, `queue`, `status`, `move_to`, `drop`, and `help`; an implementation may add its own.

Keep its files under `K/eca-kernel/`. `K/eca-kernel` accepts the same words without the leading `eca-kernel` (see "Two spellings of one call" in aos-spec/base/ext).

### Which eca kernel is asked

The eca kernel to ask is named in the eca's llm line, as a normal agent's llm line names its llm kernel. It is K's endpoint, an absolute path. Nothing is read from the env or from the procs above.

- Whatever starts a CLI for an eca whose llm line names K asks K for a slot first and holds it while the CLI runs. For an eca, that is every CLI its CLI adapter starts and the one in its screen.
- A line that names none: the CLI starts as it would without K, nothing is asked or counted.
- K counts only those who ask. A CLI started any other way, such as a person's own Claude Code, is not counted.
- K only answers. Whether a caller obeys a refusal is the caller's business; K never kills.

### eca-kernel status

`eca-kernel status` is K's own state, separate from `K/state` in aos-spec/proc.

- The first line is `idle`, `busy`, or `stopping`: `busy` while a slot is held or a caller waits, `idle` when none, and `stopping` once stopping begins.
- The readable file `K/eca-kernel/status` has the same content. Remove it when K ends.

### The eca kernel's log

Follow the log of aos-spec/proc. Lines K writes are `<time> eca-kernel: …`, with no conversation content.

## Slots

### take

```
eca-kernel take <cli> [--nowait] [--again] [--how turn|screen] [--from <name>]
```

Ask for one slot for a CLI of kind `<cli>`, one lowercase word such as `claude`, `codex`, `pi`, `agy`. K knows no kinds: the word only says what is counted.

- When the slot is given, the first stdout line is `slot <number> <key>`, and the request stays open. The open request holds the slot; the slot is returned when its connection is gone. No word returns it.
- Until a slot can be given, the caller waits in line (see "When no slot is free"). K sets no time limit on waiting. A caller whose connection is gone leaves the line.
- After the slot line, the holder may write one line on stdin, `scope <path>`: where K measures the CLI's processes. What `<path>` names is up to the implementation. Without that line the slot is not measured.
- `--nowait`: when it would have to wait, answer 1 at once instead.
- `--again`: the CLI runs already, and its slot went when K stopped (see "When the eca kernel starts again"). It is given at once, even over a limit.
- `--how turn|screen`: a CLI started for a call off screen (`turn`, the default), or a screen's CLI (`screen`).
- `--from <name>`: who asks, self-reported and not checked (an eca gives its endpoint); `-` when absent. Only the line, the log, and the implementation's limits use it.

### How long a slot is held

A slot is held from before its CLI starts until the CLI's process ends, working or idle. Only that start and that end count.

- A turn holds one slot. A turn that takes messages in midway (see "Joining a running turn" in aos-spec/agent/eca) is still one process and one slot; K is told nothing about it.
- A screen holds one slot while its CLI runs, whether anyone is attached or not, until that CLI ends: the screen is closed, its agent stops, or a person quits it.
- However the holder ends (cancelled, timed out, killed), its connection is gone, so the slot is returned. K keeps no list of pids and no lease.

### orphan

When the holding connection is gone but K still sees the CLI's processes where the scope line said, the slot stays, as an orphan. It counts as held until those processes are gone, then it is returned. While K stops, no slot becomes an orphan.

### adopt

```
eca-kernel adopt <number> <key>
```

Move a held slot to this connection: `<number>` and `<key>` are those of its slot line. The connection that held it ends with 0 and does not return it. From then on this connection holds the slot as `take` does: it answers `slot <number> <key>`, and may write a scope line.

- Only a held slot (not waiting, not an orphan) with its own key can be adopted; else return 1, and nothing changes.
- One use is a screen: the agent takes the slot before opening it, and the screen's CLI starter adopts it, so the slot follows that CLI.

### When no slot is free

Callers wait in line. Among callers that the same limit holds back, the first to come is the first given a slot, unless someone moves one (see `move_to` in the branch [queue.md](queue.md)). A caller no limit holds back is given its slot at once, even while others wait for another kind.

- How many slots there are, and what else makes a caller wait or refuses it (memory, cpu), is up to the implementation. K judges only at the door.
- A waiting turn uses its own time limit meanwhile (the CLI adapter's, in aos-spec/agent/eca).
- A caller that must not wait gives `--nowait` and gets 1 at once, for example a screen opened without waiting.

### What the eca kernel leaves alone

- K never starts, signals, slows, or kills a CLI, nor asks a holder to end: a slot is returned only when its CLI ends.
- No slot is taken back from an idle CLI: an open screen that nobody uses holds its slot until someone closes it.

## Stop and reach

### When the eca kernel stops

On `ctl stop`, waiting callers and new `take` and `adopt` calls get `stopping` with exit code 1. K closes the held connections, which end with `stopping` and 1; the CLIs run on, untouched. K does not wait for them to end.

### When the eca kernel starts again

K keeps nothing across a restart: no line, no slot, and numbers start from 1 again. Each holder whose CLI still runs asks again with `take --again` and gets a new number and key.

### When the eca kernel cannot be reached

While K cannot be reached, no new CLI starts: the starter tries again for a while, then gives up without starting the CLI, and the turn that needed it fails. How long it tries is up to the implementation. A CLI that runs already goes on, and its starter keeps trying `take --again`.

### A CLI on Windows

agy started from WSL runs on Windows. It holds a slot of the eca kernel of the tree that started it (in WSL), as any CLI does. Its cpu and memory are not measured.

## Exit codes

### eca-kernel exit codes

| Exit code | Meaning |
|---|---|
| 0 | Done. A held `take` or `adopt` ends with 0 when another connection adopted its slot |
| 1 | Not now; retrying later may work: no slot now with `--nowait`, `stopping`, the implementation cannot judge now; `adopt`, `drop`, `move_to` cannot act on that number |
| 2 | The call is wrong; change it before retrying |
| 5 | Blocked: refused by the implementation's limits, or dropped while waiting |

### stdout on non-zero

On non-zero, explain in English on stdout. K's own line starts with `eca kernel <K's endpoint>: …`.
