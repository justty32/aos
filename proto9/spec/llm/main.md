This file contains main of the llm interface: what an llm is, the caller; stdin, stdout, exit code; extra keys in stdin and in the reply.

# llm: main

← [llm](readme.md)

Run (exec): see aos-spec/base. Request and exit code: see aos-spec/base/req. Each item in tools is a tooldef; see the branch [tooldef.md](tooldef.md). Below, the side that calls an llm is "the caller".

## What an llm is

An llm is a model: something that takes stdin and returns stdout and an exit code per this spec.

- It can be a program that you run (see "exec" in aos-spec/base), or something that accepts requests, that you send a request to (see "What a request is" in aos-spec/base/req).
- Which of the two it is recorded as is written in the spec of the side that records it. For example, an agent's llm is always a program.
- The llm itself converts to whichever model vendor it uses.

## The caller

This spec covers only how the caller and the called llm talk. What the caller does after it gets the reply or the exit code is written in its own spec.

## stdin

```
{"system": "...", "history": [message, ...], "tools": [tooldef, ...]}
```

A message is `{"role": "user|assistant|tool", "text": "..."}`:

- An assistant message may also carry `"calls": [{"id", "name", "args"}]`.
- A tool message must carry `"id"`: which call it answers.
- A user message may also carry `"media"`, the images attached to it (see the branch [media.md](media.md)).

## stdout

One reply `{"text": "...", "calls": [...]}`. A reply without `calls` is the final answer.

## Exit code

- 0 means it replied.
- Non-zero means the call was not answered; the reason is on stdout.
- 3 means it took the call but has no answer yet. 3 has a fixed meaning; do not use 3 for other failures.

## stdin may carry other keys

stdin (including a message in the history) may carry other keys, for example `"round"`, `"ids"`, `"from"` added by an agent. The llm ignores the ones it does not use.

`"media"` is not a key that may be ignored when unused; see the branch [media.md](media.md).

## The reply may carry other keys

The llm's reply (the message on stdout) may carry other keys, for example `"usage": {"in": N, "out": N}`.

The reply does not carry `"media"`: models do not return images.
