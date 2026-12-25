This file is the main block of the llm interface: the llm, the caller, `--model` in argv, `help`, stdin, stdout, exit codes, and extra input and reply keys.

# llm: main

← [llm](readme.md)

Run (exec): see aos-spec/base. Request and exit code: see aos-spec/base/req. Each item in tools is a tooldef; see the branch [tooldef/](tooldef/readme.md). Below, the side that calls an llm is "the caller".

## What an llm is

An llm is a model: something that takes stdin and returns stdout and an exit code per this spec.

- It may be a program run with exec (see "exec" in aos-spec/base) or an object called by request (see "What a request is" in aos-spec/base/req).
- The spec of the side recording it states which form to record. For example, an agent's llm is always a program. When a program is recorded, its string of words is written per "Programs to run later" in aos-spec/base/req.
- The llm handles conversion to its model vendor's format.

## The caller

This spec covers only communication between the caller and llm. The caller's own spec defines what it does with the reply and exit code.

## argv: which model

A call may carry `--model <name>`: the model to use this time. A name cannot start with `-` or contain spaces or TABs.

The llm defines what a name refers to:

- An llm that calls an upstream directly: the upstream's real name. The caller knows which one it wants.
- An llm with its own model list: a name it chose for that list, for example `smart-good`, which states only a capability. Real names stay on its side; it lists its names and what each can do.

A wrong name must never go unnoticed:

- If the llm does not know the name, or requires a name and gets none, the call is wrong: return a non-zero exit code (not 3) and explain in English on stdout. If the llm can list the names it knows, also say how.
- An llm with a single model need not require a name. If one is given, it must be that model's own name; the llm cannot ignore it.

This is the only argv this spec defines. Each llm defines its other argv (for example a URL, a key, or sampling); they are not part of this spec. When the llm is recorded as a program, `--model <name>` is written in the recorded string of words.

## help

An llm run with the word `help` prints what it accepts and does nothing else. `help` is a word on its own in argv, not the value of a flag, alone or after the llm's own recorded words (for example `<llm> --model smart-good help`).

- stdout: one line per word or flag, the usage, a TAB, one sentence in English, as "help" in aos-spec/base/call-help. `--model` is listed when the llm takes it. Exit code 0.
- No model call, no stdin read (it need not be closed or valid), nothing changed.
- This is the contract for an executable file named in "A folder run with help only prints" in aos-spec/base/call-help. An llm called by request already answers `help` per that page.

## stdin

```
{"system": "...", "history": [message, ...], "tools": [tooldef, ...]}
```

A message is `{"role": "user|assistant|tool", "text": "..."}`:

- A message without a string `"text"` and without a non-empty `"media"` or `"calls"` list is a wrong call: the llm sends no part of the call, returns a non-zero exit code (not 3), and names the message on stdout (counting from 1). An empty `"text"` is allowed.
- `"system"` and a message's `"text"` are strings; `null` or a missing key means it is absent. Any other value (for example a list of the vendor's content parts) is a wrong call: the llm sends no part of the call, returns a non-zero exit code (not 3), and names on stdout which one. A vendor's content part can name a file or an address, which would reach the model unseen.
- An assistant message may also carry `"calls": [{"id", "name", "args"}]`.
- A tool message must carry `"id"`: the call it answers.
- A message may also carry `"media"`, its attached images: for a user message see the branch [media.md](media.md), for an assistant message see the branch [image-gen.md](image-gen.md).

## stdout

One reply `{"text": "...", "calls": [...]}`. A reply without `calls` is the final answer. A call's `args` are nested at most 100 deep; the caller may take a deeper reply for a failed call.

One call returns one complete reply; there is no streaming.

## Exit code

- 0 means it replied.
- Non-zero means the call was not answered; the reason is on stdout.
- 3 means it accepted the call but has no answer yet. This meaning is fixed; do not use 3 for other failures.

## stdin may carry other keys

stdin, including history messages, may carry other keys, for example `"round"`, `"ids"`, `"from"`, and `"agent"` (the calling agent's endpoint) added by an agent. The llm ignores keys it does not use.

`"media"` cannot be ignored merely because it is unused. If an llm that takes no images finds a history message carrying it (with a non-empty list), it sends no part of the call: return a non-zero exit code (not 3), with stdout stating in English which message (counting from 1) and that this llm takes only text.

- Check the whole history as received, before the llm trims any message.
- This also applies to copies of the message in caller-added fields, for example `"media"` in an agent's `"round"` item.
- The rule that `"text"` is a string applies to the copies in a caller's `"round"` too.
- An llm that takes images follows the branch [media.md](media.md).

## The reply may carry other keys

The llm's reply on stdout may carry other keys, for example `"usage": {"in": N, "out": N}`.

`"media"` holds images returned by the model; see the branch [image-gen.md](image-gen.md). An llm that returns no images omits this key.
