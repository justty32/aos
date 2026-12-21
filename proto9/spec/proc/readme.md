This file is the aos proc spec: the calls every running thing (runtime instance) must answer, stopping, state, source location, and ownership of the names `ctl` and `state`.

# proc: proc spec

← [spec](../readme.md)

A proc is a runtime instance. It answers `ctl stop` (stop itself) and `state` (its current state); a proc that accepts requests also accepts the two requests `state` and `log`. Before stopping, it answers its pending calls. The names `ctl` and `state` belong to this spec; other domains add nothing to them.

Read this if you build a proc, stop other procs, or read their state.

## Why

Running things belong to many domains. Whoever stops one or reads its state should not first need to know which domain it belongs to. This spec defines the few calls every proc answers and who owns the names `ctl` and `state`, so these things work the same for every proc.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Start and stop (what starts it, `ctl stop`, answer pending calls before stopping), state and source (`state`, `src`, a proc with a sock also accepts state and log), common rules (unknown calls, `ctl` and `state` belong to proc, how absolute paths are recognized, write little, nothing that grows forever) |
| Details | [main-detail.md](main-detail.md) | Edge cases of six rules in main: `ctl stop` answers before stopping, entries removed when stopping starts, `state` when removed and when not, `X log` when there is no log, how `ctl` and `state` may still be used, absolute paths on each system |
| Branch | [pause.md](pause.md) | Optional `ctl pause`, `ctl resume`: pause and continue |
| Branch | [cwd.md](cwd.md) | Optional `cwd`, `cwd set`: see and change cwd; details at the end of the file |
| Branch | [log.md](log.md) | Optional log: a record for people to read; which file, who opens the file, limits, format, how to read it; details at the end of the file |
| Subdomain | [hook/](hook/readme.md) | The hook interface: run a program when something happens; how to register, call, and block; a separate spec |
| Subdomain | [kernel/](kernel/readme.md) | kernel spec: starts procs, kills procs, and manages the procs under it; a separate spec |
| Subdomain | [ns/](ns/readme.md) | namespace spec: runs a proc shut in, with only the paths, network, processes, memory, CPU and environment variables a list gives it; a separate spec |
| Subdomain | [portable/](portable/readme.md) | portable spec: what a proc must satisfy so the install, the tree or the proc can be moved or renamed on one machine; kept paths, links into the install, what does not move; a separate spec |
| Subdomain | [updatable/](updatable/readme.md) | updatable spec: what a proc must satisfy so it carries on after a new install (read or refuse) and takes its source's new defaults with `src merge`, by a three-way compare; a separate spec |
| Declaration | [decl.json](decl.json) | The decl file of this interface, `aos-spec/proc`: the sub-check of `aos-spec/base/req`, then `state` and `status` exit 0. `ctl stop` is not asked, and neither are `log` (a proc may keep none) and the optional words (`src`, `cwd`, `ctl pause`). The pages above say what the words mean |
| Declaration | [decl/](decl/main.json) | More read-only checks of `aos-spec/proc`, one file per page: [main.json](decl/main.json) (first line of `state`, `help` words, unknown calls exit 2), [log.json](decl/log.json) (`X log` limits, mode 0600, UTC separator; optional), [cwd.json](decl/cwd.json) (`cwd` and refused `cwd set`; optional). The optional words exit 0 on an object that lacks them. `ctl pause` is not asked (it changes X) |
| Declaration | [test/](test/cwd.json) | Checks that change things, run only with `--test`: [cwd.json](test/cwd.json), [pause.json](test/pause.json), [log.json](test/log.json) (which log file `X log` reads, its cuts) |

Runnable files: none.
