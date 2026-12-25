This file is the spec for the eca kernel, a subdomain of eca: a proc that decides how many coding CLIs run at once on one computer and measures their cpu and memory.

# kernel: eca kernel spec

← [eca](../readme.md)

The eca kernel is a proc, one per computer. Whatever starts a coding CLI for an eca, off screen or in a screen, first asks it for a slot and holds the slot while the CLI runs: one open request is one slot, returned when its connection is gone. When no slot is free, callers wait in line, first come, first given; one that must not wait is answered at once. It measures each slot's cpu and memory, judges only at the door, and never touches a CLI. Whatever starts a CLI for an eca whose llm line names no eca kernel asks nothing and is not counted.

Read this to build an eca kernel, to start CLIs through one, or to see who holds the slots.

## Why

Every eca starts its own CLI, and a CLI with its tools can take much of one computer's cpu and memory. The eca kernel counts the CLIs of every tree on the computer in one place, so that they start in turn instead of all at once.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role (what it is, K is a proc, where it accepts requests, which eca kernel is asked, `eca-kernel status`, log), slots (`take`, how long a slot is held, `orphan`, `adopt`, when no slot is free, what it leaves alone), stopping, starting again, when it cannot be reached, a CLI on Windows, exit codes |
| Details | [main-detail.md](main-detail.md) | K's own list (`K/meta.json`, `K ext`), which eca kernel is asked, a stale status file, the forms of `<cli>`, `--from` and the key, reasons for 1 and 2, stdout examples |
| Branch | [queue.md](queue.md) | Slot numbers, the lines of `eca-kernel queue`, `drop`, `move_to`, who pressed; details at the end |
| Branch | [costs/](costs/readme.md) | The types offered by `eca-kernel readings <format>` |
| Implementation | [impl/](impl/readme.md) | Not required by the spec: the source folder, the files under K, standard limits (`eca-kernel limit`, `limits.json`), readings `running`, `mem`, `cpu`, judging, measuring in systemd scopes under `aos-eca.slice`, the memory limit of each CLI, the ledger, what it does not do; `aos-eca-run` and its exit codes, signals, `X/eca/slot` |
| Implementation | `impl/stat.md` | The standard eca kernel's live scope and load snapshots |
| Declaration | [decl.json](decl.json) | Read-only requires of an eca kernel (a proc), covering main, main-detail and queue: status and its file, the list (`ext`, `meta.json`), the two spellings, no `exec`/`kill`/`ls`/`procs`, exit 2 and 1 with their English line and nothing changed, the form of `eca-kernel queue`. The probe is `eca-kernel status`; `_note` names the heading each require checks. Calls that take, adopt, drop or move a slot are not asked |

Runnable files: `costs/scope/decl/check-scope` and `costs/load/decl/check-load` check folders claiming those types. The implementation is outside this folder: `eca-kernel`, `eca-run` and their modules `ecak*.py` in `proto9/lib/agent/eca/kernel`.
