This file is the aos kernel spec: the kernel starts procs, kills procs, takes existing procs under its management, keeps track of every proc under it, and can start them again after they stop.

# kernel: kernel spec

← [proc](../readme.md)

The kernel's domain name is `kernel`; it serves as "what starts it" in aos-spec/proc. `exec` starts a proc and `kill` kills one; `add` and `rm` take an existing proc into and out of management; `ls` lists procs; `procs` passes requests on to the procs under it. The instance of each proc under it is at `X/kernel/procs/<proc id>`.

A proc started by exec stays after it stops and can be started again with `start`. When the kernel itself stops, it kills those still running, and wakes them when it starts again. A kernel can also be started under another kernel.

Read this if you build a kernel or ask one to start, kill, or list procs.

## Why

aos-spec/proc leaves how a proc is started, killed, and started again after a stop to the spec of what starts it. The kernel is one kind of what starts it, and this spec describes it: start, kill, and list procs with one set of requests, keep track of every proc under it, and start them again after they stop.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Accepting requests (including its own list), exec and kill (including target exits right after start, `AOS_KERNEL`, only absolute paths), common rules, `add`, `rm` (`--mv`), `ls`, `procs`, where instances live |
| Main | [main-restart.md](main-restart.md) | Starting again after a stop: registry list and state (what is kept after stopping, state, `ls -l`), starting again (`start`, `sleep`, `wake`, when the kernel stops and starts again), cleanup (when a proc ends), nested kernels (a kernel under a kernel) |
| Details | [main-detail.md](main-detail.md) | Edge cases of some rules in main.md, and what each command does to each kind of proc (`start`, `wake`, `rm`, `procs`) |
| Details | [main-detail-restart.md](main-detail-restart.md) | Edge cases of some rules in main-restart.md: when saving the registry list is off, an old process still alive on restart, which entries cleanup removes, nested kernels |
| Branch | [exec.md](exec.md) | exec flags, stopped instances |
| Branch | [end-behavior.md](end-behavior.md) | `--end-behavior`: starting it again when it ends by itself |
| Branch | [set.md](set.md) | `set`: change what a proc keeps, not its env only |
| Branch | [log.md](log.md) | log: none by default, `exec --log`, opening the file before start, the kernel's own log |
| Branch | [rename.md](rename.md) | `rename`: change a proc id |
| Branch | [registry.md](registry.md) | Switch for saving the registry list |
| Branch | [ls.md](ls.md) | `ls` paging (`-c`, `-p`) and `-j` |
| Branch | [link.md](link.md) | Links at fixed places: `X/kernel/links.json` and `aos-link` |
| Branch | [user.md](user.md) | The user node, who answers |
| Branch | [as-kernel.md](as-kernel.md) | as-kernel: level X carries one more domain, kernel; an agent that carries it is also a kernel |
| Declaration | [decl.json](decl.json) | Read-only requires of a kernel (root, nested, or an agent that carries it): `kernel ls` (plain, `-l`, `-j`, paging and its refusals), unknown words and stderr, `procs` and its 127, refused `exec`/`add` forms that start nothing, the `X/kernel/` layout, `meta.json` ext; `_note` names the heading of each |
| Declaration | [test/](test/main.json) | Checks that change things, run only with `--test`, one file per page (main, main-detail, exec, registry, rename, log, as-kernel, endfacts, stopped), on children they start and remove; `kernel-lib.sh` is shared |
| Implementation | [impl.md](impl.md) | Not required by the spec: how long exec waits, the proc id it picks, how the standard kernel kills a proc, how it tells an old process is alive, one kernel per endpoint, a registry list it cannot read or write, inherited env dropped |

A branch's details are at the end of its file.

Runnable files: none. The implementation is outside the folder: the kernel in `proto9/lib/proc/kernel`.
