This file is the branch "hook" of the llm kernel: hooks are registered under L's llm domain name, the only event is `before_call`, a block gives exit code 5, and a hook that cannot be called lets the call through; details at the end of the file.

# kernel: hook

← [kernel](readme.md)

Hook, event, register, remove, list, notify-only, blocking: see aos-spec/base/hook. `llm call`, `--from`, wrong calls, exit codes: see main. Ledger, `llm tokens`: see the branch [tokens.md](tokens.md). Below, L is the endpoint of the llm kernel.

## Hooks are under L's llm

Hooks follow aos-spec/base/hook and are registered under L's domain name `llm`:

```
L llm hook <event> add [-b|--blockable] [-t|--timeout S] <target>
L llm hook <event> rm <name>
L llm hook <event> ls
L llm hook ls [-a]
```

Registered hooks are stored under `L/llm/`; how is implementation. When L stops and starts again, they stay registered.

## before_call

There is one event: `before_call`, fired once before an `llm call` enters the queue. A wrong call (exit code 2) gets 2 right away; the event is not fired.

- There is no emit.
- Registering on any event other than `before_call`: non-zero exit code, and stdout explains in English and lists the existing events.

## before_call event JSON

```
{"llm": L's endpoint, "from": given name (- if not given), "preset": preset name or null, "model": model name, "args": the combined flags}
```

No conversation content (none of system, history, tools from stdin).

## Hooks block but do not change

With and without `-b` follow "Notify and block" in aos-spec/base/hook; what a `-b` hook blocks is this `llm call`.

On exit code 0, stdout is not read: L's hooks only block; they do not change arguments.

## Blocked

Exit code 5, meaning "blocked; trying again will not help", unlike 1, where trying again later may work. This adds one more code to "llm call exit codes" in main.

- stdout explains in English which hook blocked it, followed by its reason.
- A blocked call does not enter the queue and is not sent. The ledger still gets one line, with `rc` 5 and `in`, `out` null.

## Blocking by quota with a hook

A hook that blocks by quota calls `L llm tokens` itself to see the numbers, and decides itself whether to block.

Anyone who can call L can register and remove hooks. Names are self-given (`--from`); a different name gets past a hook that looks at names. This only guards against mistakes.

## When L's hook cannot be called

When the program a hook points to is gone or cannot run, follow "A hook cannot be called" in aos-spec/base/hook: let it through, it is not a block. L prints one line of warning in English to its own stderr, which goes into `L/log`.

The call let through enters the queue and is recorded in the ledger as usual.

## Details

### before_call event JSON

The keys of `"args"` are the flag names without the leading `--`, with inner `-` changed to `_`, for example `{"temperature": 0.2, "top_p": 0.9, "effort": "high"}`. `--model` and `--from` are not in it; each has its own key.

### Blocked

For example:

```
llm kernel /home/u/.aos/k/kernel/procs/2: blocked by before_call hook quota: alice used 200000 tokens today
```

### When L's hook cannot be called

So: if a hook registered to block by quota is deleted or moved, everyone's calls go through, and L's log only gets one more line.
