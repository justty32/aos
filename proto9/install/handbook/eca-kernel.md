Eca kernel: one per computer, it gives each coding CLI of an eca a slot before the CLI starts, and measures their cpu and memory. K is its root, the path in the eca's llm line; X is an eca's root.

# what

## eca kernel

A running thing, one per computer, that decides how many coding CLIs run at once. Each CLI an eca starts holds one slot from before it starts until it ends, working or idle; with no slot free, it waits in line, first come, first given.
Spec: `iface/agent/eca/kernel/main.md#/What the eca kernel is`
Spec: `iface/agent/eca/kernel/main.md#/How long a slot is held`
Spec: `iface/agent/eca/kernel/main.md#/When no slot is free`

## which K

The eca's llm line names the K to ask, as a normal agent's llm line names its llm kernel. Only an eca whose line names one asks; else nothing is asked or counted.
  `aos req X agent llm set "$AOS_HOME/bin/aos-eca-llm" claude --eca-kernel K --model sonnet --dangerously-skip-permissions`
  The line replaces the whole llm line, so keep the flags the eca had (the shipped one has `--dangerously-skip-permissions`); eca-llm's own flags such as `--eca-kernel` come before the CLI's.
Spec: `iface/agent/eca/kernel/main.md#/Which eca kernel is asked`

## left alone

K never starts, slows or kills a CLI, and takes no slot back from an idle screen: a slot comes back only when its CLI ends.
Spec: `iface/agent/eca/kernel/main.md#/What the eca kernel leaves alone`

# req

## eca-kernel queue

- See who holds the slots and who waits, with their memory and cpu:
  `aos req K eca-kernel queue`

Mind: an `orphan` line is a CLI still running after its starter went; it holds its slot until it ends. `iface/agent/eca/kernel/main.md#/orphan`
Spec: `iface/agent/eca/kernel/queue.md#/eca-kernel queue lines`

## eca-kernel status

- See whether K is idle, busy or stopping:
  `aos req K eca-kernel status`

Spec: `iface/agent/eca/kernel/main.md#/eca-kernel status`

## drop, move_to

- Take waiting caller 17 out of the line (its call fails with your reason), or move it first:
  `aos req K eca-kernel drop 17 the screens come first --from "$AOS_AGENT_SELF"`, `aos req K eca-kernel move_to 17`

Mind: only a waiting caller. A held slot ends at its agent: `aos req X agent ctl cancel`, or `aos req X eca close` for a screen. `iface/agent/eca/kernel/queue.md#/drop`
Spec: `iface/agent/eca/kernel/queue.md#/move_to`

## eca-kernel limit

- See the limits, each with its number:
  `aos req K eca-kernel limit ls`
- Set limit 1's max to 3, and judge the waiting again at once:
  `aos req K eca-kernel limit set 1 3 --from "$AOS_AGENT_SELF"`

Mind: limits on memory and cpu only make new CLIs wait or write a log line; nothing running is slowed or killed. `iface/agent/eca/kernel/impl/main.md#/No hard limit`
Spec: `iface/agent/eca/kernel/impl/main.md#/eca-kernel limit`

# works

## turn

How a round's CLI gets its slot, in the order it happens:

1. Before it starts the CLI, the adapter takes a slot of K. `iface/agent/eca/main.md#/CLI adapter`
2. With no slot free, the round waits in K's line, and `aos req X eca peek status` says `slot: waiting`. `iface/agent/eca/main-screen.md#/peek`
3. That wait counts inside the llm time limit. `iface/agent/eca/timeout.md#/The CLI adapter's limit`
4. No slot given (refused, dropped, K stopping or unreachable): a failed llm call saying `no eca slot:`; the messages stay. `iface/agent/eca/main.md#/CLI adapter`
5. Given, the CLI runs and holds the slot until it ends, also while messages join its turn. `iface/agent/eca/kernel/main.md#/How long a slot is held`

## screen

1. `eca open` takes the screen's slot before anything opens. `iface/agent/eca/main-screen.md#/The screen's slot`
2. With none free it is refused, saying no eca slot and who holds the slots; `--wait` waits in K's line instead. `iface/agent/eca/main-screen.md#/The screen's slot`
3. The slot follows the screen's CLI until it ends: `eca close`, the agent stopping, or a person quitting the CLI. `iface/agent/eca/main-screen.md#/The screen's slot`
4. An open screen nobody uses still holds its slot; close it to give the slot back. `iface/agent/eca/kernel/main.md#/What the eca kernel leaves alone`

## waiting on each other

1. A round that holds a slot and waits on `agent ask` keeps its slot while it waits. `iface/agent/eca/kernel/main.md#/How long a slot is held`
2. If the eca it asks waits for a slot, and every slot is held this way, nothing moves until a time limit ends one. `iface/agent/eca/kernel/main.md#/When no slot is free`
3. So from a round that holds a slot, do not `agent ask` an eca that has none yet; `agent say` it and read the answer later. `iface/agent/main/main.md#/listen`
