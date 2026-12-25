Eca kernel: one per computer, it gives each coding CLI of an eca a slot before the CLI starts, and measures their cpu and memory. K is its root, the path in the eca's llm line; X is an eca's root.

# what

## eca kernel

A running thing, one per computer, that decides how many coding CLIs run at once. Each CLI an eca starts holds one slot from before it starts until it ends, working or idle; with no slot free, it waits in line, first come, first given.
Spec: `spec/agent/eca/kernel/main.md#/What the eca kernel is`
Spec: `spec/agent/eca/kernel/main.md#/How long a slot is held`
Spec: `spec/agent/eca/kernel/main.md#/When no slot is free`

## which K

The eca's llm line names the K to ask, as a normal agent's llm line names its llm kernel. Only an eca whose line names one asks; else nothing is asked or counted.
  `aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel K --model sonnet --dangerously-skip-permissions`
  The line replaces the whole llm line, so keep the flags the eca had (the shipped one has `--dangerously-skip-permissions`); eca-llm's own flags such as `--eca-kernel` come before the CLI's.
Spec: `spec/agent/eca/kernel/main.md#/Which eca kernel is asked`

## left alone

K never starts, slows or kills a CLI (the system may, past its memory limit), and takes no slot back from an idle screen: a slot comes back only when its CLI ends.
Spec: `spec/agent/eca/kernel/main.md#/What the eca kernel leaves alone`

# req

## eca-kernel queue

- See who holds the slots and who waits, with their memory and cpu:
  `aos req K eca-kernel queue`

Mind: an `orphan` line is a CLI still running after its starter went; it holds its slot until it ends. `spec/agent/eca/kernel/main.md#/orphan`
Spec: `spec/agent/eca/kernel/queue.md#/eca-kernel queue lines`

## eca-kernel status

- See whether K is idle, busy or stopping:
  `aos req K eca-kernel status`

Spec: `spec/agent/eca/kernel/main.md#/eca-kernel status`

## drop, move_to

- Take waiting caller 17 out of the line (its call fails with your reason), or move it first:
  `aos req K eca-kernel drop 17 the screens come first --from "$AOS_AGENT_SELF"`, `aos req K eca-kernel move_to 17`

Mind: only a waiting caller. A held slot ends at its agent: `aos req X agent ctl cancel`, or `aos req X eca close` for a screen. `spec/agent/eca/kernel/queue.md#/drop`
Spec: `spec/agent/eca/kernel/queue.md#/move_to`

## eca-kernel limit

- See the limits, each with its number:
  `aos req K eca-kernel limit ls`
- Set limit 1's max to 3, and judge the waiting again at once:
  `aos req K eca-kernel limit set 1 3 --from "$AOS_AGENT_SELF"`

- Let the CLI of one agent use 16G of memory instead of 8G: one more limit in `K/eca-kernel/limits.json` (a JSON array), from its next CLI on; `null` for no limit:
  `{"cost": "mem", "who": "X", "per": "now", "max": "16G", "then": "kill"}`

- Keep all ecas of K together under 40G too (off by default): one more limit in the same file, for the CLIs started from then on; `limit set` changes it at once, `null` takes it off:
  `{"cost": "mem", "who": "all", "per": "now", "max": "40G", "then": "kill"}`

Mind: at that limit the system kills the biggest program of any eca, also one within its own 8G; `queue` shows `all ecas mem <now>/<max>`. `spec/agent/eca/kernel/impl/total.md#/The limit on all ecas together`
Mind: each CLI and all it starts may use 8G; past it the system kills the biggest program there, seldom the CLI; killed twice within an hour, the eca is told so in its conversation. An open screen keeps the limit it was opened with. An eca whose line names no K has the 8G too; its own `"mem"` in a list at its start (`--ns`) is what raises it. `spec/agent/eca/kernel/impl/mem.md#/The memory limit of a CLI`
Mind: the other limits on memory and cpu only make new CLIs wait or write a log line. `spec/agent/eca/kernel/impl/main.md#/Readings of the eca kernel`
Spec: `spec/agent/eca/kernel/impl/main.md#/eca-kernel limit`

# works

## turn

How a round's CLI gets its slot, in the order it happens:

1. Before it starts the CLI, the adapter takes a slot of K. `spec/agent/eca/main.md#/CLI adapter`
2. With no slot free, the round waits in K's line, and `aos req X eca peek status` says `slot: waiting`. `spec/agent/eca/main-screen.md#/peek`
3. That wait counts inside the llm time limit. `spec/agent/eca/timeout.md#/The CLI adapter's limit`
4. No slot given (refused, dropped, K stopping or unreachable): a failed llm call saying `no eca slot:`; the messages stay. `spec/agent/eca/main.md#/CLI adapter`
5. Given, the CLI runs and holds the slot until it ends, also while messages join its turn. `spec/agent/eca/kernel/main.md#/How long a slot is held`

## screen

1. `eca open` takes the screen's slot before anything opens. `spec/agent/eca/main-screen.md#/The screen's slot`
2. With none free it is refused, saying no eca slot and who holds the slots; `--wait` waits in K's line instead. `spec/agent/eca/main-screen.md#/The screen's slot`
3. The slot follows the screen's CLI until it ends: `eca close`, the agent stopping, or a person quitting the CLI. `spec/agent/eca/main-screen.md#/The screen's slot`
4. An open screen nobody uses still holds its slot; close it to give the slot back. `spec/agent/eca/kernel/main.md#/What the eca kernel leaves alone`

## waiting on each other

1. A round that holds a slot and waits on `agent ask` keeps its slot while it waits. `spec/agent/eca/kernel/main.md#/How long a slot is held`
2. If the eca it asks waits for a slot, and every slot is held this way, nothing moves until a time limit ends one. `spec/agent/eca/kernel/main.md#/When no slot is free`
3. So from a round that holds a slot, do not `agent ask` an eca that has none yet; `agent say` it and read the answer later. `spec/agent/main/main.md#/listen`
