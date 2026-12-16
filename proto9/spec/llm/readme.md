This file is the aos llm interface: stdin, stdout, and exit codes for calling an llm (a model).

# llm: llm interface

← [spec](../readme.md)

An llm takes stdin and returns stdout and an exit code per this spec. It may be a program or accept requests. The caller supplies the system prompt, history, and tools on stdin; the llm returns one reply on stdout. Exit code 0 means answered; 3 means accepted but not yet answered. History messages may carry images; if they cannot reach the model, send no part of the call.

Read this to build or call an llm.

## Why

Many callers use models from different vendors. This spec provides one interface between caller and llm. The llm handles vendor-specific conversion so callers need not change.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | The llm and caller, stdin, stdout, exit codes, extra input and reply keys |
| Branch | [media.md](media.md) | Message images, no silent dropping, rejecting calls when images cannot be passed on; details at the end |
| Branch | [tooldef.md](tooldef.md) | Tool descriptions, calls, and stdout-only results |
| Subdomain | [kernel/](kernel/readme.md) | llm kernel: schedules calls before model endpoints; a separate spec |

Runnable files: none.
