This file is the aos llm kernel spec: schedule model calls and manage models, presets, queues, exit codes, keys, usage, and hooks.

# kernel: llm kernel spec

← [llm](../readme.md)

The llm kernel is a proc in front of model endpoints; its `llm call` is an llm. It knows only recorded models: it chooses their names, which may state only a capability, and real names stay on its side. `llm models` lists the available models and whether each takes or returns images. Presets provide additional flags. It limits concurrent calls and queues the rest. Keys stay on its side. Usage is recorded, not enforced; `before_call` hooks can block calls.

Read this to build an llm kernel or use it to call models, check usage, or register hooks.

## Why

Direct calls put all load on the final model endpoint. The llm kernel schedules requests before forwarding them to reduce that pressure.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role, model list and presets, model calls, queue, stopping, exit codes |
| Details | [main-detail.md](main-detail.md) | L's own list (`L/meta.json`, `L ext`), stale status, list files, `llm models -j`, request-sending programs and `$AOS_LLM_KERNEL`, caller names, images and namespaces, exit-code reasons, stdout example |
| Branch | [queue.md](queue.md) | Call numbers, the lines of `llm queue`, `hold`, `go`, `drop`, `move_to`, the hold across a restart, who pressed; details at the end |
| Branch | [key.md](key.md) | Key storage, prohibited locations, masking, passing keys; details at the end |
| Branch | [tokens.md](tokens.md) | Reply usage, ledger, `llm tokens`, and typed snapshots with `llm readings`; usage is recorded but not enforced; details at the end |
| Branch | [hook.md](hook.md) | `before_call`, blocking with 5, unavailable hooks; details at the end |
| Branch | [as-llm.md](as-llm.md) | Carrying llm at an object's own level: an agent X is an llm kernel too; what belongs to X, stop and start, remove, X without llm; details at the end |
| Branch | [door.md](door.md) | `L/llm/door`, the small entrance for agents shut in by a namespace list: its words, its life, what a call may bring, the caller's name, what it does not stop |
| Implementation | [impl/](impl/readme.md) | Not required by the spec: the list file and its keys, the three agreed model names, standard limits and `limit set`, readings, checks, model-list presets, forwarding 5, the hold file, how who is shown; what one call may bring; the notices (who is told, `llm quiet`, letters to the window) |
| Declaration | [decl/](decl/main.json) | Read-only requires of an llm kernel (a proc, or an object that carries llm), one file per page: [main.json](decl/main.json), [main-detail.json](decl/main-detail.json), [queue.json](decl/queue.json), [check-tokens](decl/check-tokens), [check-tokens-calls](decl/check-tokens-calls), [hook.json](decl/hook.json), [as-llm.json](decl/as-llm.json), [door.json](decl/door.json). The probe is `llm status`; each file's `_note`, or a check's header comment, names the heading each require checks. Calls that reach a model, change the queue, or need a stopped X are not asked |
| Test | [test/](test/main.json) | Checks run with `--test` on a kernel of fake models (the fixture's tl-kernel, tl-carrier), one file per page plus the shared `check.sh`: main, main-detail, queue, tokens, hook, as-llm. On other objects they stop after the probe |

Runnable files: none.
