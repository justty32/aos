This file contains details of llm kernel rules in main; each section uses the corresponding rule's heading.

# kernel: details

← [kernel](readme.md)

L is the endpoint of the llm kernel.

## llm status

A stale `L/llm/status` left after a forced kill such as SIGKILL is not handled. If `L/state` is absent, do not trust `L/llm/status`.

## Model list

- In a list file, resolve relative paths from its folder.
- When another llm is behind a name, that program and its arguments are written per "Programs to run later" in aos-spec/base/req; in a list file they follow "Written in a file" there, and a replaced word is not joined to that folder.
- Skip entries that violate this spec (for example key-file permissions or preset names) and write one line to L's log. Still start L.

## llm call asks the model once

If the caller must record its llm as a program, record this request-sending program:

```
$AOS_HOME/bin/aos req /abs/L llm call <preset> [--from <own name>]
```

Without a preset:

```
$AOS_HOME/bin/aos req /abs/L llm call --model <name> [flags...]
```

## llm call flags

Check flag support after combining preset flags and call flags.

## llm call --from

- The name has at most 256 characters and no spaces or TABs. It may be a word or the caller's endpoint.
- Nobody adds `--from` for a caller using a recorded program; include it in the recorded line.

## llm call exit codes

Reasons for 1: a called endpoint failed, the upstream reported "too fast", or L is stopping.

Reasons for 2:

- Invalid argv.
- Unknown preset or model.
- Neither a preset nor `--model` was given.
- Unknown or unsupported flag.
- History has images, but the model is not recorded as accepting images.
- stdin is not a JSON object.

## stdout on non-zero

An example of L's own reason:

```
llm kernel /home/u/.aos/k/kernel/procs/2: unknown preset "x"; presets: fast, strong
```
