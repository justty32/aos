Proc: any running thing, an agent, a kernel, an llm kernel or a webchat. Every one answers the words on this page, whatever else it is. X is its root, a folder.

# what

## proc

A running thing: a folder, its root, that answers `ctl stop` and `state`, and `log` when it takes requests. What started it is what can start it again.
Spec: `iface/proc/readme.md`

## state

The first line of `X/state` is `running` or `stopping`, and the file is gone once X has ended. Whether an ended one is stopped or sleeping, its kernel says.
Spec: `iface/proc/main.md#/state`

## files

A proc's root holds its own files, like `X/state` and `X/log`; the rest should be under `X/<domain>/`, one folder per domain it carries.
Spec: `iface/base/req/top.md#/Wrap the endpoint's top level`

## exit codes

0 done, 1 not done, 2 a wrong call and nothing done, 3 accepted and not finished, so do not send again. 4 and up belong to the domain; 125 to 127 come from your own side.
Spec: `iface/base/call.md#/Common exit codes`

## exit 5

A call stopped by a limit exits 5 and does nothing; sending it again will not help. The first line of the answer names the limit.
Spec: `iface/impl/std/limit/main.md#/Blocked by a limit`

## ns

What a proc may see and use: paths, network, processes, memory, CPU and env names, from a list given at start. The list it got is recorded in `X/ns/list.json`.
Spec: `iface/proc/ns/main.md#/The list`
Spec, how a kernel gives it: `iface/proc/ns/kernel.md#/exec --ns`

## cost

What X says a call costs, read from its `.cost` before you call. It is X's claim, and asking calls nothing.
Spec: `iface/base/cost.md#/.cost`

# req

## ctl stop

- Stop X:
  `aos req X ctl stop`

Mind: an agent's round is paused with `agent ctl pause`; `ctl pause` is optional and an agent refuses it. `iface/proc/main.md#/ctl and state belong to proc`
Spec: `iface/proc/main.md#/ctl stop`
Spec, optional pause: `iface/proc/pause.md#/ctl pause, ctl resume`
Spec, with its kernel: `doc/handbook/kernel.md#/req/kill`

## state

- See whether X runs:
  `aos req X state`
- Read it without a request:
  `cat X/state`

Spec: `iface/proc/main.md#/state`

## src

- See the source folder X was started from:
  `aos req X src`

Spec: `iface/proc/main.md#/src`

## log

- See the last lines of X's log:
  `aos req X log`
- Read all of it:
  `cat X/log`

Mind: a proc a kernel started writes no log unless started with `--log`. `iface/proc/kernel/log.md#/No log by default`
Spec: `iface/proc/log.md#/How to read it`
Spec, which file: `iface/proc/log.md#/Finding the file`

## cwd

- See the folder X works in:
  `aos req X cwd`
- Change it from now on:
  `aos req X cwd set "$PWD"`

Mind: not every proc takes `cwd`; `aos help X` says.
Spec: `iface/proc/cwd.md#/cwd and cwd set`

## ext ls

- See the domains X carries:
  `aos req X ext ls`
- Take one on now:
  `aos req X ext add <name>`
- Take one off now:
  `aos req X ext rm <name>`

Spec: `iface/base/ext/main.md#/List: ls`
Spec: `iface/base/ext/main.md#/Add now: add`
Spec: `iface/base/ext/main.md#/Remove now: rm`

# exec

## cost

- See what a request would cost, without sending it:
  `aos cost X req agent ask hello`
- See what running X costs:
  `aos cost X exec`
- See all X declares:
  `aos cost X`

Mind: exit 1 means X declares nothing for those words.
Spec: `iface/base/cmd/cost.md#/aos cost`

# works

## req

How a request reaches X, in the order it happens:

1. A request is a root, some words and stdin; the answer is stdout and an exit code. `iface/base/req/main.md#/What a request is`
2. The caller connects to `X/.sock`, or writes `X/.in` and reads `X/.out`. `iface/base/req/main.md#/Two ways to send a request`
3. The words go on the first line, then stdin. `iface/base/req/main.md#/sock`
4. Only the words and stdin go: X uses its own env and cwd. `iface/base/req/main.md#/Only argv and stdin go with a request`
5. The answer comes in frames, and the end frame carries the exit code. `iface/base/req/main.md#/Exit codes and frames`
6. If it cannot connect, the call fails and never turns into running X. `iface/base/req/main.md#/No falling back between run and request`

## stop

What happens when X stops:

1. On `ctl stop`, or when its kernel kills it, X answers the calls in hand first. `iface/proc/main.md#/Answer pending calls before stopping`
2. Its state says `stopping`, then X removes `X/state`. `iface/proc/main.md#/state`
3. The kernel removes what X left that took requests. `iface/proc/kernel/main-restart.md#/Cleanup when a proc ends`
4. The kernel records it `stopped`, and its root stays. `iface/proc/kernel/main-restart.md#/Each proc's state`
