This file is the aos llm kernel spec: schedule model calls and manage models, presets, queues, exit codes, keys, usage, and hooks.

# kernel: llm kernel spec

← [llm](../readme.md)

The llm kernel is a proc in front of model endpoints; its `llm call` is an llm. It knows only recorded models, with presets providing additional flags. It limits concurrent calls and queues the rest. Keys stay on its side. Usage is recorded, not enforced; `before_call` hooks can block calls.

Read this to build an llm kernel or use it to call models, check usage, or register hooks.

## Why

Direct calls put all load on the final model endpoint. The llm kernel schedules requests before forwarding them to reduce that pressure.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role, model list and presets, model calls, queue, stopping, exit codes |
| Details | [main-detail.md](main-detail.md) | Stale status, list files, request-sending programs, caller names, exit-code reasons, stdout example |
| Branch | [key.md](key.md) | Key storage, prohibited locations, masking, passing keys; details at the end |
| Branch | [tokens.md](tokens.md) | Reply usage, ledger, `llm tokens`, recorded but not enforced; details at the end |
| Branch | [hook.md](hook.md) | `before_call`, blocking with 5, unavailable hooks; details at the end |
| Implementation | [impl.md](impl.md) | Not required by the spec: standard limits, readings, checks, model-list presets, forwarding 5 |

Runnable files: none.
