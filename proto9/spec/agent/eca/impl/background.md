This file is the "only background work left" branch of the eca spec's implementation file: how the adapter sees that a round's turn is over while its background work goes on, and how the agent's status says so.

# eca: implementation (background work)

← [implementation](readme.md)

Nothing here is required by the spec. `X/eca/interject/` and the joined messages: see "Joining a running turn" in [main.md](main.md). The status lines and their time form: see the `impl.md` of aos-spec/agent. Below, X is the endpoint of an eca.

## When only background work is left

A `claude -p` run off screen does not end with the model's turn: it stays while a background command, subagent or watch of that turn runs (Claude Code: "Background tasks at exit").

- The adapter reads the live set from `background_tasks_changed` in the stream; each one replaces the last. Tasks marked `ambient` are not counted.
- Only background work is left when every message written is answered, no turn of the main conversation runs, and the set is not empty. A subagent's own events are not a turn of the main conversation.
- While that holds, the adapter keeps `X/eca/interject/background`, `{"since", "tasks": [{"type", "what"}]}`; `since` is when it began. A turn the CLI starts by itself removes the file.

Only a Claude Code round off screen whose prompt does not start with `/` has this, one put back by `ctl retry` too. With the screen open no round waits for background work. codex, pi and agy report no such set.

## The status line

While the file is there, `X agent status` has one more line:

`background: only background work left since <UTC>: <n> (<type> <what>; …)`

It names at most three tasks. `AOS_ECA_BACKGROUND_TEXT` in the agent's env replaces the words `only background work left`; the rest is fixed, since programs read it.
