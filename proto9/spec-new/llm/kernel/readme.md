This file is the aos llm kernel: the kernel of the llm domain. It sits in front of model endpoints and schedules calls, and manages the model list, presets, call, the queue, exit codes, keys, usage, and hooks.

# kernel: llm kernel spec

← [llm](../readme.md)

The llm kernel is a proc with the real model endpoints behind it; its `llm call` is an llm. It knows only recorded models, and presets can be set on top of a model. The number of calls sent onward at once has a limit; calls over the limit wait in a queue. Keys stay on its side, usage is recorded but not enforced, and a `before_call` hook can block a call.

Read this if you build an llm kernel, or ask models, check usage, or register hooks through one.

## Why

When everyone calls an llm endpoint directly, the real endpoint behind it takes all the load. The llm kernel sits in between to lower the pressure: requests are scheduled here before they reach the final endpoint.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Role (what the llm kernel is, L is a proc, where it accepts requests, llm status, log), the model list and presets, llm call, queue and stop, exit codes |
| Details | [main-detail.md](main-detail.md) | Edge cases of rules in main: a stale status file, the list file, recording it as a program, the `--from` name, the reasons for exit codes 1 and 2, a stdout example |
| Branch | [key.md](key.md) | Keys: only on L's side, where they never appear, masking, when a name leads to another llm; details at the end of the file |
| Branch | [tokens.md](tokens.md) | Usage (recorded, not enforced): `"usage"` in the reply, the ledger, `llm tokens`; details at the end of the file |
| Branch | [hook.md](hook.md) | Hooks: `before_call`, exit code 5 when blocked, when a hook cannot be called; details at the end of the file |
| Implementation | [impl.md](impl.md) | The standard llm kernel's own choices, not required by the spec: limits (`llm limit`, `L/llm/limits.json`), its readings, when it judges, a preset with a list of models, a 5 from behind |

Runnable files: none.
