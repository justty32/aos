This file is the main block of the llm interface: the llm, the caller, stdin, stdout, exit codes, and extra input and reply keys.

# llm: main

← [llm](readme.md)

Run (exec): see aos-spec/base. Request and exit code: see aos-spec/base/req. Each item in tools is a tooldef; see the branch [tooldef.md](tooldef.md). Below, the side that calls an llm is "the caller".

## What an llm is

An llm is a model: something that takes stdin and returns stdout and an exit code per this spec.

- It may be a program run with exec (see "exec" in aos-spec/base) or an object called by request (see "What a request is" in aos-spec/base/req).
- The spec of the side recording it states which form to record. For example, an agent's llm is always a program. When a program is recorded, its string of words is written per "Programs to run later" in aos-spec/base/req.
- The llm handles conversion to its model vendor's format.

## The caller

This spec covers only communication between the caller and llm. The caller's own spec defines what it does with the reply and exit code.

## stdin

```
{"system": "...", "history": [message, ...], "tools": [tooldef, ...]}
```

A message is `{"role": "user|assistant|tool", "text": "..."}`:

- An assistant message may also carry `"calls": [{"id", "name", "args"}]`.
- A tool message must carry `"id"`: the call it answers.
- A user message may also carry `"media"`: its attached images (see the branch [media.md](media.md)).

## stdout

One reply `{"text": "...", "calls": [...]}`. A reply without `calls` is the final answer.

## Exit code

- 0 means it replied.
- Non-zero means the call was not answered; the reason is on stdout.
- 3 means it accepted the call but has no answer yet. This meaning is fixed; do not use 3 for other failures.

## stdin may carry other keys

stdin, including history messages, may carry other keys, for example `"round"`, `"ids"`, and `"from"` added by an agent. The llm ignores keys it does not use.

`"media"` cannot be ignored merely because it is unused; see the branch [media.md](media.md).

## The reply may carry other keys

The llm's reply on stdout may carry other keys, for example `"usage": {"in": N, "out": N}`.

The reply does not carry `"media"`: models do not return images.
