Proc: any running thing, an agent, a kernel, an llm kernel or a webchat. Every one answers the words on this page, whatever else it is. X is its root, a folder.

# what

## proc

A running thing: a folder, its root, that answers `ctl stop` and `state`, and `log` when it takes requests. What started it is what can start it again.
Spec: `spec/proc/readme.md`

## state

The first line of `X/state` is `running` or `stopping`, and the file is gone once X has ended. Whether an ended one is stopped or sleeping, its kernel says.
Spec: `spec/proc/main.md#/state`

## files

A proc's root holds its own files, like `X/state` and `X/log`; the rest should be under `X/<domain>/`, one folder per domain it carries.
Spec: `spec/base/req/top.md#/Wrap the endpoint's top level`

## exit codes

0 done, 1 not done, 2 a wrong call and nothing done, 3 accepted and not finished, so do not send again. 4 and up belong to the domain; 125 to 127 come from your own side.
Spec: `spec/base/call.md#/Common exit codes`

## exit 5

A call stopped by a limit exits 5 and does nothing; sending it again will not help. The first line of the answer names the limit.
Spec: `spec/impl/std/limit/main.md#/Blocked by a limit`

## ns

What a proc may see and use: paths, network, processes, memory, CPU and env names, from a list given at start. The list it got is recorded in `X/ns/list.json`. A list with only `mem` and `cpu` limits use and shuts nothing in.
Spec: `spec/proc/ns/main.md#/The list`
Spec, how a kernel gives it: `spec/proc/ns/kernel.md#/exec --ns`

# req

## ctl stop

- Stop X:
  `aos req X ctl stop`

Mind: an agent's round is paused with `agent ctl pause`; `ctl pause` is optional and an agent refuses it. `spec/proc/main.md#/ctl and state belong to proc`
Spec: `spec/proc/main.md#/ctl stop`
Spec, optional pause: `spec/proc/pause.md#/ctl pause, ctl resume`
Spec, with its kernel: `doc/handbook/kernel.md#/req/kill`

## state

- See whether X runs:
  `aos req X state`
- Read it without a request:
  `cat X/state`

Spec: `spec/proc/main.md#/state`

## src

- See the source folder X was started from:
  `aos req X src`

Spec: `spec/proc/main.md#/src`

## src diff, src merge

- After a new install or a change in its source, see what X has not taken:
  `aos req X src diff`
- Take what only the source changed (`take`); what X changed (`keep`, `conflict`) stays as X has it:
  `aos req X src merge`
- Get the new text of a `conflict agent system`: read both, write one text with X's own lines and the new ones, and set it:
  `aos exec "$(aos req X src)" agent system`
  `aos req X agent system`
  `aos req X agent system set < both.md`

Mind: `src merge "agent system"` (a conflict named) puts the source's text over X's own: what was added on X is lost, and no copy is kept. The same for `"agent llm"`: the model and flags set on X.
Mind: after a plain `src merge` a conflict shows as `keep`, so read the source's text before it.
Spec: `spec/proc/updatable/main.md#/The three-way rule`
Spec: `spec/proc/updatable/main.md#/src merge`

## log

- See the last lines of X's log:
  `aos req X log`
- Read all of it:
  `cat X/log`

Mind: what an agent said and did is not in its log: `aos req X agent history ls -n 10`.
Mind: a proc a kernel started writes no log unless started with `--log`. `spec/proc/kernel/log.md#/No log by default`
Spec: `spec/proc/log.md#/How to read it`
Spec, which file: `spec/proc/log.md#/Finding the file`

## cwd

- See the folder X works in:
  `aos req X cwd`
- Change it from now on:
  `aos req X cwd set "$PWD"`

Mind: not every proc takes `cwd`; `aos help X` says.
Spec: `spec/proc/cwd.md#/cwd and cwd set`

## ext ls

- See the domains X carries:
  `aos req X ext ls`
- Take one on now:
  `aos req X ext add <name>`
- Take one off now:
  `aos req X ext rm <name>`

Spec: `spec/base/ext/main.md#/List: ls`
Spec: `spec/base/ext/main.md#/Add now: add`
Spec: `spec/base/ext/main.md#/Remove now: rm`

# exec

# works

## req

How a request reaches X, in the order it happens:

1. A request is a root, some words and stdin; the answer is stdout and an exit code. `spec/base/req/main.md#/What a request is`
2. The caller connects to `X/.sock`, or writes `X/.in` and reads `X/.out`. `spec/base/req/main.md#/Two ways to send a request`
3. The words go on the first line, then stdin. `spec/base/req/main.md#/sock`
4. Only the words and stdin go: X uses its own env and cwd. `spec/base/req/main.md#/Only argv and stdin go with a request`
5. The answer comes in frames, and the end frame carries the exit code. `spec/base/req/main.md#/Exit codes and frames`
6. If it cannot connect, the call fails and never turns into running X. `spec/base/req/main.md#/No falling back between run and request`

## stop

What happens when X stops:

1. On `ctl stop`, or when its kernel kills it, X answers the calls in hand first. `spec/proc/main.md#/Answer pending calls before stopping`
2. Its state says `stopping`, then X removes `X/state`. `spec/proc/main.md#/state`
3. The kernel removes what X left that took requests. `spec/proc/kernel/main-restart.md#/Cleanup when a proc ends`
4. The kernel records it `stopped`, and its root stays. `spec/proc/kernel/main-restart.md#/Each proc's state`
