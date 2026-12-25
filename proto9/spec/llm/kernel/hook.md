This file is the "hook" branch of the llm kernel spec: registration, `before_call`, hooks that read the content, blocking with exit code 5, and letting calls through when a hook cannot run; details are at the end.

# kernel: hook

← [kernel](readme.md)

Hook, event, register, remove, list, notify-only, blocking: see aos-spec/proc/hook. `llm call`, `--from`, wrong calls, exit codes: see main. Ledger, `llm tokens`: see the branch [tokens.md](tokens.md). Below, L is the endpoint of the llm kernel.

## Hooks are under L's llm

Hooks follow aos-spec/proc/hook under L's domain name `llm`:

```
L llm hook <event> add [-b|--blockable] [-t|--timeout S] [--content] [--] <target> [argv...]
L llm hook <event> rm <name>
L llm hook <event> ls
L llm hook ls [-a]
```

Store registrations under `L/llm/`; storage is up to the implementation. Keep them across restarts.

## before_call

The only event is `before_call`, fired before an `llm call` enters the queue. Reject invalid calls with 2 immediately, without firing it.

- There is no emit.
- If L later chooses a model for a waiting call that the hooks have not seen (as the standard llm kernel does for a preset with a list of models, see aos-spec/llm/kernel/impl), fire it again for that model before the call waits for it or is sent. Meanwhile the call steps aside: the calls behind it may be judged and sent. Then it is judged again where it stands.
- Stopping, the caller hanging up, and `drop` end a call at once while its hooks run, the first time too (before the call is queued; only stopping and hanging up apply then). Ignore what they answer then: stopping gets 1, and a call whose caller left is booked with `rc` null.
- For registration on any other event, return a non-zero exit code. Explain in English on stdout and list existing events.

## before_call event JSON

```
{"llm": L's endpoint, "from": the caller's name (`--from`, or `"agent"` in stdin; `-` if neither), "preset": preset name or null, "model": model name, "args": the combined flags}
```

Include no conversation content (none of stdin's system, history, or tools) unless the hook was added with `--content`.

## A hook that reads the content

`--content` is L's own flag on `add` (see "Register: add" in aos-spec/proc/hook). Only a hook added with it gets the conversation: its event JSON has one more key, `"content"`, this call's stdin as L received it. Every other hook gets the event without it. This holds for `-b` and notify-only hooks alike.

- `ls` shows such a hook with one more column after target: `content`.
- Adding one writes one line to L's log naming the hook and the event. An implementation may report it further, for example to whoever looks after L.
- L keeps the content out of its log, its ledger, and the lines it writes itself.
- A reason printed by such a hook reaches the caller unchanged, and the caller's model may read it. Make it a fixed short sentence that quotes none of the content.

## Hooks block but do not change

Hooks with and without `-b` follow "Notify and block" in aos-spec/proc/hook. A `-b` hook blocks this `llm call`.

Ignore stdout on exit code 0: hooks can block but cannot change arguments.

## Blocked

Return 5: blocked, so retrying will not help, unlike 1, which may succeed later. This adds a code to "llm call exit codes" in main.

- Explain in English on stdout which hook blocked the call, followed by its reason.
- Do not queue or send the call. Still add one ledger line with `rc` 5 and `in`, `out` null.

## Blocking by quota with a hook

A quota hook reads `L llm tokens` and decides whether to block.

Anyone who can call L can register or remove hooks. Names are self-reported (`--from`, or `"agent"` in stdin); changing names bypasses a name-based hook. This guards only against mistakes. A caller in a box that has only the door cannot do either (see [door.md](door.md)).

## When L's hook cannot be called

If a hook's program is missing or cannot run, follow "A hook cannot be called" in aos-spec/proc/hook: let the call through. Write one English warning line to L's stderr, which goes into `L/log`.

Queue and record the allowed call as usual.

## Details

### before_call event JSON

For `"args"` keys, remove the flag's leading `--` and replace internal `-` with `_`, for example `{"temperature": 0.2, "top_p": 0.9, "effort": "high"}`. Omit `--model` and `--from`; each has its own key (`"from"` is also what `"agent"` in stdin gives).

### A hook that reads the content

For example:

```
{"llm": "/home/u/aos/run/root/kernel/procs/2", "from": "alice", "preset": null, "model": "smart-good", "args": {}, "content": {"system": "...", "history": [...], "tools": [...]}}
```

- `"content"` comes last, after the keys every hook gets.
- A notify-only hook gets it when its turn in the notify queue comes. L holds it in memory until then and writes it nowhere.

### Blocked

For example:

```
llm kernel /home/u/aos/run/root/kernel/procs/2: blocked by before_call hook quota: alice used 200000 tokens today
```

### When L's hook cannot be called

If a quota-blocking hook is deleted or moved, everyone's calls go through, and L only adds a log line.
