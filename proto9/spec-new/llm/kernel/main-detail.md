This file contains the details of the llm kernel: edge cases of some rules in main; each section's heading is the heading of that rule in main.

# kernel: details

← [kernel](readme.md)

L is the endpoint of the llm kernel.

## llm status

A stale `L/llm/status` left behind after a SIGKILL or the like is not handled: if `L/state` is not there, do not trust `L/llm/status`.

## Model list

- When the list is in a file, relative paths in it are relative to the folder of that file.
- A recorded entry that does not follow this spec (for example, the permissions of a key file, or a preset's name) is not recorded, and L writes one line to its log; L still starts.

## llm call asks the model once

When the caller must be recorded as a program (for example, an agent's llm is always a program), record a program that sends requests:

```
X agent llm set $AOS_HOME/bin/aos req /abs/L llm call <preset> [--from <own name>]
```

Without a preset:

```
X agent llm set $AOS_HOME/bin/aos req /abs/L llm call --model <name> [flags...]
```

## llm call flags

Whether the model takes a flag is judged after the preset and the later flags are combined.

## llm call --from

- The name contains no spaces or TABs, at most 256 characters. It can be a word, or the caller's endpoint.
- When an agent calls an llm, nobody adds `--from` for it: to carry one, write it in the `llm set` line.

## llm call exit codes

Reasons for 1: something behind failed, the upstream said "too fast", L is stopping.

Reasons for 2:

- argv is not understood.
- The preset or model is not in the list.
- Neither a preset nor `--model` is given.
- A flag is unknown, or the model does not take it.
- The history carries images and the model is not recorded as taking images.
- stdin is not a JSON object.

## stdout on non-zero

An example of L's own reason:

```
llm kernel /home/u/.aos/k/kernel/procs/2: unknown preset "x"; presets: fast, strong
```
