This file covers the branch "Hooks and events" of the agent spec: registering hooks under agent, an object that is also an llm kernel, built-in events, reserved before_ names, blocking, emit, and started.

# agent: hooks and events

← [agent](readme.md)

The hook interface (register, remove, list, notify-only and blocking, event ids, `AOS_HOOK_EVENT`): see aos-spec/proc/hook. Round, failed llm call, ask, chat, `ctl cancel`, `ctl retry`, status, "Carry on from the instance": see main. Below, X is an agent's endpoint.

## Registering hooks

### Hooks are registered under agent

Per aos-spec/proc/hook, register hooks under the domain name agent: `X agent hook <event> add …`, `X agent hook <event> rm <name>`, `X agent hook <event> ls [-l]`, `X agent hook ls [-a|-l]` (`-l`: every hook, its time limit in seconds as a last column).

- The event JSON always has `"agent"`: this agent's endpoint (absolute path). A hook uses it to call back (say, status…). It is not passed when a tool is called.
- Set the extra env variable `AOS_HOOK_EVENT` when calling hooks for both built-in and emitted events.

### One object that is both agent and llm kernel

When one object is both an agent and an llm kernel, both sides use the same hook interface, and the object itself bears the risk of name clashes.

## Events

### Built-in events

Event ids follow "Events" in aos-spec/proc/hook. The agent sends these built-in events:

- `received`: a message is accepted.
- `done`: a round is answered.
- `tool`: a tool call finishes.
- `llm_failed`: an llm call fails.
- `status`: the status changes.
- `cancelled`: messages are cancelled.
- `started`: the agent starts.
- `before_received`: before accepting a message. `before_tool`: before calling a tool. `before_llm`: before asking the model.

Events identified as built-in by other branches also count.

### done

Send this when a round is answered. A round that ends without an answer (for example a failed llm call or `ctl cancel`) sends no `done`.

The event JSON also has:

- `"ids"`: `[id of a message this round answered, ...]`. These are the messages it took in, including those of a stopped round that went along with it.
- `"answer"`: the answer, the same text ask and listen give for these messages.
- `"tools"`: the number of tool calls in the round.
- `"pending"`: how many messages are accepted but not yet taken into any round when this one is answered, for example those queued with `--queue` and those said after its last model call started.

### cancelled

Send this when `ctl cancel` (with or without an id) cancels messages, whether from the running round or stopped messages. The event JSON has `"agent"` and `"ids": [id of a cancelled message, ...]`; with an id given, `"ids"` contains only that id.

### llm_failed

The event JSON also has the exit code: `{"agent", "exit": exit code of this llm call}`.

- `exit` is the number the llm returned. For an llm kernel, see "llm call exit codes" in aos-spec/llm/kernel: 1 means trying later may work; 2 means the call is wrong; 5 means an llm kernel hook blocked it and retrying will not help.
- The llm program returns 125 when it sends a request itself and the other side sends no end frame (see "Exit codes and frames" in aos-spec/base/req).
- If the llm returns 0 but the reply is not one `{"text", "calls"}` message, `exit` is 0.
- If no llm is set or it cannot be called (path missing, not runnable, and so on; see "Cannot be called, and ran and failed" in aos-spec/base/req), `exit` is null.

To retry, register a hook on `llm_failed`. It reads `"exit"` and decides whether to call `ctl retry` on `"agent"`. The hook decides how long to wait and the maximum number of attempts.

### before_ is reserved for built-ins

Event names starting with `before_` are reserved for built-ins. Registering on a nonexistent `before_` event (with or without `-b`) returns a non-zero exit code; stdout explains in English and lists the existing `before_` events.

### When blocked

When blocked, use the hook's stdout as the reason (see "The reason for a block" in aos-spec/proc/hook).

- Blocking a tool: return the reason to the model as this call's result, as with failed argument checks.
- Blocking acceptance of a message: say and ask exit non-zero, with the reason on stdout.
- Blocking a model call: treat it as a failed llm call in main. The round stops, and the agent returns to idle; `ctl retry` covers it. ask ends with exit code 3 per "ask on a failed llm call", with the reason `blocked`; chat prints one line `(llm blocked: <reason>)`.

### A hook that cannot be called lets it pass

If a hook cannot be called, let the action pass per "A hook cannot be called" in aos-spec/proc/hook; this does not count as a block.

## emit

### emit

Events can also be sent from outside. Anyone who can say to the agent can emit, including its own tools.

`X agent emit <event>`: send an event. Pass the content from stdin unchanged to registered hooks as their stdin. Do not add `"agent"`; the sender adds it if needed.

- Event ids follow "Events" in aos-spec/proc/hook. Built-in event names are reserved and cannot be emitted; neither can names starting with `before_`. If an event cannot be sent, return a non-zero exit code with the reason on stdout.
- Hooks can be registered on any event id, not only built-in events.

### Emitted events only notify

Emitted events only notify: run every hook registered on them as notify (`-b` can only be registered on names starting with `before_`, so it never applies).

Having no registered hooks is not an error. Exit code 0 means the event was sent; do not wait for hooks to finish.

### Emitted names are not reserved

Apart from names forbidden above, names are not reserved. Others can emit an event that an extension emits; a hook that must distinguish real from fake checks the content. Clashes between new built-in event names and names others emit are not handled.

## started

### started

Send this built-in event once on every start: the first start and every restart (kernel start, wake, automatic wake when the kernel restarts).

Event JSON: `{"agent", "init": true or false}`.

- true: the first start, from the source, or a start with nothing kept. Saved data that is there but cannot be read is not "nothing kept": the agent does not start ("Carrying on after a new install" in aos-spec/proc/updatable).
- false: starting again after a stop or sleep, per "Carry on from the instance" in main.
- The event does not distinguish start from wake or say how the agent last stopped.

### When started fires

Send it after the agent can accept messages but before it starts work. Hooks calling back (say, emit, status…) can reach it.

It is not guaranteed to be the first event of this start. Do not wait for hooks to finish.

### started only notifies

Its name does not start with `before_`, so `-b` cannot be registered on it. A hook failure (non-zero exit code, crash, timeout) does not affect startup. To stop the agent, the hook calls `ctl stop` on `"agent"` itself.

Add no event for stopping: `status` is already sent when the agent becomes stopping.

### Hooks that receive started

On the first start, only hooks registered by default in the source receive it (`S/agent/hooks/started/notify/`, see the branch [source.md](source.md)). Hooks registered while running receive it only from the next restart.

The source's one-shot `agent ask` does not send started.
