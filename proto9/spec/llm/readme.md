This file is the aos llm interface: argv, stdin, stdout, and exit codes for calling an llm (a model).

# llm: llm interface

← [spec](../readme.md)

An llm takes stdin and returns stdout and an exit code per this spec. It may be a program or accept requests. The caller names the model in argv and supplies the system prompt, history, and tools on stdin; the llm returns one reply on stdout. Exit code 0 means answered; 3 means accepted but not yet answered.

The interface has three layers, each adding one thing to the one before:

- Plain text: main. An llm that handles only text needs nothing beyond main.
- Images in: history messages may carry images for the model to see; if they cannot reach the model, send no part of the call. Also read the branch media.
- Images out: the model's reply may carry images it made. Also read the branch image-gen.

Read this to build or call an llm.

## Why

Many callers use models from different vendors. This spec provides one interface between caller and llm. The llm handles vendor-specific conversion so callers need not change.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | The llm and caller, `--model` in argv, `help`, stdin, stdout, exit codes, extra input and reply keys |
| Branch | [media.md](media.md) | Images in: message images, no silent dropping, rejecting calls when images cannot be passed on; details at the end |
| Branch | [image-gen.md](image-gen.md) | Images out: reply images, who writes and deletes the files, images in assistant messages, failed drawing; details at the end |
| Branch | [tooldef/](tooldef/readme.md) | Tool descriptions, calls, and stdout-only results |
| Subdomain | [costs/](costs/readme.md) | Token costs and per-model prices for conversion to money |
| Subdomain | [kernel/](kernel/readme.md) | llm kernel: schedules calls before model endpoints; a separate spec |
| Implementation | [impl.md](impl.md) | Not required by the spec: the llms the standard implementation ships, the three that call an upstream directly, their flags, where images are written, and `human-llm` with its desk |
| Implementation | [weak-model.md](weak-model.md) | Not required by the spec: the llm for a model too weak to run an agent by itself |

Runnable files: `costs/tokens/.convert` and `costs/tokens/decl/check-tokens`.
