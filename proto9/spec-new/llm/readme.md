This file is the aos llm interface: how stdin, stdout, and the exit code are written when you call an llm (a model).

# llm: llm interface

← [spec-new](../readme.md)

An llm is something that takes stdin and returns stdout and an exit code per this spec. It can be a program, or it can accept requests. The caller gives the system prompt, the history, and the tools on stdin; the llm returns one reply on stdout. Exit code 0 means it replied; 3 means it took the call but has no answer yet. A message in the history can carry images; if they cannot reach the model, the whole call is not asked.

Read this if you build an llm or call one.

## Why

Models are called from several places, and there are several model vendors. This spec gives one way for the caller and the llm to talk: the llm itself converts to whichever vendor it uses, so the caller does not have to change.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | What an llm is, the caller; stdin, stdout, exit code; extra keys in stdin and in the reply |
| Branch | [media.md](media.md) | Images: the `"media"` of a message, no silent dropping, when images cannot be passed on; details at the end of the file |
| Branch | [tooldef.md](tooldef.md) | tooldef: how a tool describes itself, how it is called, only stdout is the result |
| Subdomain | [kernel/](kernel/readme.md) | llm kernel: the kernel that sits in front of model endpoints and schedules calls; a separate spec |

Runnable files: none.
