This file is the "hook" branch of the llm kernel spec: registration, `before_call`, blocking with exit code 5, and letting calls through when a hook cannot run; details are at the end.

# kernel: hook

← [kernel](readme.md)

Hook, event, register, remove, list, notify-only, blocking: see aos-spec/proc/hook. `llm call`, `--from`, wrong calls, exit codes: see main. Ledger, `llm tokens`: see the branch [tokens.md](tokens.md). Below, L is the endpoint of the llm kernel.

## Hooks are under L's llm

Hooks follow aos-spec/proc/hook under L's domain name `llm`:

```
L llm hook <event> add [-b|--blockable] [-t|--timeout S] [--] <target> [argv...]
L llm hook <event> rm <name>
L llm hook <event> ls
L llm hook ls [-a]
```

Store registrations under `L/llm/`; storage is up to the implementation. Keep them across restarts.

## before_call

The only event is `before_call`, fired once before an `llm call` enters the queue. Reject invalid calls with 2 immediately, without firing it.

- There is no emit.
- For registration on any other event, return a non-zero exit code. Explain in English on stdout and list existing events.

## before_call event JSON

```
{"llm": L's endpoint, "from": given name (- if not given), "preset": preset name or null, "model": model name, "args": the combined flags}
```

Include no conversation content: none of stdin's system, history, or tools.

## Hooks block but do not change

Hooks with and without `-b` follow "Notify and block" in aos-spec/proc/hook. A `-b` hook blocks this `llm call`.

Ignore stdout on exit code 0: hooks can block but cannot change arguments.

## Blocked

Return 5: blocked, so retrying will not help, unlike 1, which may succeed later. This adds a code to "llm call exit codes" in main.

- Explain in English on stdout which hook blocked the call, followed by its reason.
- Do not queue or send the call. Still add one ledger line with `rc` 5 and `in`, `out` null.

## Blocking by quota with a hook

A quota hook reads `L llm tokens` and decides whether to block.

Anyone who can call L can register or remove hooks. Names are self-reported (`--from`); changing names bypasses a name-based hook. This guards only against mistakes.

## When L's hook cannot be called

If a hook's program is missing or cannot run, follow "A hook cannot be called" in aos-spec/proc/hook: let the call through. Write one English warning line to L's stderr, which goes into `L/log`.

Queue and record the allowed call as usual.

## Details

### before_call event JSON

For `"args"` keys, remove the flag's leading `--` and replace internal `-` with `_`, for example `{"temperature": 0.2, "top_p": 0.9, "effort": "high"}`. Omit `--model` and `--from`; each has its own key.

### Blocked

For example:

```
llm kernel /home/u/aos/run/root/kernel/procs/2: blocked by before_call hook quota: alice used 200000 tokens today
```

### When L's hook cannot be called

If a quota-blocking hook is deleted or moved, everyone's calls go through, and L only adds a log line.
