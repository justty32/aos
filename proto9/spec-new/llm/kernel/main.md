This file contains main of the llm kernel: role (what the llm kernel is, L is a proc, where it accepts requests, llm status, log), the model list and presets, llm call, queue and stop, exit codes.

# kernel: main

← [kernel](readme.md)

llm, the caller, stdin, stdout: see aos-spec/llm. proc, state, log, `ctl stop`: see aos-spec/proc. Request and endpoint: see aos-spec/base/req. Below, L is the endpoint of the llm kernel.

## Role

### What the llm kernel is

The llm kernel is the kernel of the llm domain. A kernel manages resources and scheduling; the llm kernel manages "asking a model": requests are scheduled here before they reach the final endpoint.

It does not manage procs, so it has no `exec`, `kill`, `ls`, `procs` from aos-spec/proc/kernel.

### L is a proc

The llm kernel is a proc with the real endpoints behind it. Its `llm call` is an llm (the kind aos-spec/llm describes that accepts requests).

- L itself accepts requests (`.sock`).
- `state` (`status`), log, and `ctl stop` follow aos-spec/proc.

### Where it accepts requests

The llm kernel is called at L with words that start with `llm`: `L llm <subcommand>` (see "Order of words" in aos-spec/base).

The llm kernel keeps all its own files under `L/llm/` (see "Wrap the endpoint's top level" in aos-spec/base/req). That is layout, not a second way to call it: `L/llm` takes the same words without the leading `llm`, and specs and examples write `L llm …`.

### llm status

`llm status` (= `llm state`) is the llm kernel's own state, separate from `L/state` of aos-spec/proc.

- The first line is one of `idle`, `busy`, `stopping`: `busy` when a call is being sent or waiting, `idle` when none is, `stopping` after stopping begins. The rest is free.
- The readable file `L/llm/status` has the same content.
- When the llm kernel ends (finished stopping, or killed), it removes `L/llm/status`.

### The llm kernel's log

Follows the log of aos-spec/proc: lines L writes itself are `<time> llm: …`. No conversation content.

## Model list and presets

### Model list

L knows only recorded models. Behind a model name are: where to send, the key, which flags it takes, and whether it takes images (not written = no). A model must be recorded before it can be called.

How models are recorded and how the list changes is implementation.

### Model names

L picks the names itself; the upstream's real names are not printed. What is behind a name is implementation: it can be another llm (an endpoint and the arguments it carries), or L can ask the upstream itself.

### llm models

`llm models`: lists recorded models, one per line: name TAB one sentence. There is no default model.

The readable file `L/llm/models` has the same content.

### preset

A preset puts more arguments on top of a recorded model: a ready-made set (model name + flags). How presets are set is implementation.

A preset name does not start with `-` and contains no spaces or TABs.

### llm presets

`llm presets`: one per line: preset name TAB model name TAB the flags it carries (written as argv, for example `--temperature 0.2 --effort high`).

The readable file `L/llm/presets` has the same content.

## llm call

### llm call asks the model once

```
llm call [<preset>] [--model <name>] [flags...] [--from <name>]
```

Asks the model once. stdin and stdout follow "stdin" and "stdout" in aos-spec/llm.

- Extra keys in stdin and in a message are passed on as they are; L does not look at them.
- No streaming: one call, one reply.

### Which model llm call uses

- With a preset: the preset is the base, and later flags override the values in the preset. `--model` works the same way: it replaces the preset's model, and the preset's other flags still apply.
- Without a preset, `--model` is required. With neither, the call is wrong. There is no default model.

### llm call flags

The spec defines these; the implementation may add others.

| Flag | What it is |
|---|---|
| `--model <name>` | A recorded model name |
| `--temperature <number>`, `--top-p <number>`, `--top-k <integer>` | Sampling |
| `--max-tokens <integer>` | The most tokens this call may produce |
| `--effort <level>` | Thinking level, for example `low`, `medium`, `high`; which ones a model takes is in its record |

A flag L does not know, or a flag the model does not take, makes the call wrong; it is not dropped silently.

### llm call --from

`--from <name>`: a name the caller gives for itself. It is not checked; anyone can give someone else's name. It may be left out; then it is recorded as `-`. It is only for the queue, the ledger, and people reading them.

### Images in llm call

The `"media"` of a message (see the branch "Images" of aos-spec/llm) is passed on as it is, with the path unchanged: both L and whatever is behind it must be able to read the file.

- If the model is not recorded as taking images but a message in the stdin history carries `"media"`: it is not sent, the call is wrong, and nothing is dropped silently.
- When L asks the upstream model itself, L passes the images on per "Do not drop images silently" in aos-spec/llm.

## Queue and stop

### Queue

The number of calls sent onward at once has a limit; the limit only counts how many are being sent at the same time. Calls over the limit wait in a queue, first come first sent, with no priority.

- The number is implementation and can be configured; whether to add other kinds of limits is also implementation.
- Waiting calls have no timeout.
- When the caller disconnects completely (not just closing its write half), its call is taken out of the queue; if it was already sent, L also disconnects from the side behind.

### llm queue

`llm queue`: the first line is `running <number being sent>/<limit> waiting <number waiting>`. Then one per line, first those being sent, then those waiting in order:

```
running|waiting TAB seconds so far TAB model name TAB given name
```

No conversation content.

### When the llm kernel stops

On `ctl stop`: calls that are waiting, and new calls that come in while stopping, get `stopping` right away with exit code 1; calls being sent are waited for, then it stops.

- While stopping, L still accepts calls: `llm call` answers `stopping`, others are answered as usual.
- When the kernel kills it (see "kill lets it stop itself first" in aos-spec/proc/kernel, at most 5 seconds) and calls being sent cannot be waited for: it disconnects from the side behind, still answers `stopping` with exit code 1, and sends the end frame.

## Exit codes

### llm call exit codes

| Exit code | Meaning |
|---|---|
| 0 | It replied |
| 1 | Not answered; trying again later may work |
| 2 | The call is wrong; it works only after you change it |
| 3 | A 3 from behind, passed back as it is |

L does not use 3 itself. A 3 from behind is passed back as it is (the meaning of 3 is in "Exit code" in aos-spec/llm); any other non-zero from behind becomes 1, unless the implementation passes some codes back as they are (for example 5 when a limit blocked the call; how an implementation decides is its own).

### stdout on non-zero

On non-zero, stdout explains in English.

- For L's own reasons, the first line is `llm kernel <L's endpoint>: …`.
- When something behind failed: which model name, the exit code it returned, then the first 20 lines it printed.
- When 3 comes from behind, stdout is also passed back as it is, without L's own line.

### L does not retry

Even when the upstream says "too fast", L returns 1 right away; it does not put the call back in the queue. Whether to ask again is up to the caller.
