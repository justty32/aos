This file is the main block of the llm kernel spec: its role, model list (names, `llm models`), presets, model calls, queue, stopping, and exit codes.

# kernel: main

← [kernel](readme.md)

llm, the caller, stdin, stdout: see aos-spec/llm. proc, state, log, `ctl stop`: see aos-spec/proc. Request and endpoint: see aos-spec/base/req. Below, L is the endpoint of the llm kernel.

## Role

### What the llm kernel is

The llm kernel is the kernel of the llm domain. A kernel manages resources and scheduling; the llm kernel schedules model requests before they reach the final endpoint.

It does not manage procs and has none of the `exec`, `kill`, `ls`, or `procs` commands from aos-spec/proc/kernel.

### L is a proc

The llm kernel is a proc in front of the real model endpoints (an object can also carry it: see [as-llm.md](as-llm.md)). Its `llm call` is an llm that accepts requests per aos-spec/llm.

- L itself accepts requests (`.sock`).
- `state` (`status`), log, and `ctl stop` follow aos-spec/proc.

### Where it accepts requests

Call the llm kernel at L with words starting with `llm`: `L llm <subcommand>` (see "Order of words" in aos-spec/base).

Keep its files under `L/llm/` (see "Wrap the endpoint's top level" in aos-spec/base/req). `L/llm` accepts the same words without the leading `llm`: it is L's llm aspect folder (see "Two spellings of one call" in aos-spec/base/ext). Specs and examples write `L llm …`.

### llm status

`llm status` (= `llm state`) is the llm kernel's own state, separate from `L/state` in aos-spec/proc.

- The first line is `idle`, `busy`, or `stopping`: `busy` if a call is being sent or waiting, `idle` if none is, and `stopping` once stopping begins. The rest is unspecified.
- The readable file `L/llm/status` has the same content.
- Remove `L/llm/status` when the llm kernel ends, whether stopped or killed.

### The llm kernel's log

Follow the log of aos-spec/proc. Lines L writes are `<time> llm: …`, with no conversation content.

## Model list and presets

### Model list

L knows only recorded models. Each model name records where to send calls, the key, accepted flags, and whether it takes images and returns images (recorded separately; absent means no). Record a model before calling it.

How to record models and change the list is up to the implementation.

### Model names

L chooses its own names, which follow "argv: which model" in aos-spec/llm. The upstream's real names stay on L's side; do not print them.

- A name may state only a capability, not which model it is, for example `smart-good`. The model behind it can then change without callers changing anything.
- What each name represents is up to the implementation: another llm (an endpoint and arguments), or a model L calls directly.

### llm models

`llm models`: list the models available, that is, the names usable as `--model`. One per line:

```
name TAB kinds taken TAB kinds returned TAB one sentence
```

- The only kind is `image`; write `-` for none. Text is always taken and returned and is not listed.
- `llm models -j`: one JSON per line, `{"name", "media": [kinds taken], "media_out": [kinds returned], "about"}`; it may carry other keys.
- Neither form prints the upstream's real names. There is no default model.

The readable file `L/llm/models` has the same content.

### preset

A preset combines a recorded model with flags into a ready-made set. How to set presets is up to the implementation.

A preset name cannot start with `-` or contain spaces or TABs.

### llm presets

`llm presets`: one line per preset: name TAB model TAB flags as argv (for example `--effort high`) TAB what it is for.

The readable file `L/llm/presets` has the same content.

## llm call

### llm call asks the model once

```
llm call [<preset>] [--model <name>] [flags...] [--from <name>]
```

Ask the model once. stdin and stdout follow "stdin" and "stdout" in aos-spec/llm.

- Pass extra keys in stdin and messages on unchanged (wrong calls: details).
- No streaming: one call, one reply.

### Which model llm call uses

- With a preset, use it as the base; later flags override its values. `--model` replaces its model while retaining its other flags.
- Without a preset, require `--model`. If neither is given, the call is wrong. There is no default model.

### llm call flags

The spec defines these flags; the implementation may add others.

| Flag | What it is |
|---|---|
| `--model <name>` | A recorded model name: the name of "argv: which model" in aos-spec/llm |
| `--temperature <number>`, `--top-p <number>`, `--top-k <integer>` | Sampling |
| `--max-tokens <integer>` | Maximum tokens this call may produce |
| `--effort <level>` | Thinking level, for example `low`, `medium`, `high`; the model's record lists accepted values |

An unknown flag or one the model does not accept makes the call wrong. Do not silently drop it.

### llm call --from

`--from <name>`: a self-reported caller name, not verified. Use it only for the queue, ledger, and their readers. Without it, L takes `"agent"` in stdin (see details), else records `-`. A bad `"agent"` is a wrong call (2).

### Images in llm call

Pass a message's `"media"` unchanged (see the branch "Images in" of aos-spec/llm), including its paths. Both L and whatever it calls must be able to read the files.

- If any message in stdin's history has `"media"` but the model is not recorded as accepting images, send nothing. The call is wrong; do not silently drop images.
- When L calls the upstream model directly, pass images per "Do not drop images silently" in aos-spec/llm.
- Pass back `"media"` in the reply from behind unchanged (see the branch "Images out" of aos-spec/llm), including its paths: the caller must be able to read the files. L does not copy or delete them.

## Queue and stop

### Queue

Limit the calls being sent onward at once; the rest queue. A caller still connected gets a reply, or a non-zero exit code and why.

- The kernel chooses the order; `llm queue` shows it. Default: first come, first sent, except calls moved ([queue.md](queue.md)) or set aside ([hook.md](hook.md)). Not settable yet without new code.
- The implementation chooses a settable limit and may add other kinds.
- Waiting calls have no timeout, and no promise of when.
- If the caller fully disconnects (not just closing its write half), remove its queued call; if sent, disconnect from the called endpoint.

### llm queue

`llm queue`: a line counting calls being sent and waiting, then one line per call: those being sent, then those waiting, in order. Lines: see the branch queue. Include no conversation content.

### When the llm kernel stops

On `ctl stop`, immediately return `stopping` with exit code 1 for queued calls and new calls received while stopping. Wait for calls being sent, then stop.

- Keep accepting calls while stopping: `llm call` replies `stopping`; answer other calls as usual.
- If the managing kernel kills L before sent calls finish (see "kill lets it stop itself first" in aos-spec/proc/kernel, at most 5 seconds), disconnect from the called endpoints. Still reply `stopping` with exit code 1 and send the end frame.

## Exit codes

### llm call exit codes

| Exit code | Meaning |
|---|---|
| 0 | Replied |
| 1 | Not answered; retrying later may work |
| 2 | The call is wrong; change it before retrying |
| 3 | Passed through unchanged from the called endpoint |

L does not generate 3 itself. Pass it through unchanged (see "Exit code" in aos-spec/llm). Also pass through 2 from a called endpoint: it says the call is wrong. Map other non-zero codes from called endpoints to 1 unless the implementation preserves some codes, for example 5 when a limit blocks a call. The implementation decides which to preserve.

### stdout on non-zero

On non-zero, explain in English on stdout.

- For L's own failures, start with `llm kernel <L's endpoint>: …`.
- For a failed called endpoint, give the model name, its exit code, and its first 20 output lines.
- For a returned 3, pass stdout unchanged without a line from L.

### L does not retry

Even if the upstream reports "too fast", return 1 immediately without requeueing. The caller decides whether to retry.
