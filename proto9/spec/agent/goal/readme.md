This file is the spec of goal, an agent extension: give an agent a goal and remind it whenever it stops by itself, until the goal is done.

# goal: the goal extension

← [agent](../readme.md)

goal exists only as an agent extension. `X agent goal set` gives a goal and registers one hook and one tool. Each time the agent finishes a round, the hook calls `goal remind` to nudge it. Once the agent uses the tool to say it is done, the nudging stops. This is syntactic sugar over hooks, tools, and emit, not a separate mechanism.

Read this if you give an agent goals or write hooks that call goal.

## Why

An agent stops after answering a round and waits for the next message. To keep it working toward a goal, someone must nudge it each time it stops. goal does this with the agent's existing hooks and tools.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | As an extension (who can add it, adding and removing, where things are, stop and start again), `goal`, `set`, `done`, `clear`, `remind`, the three events |
| Declaration | [decl.json](decl.json) | Read-only requires of an agent that carries goal: the extension is listed and the read word works, the read prints nothing exactly when the tool `goal_done` is not registered, the hook on `done` when a goal is set, `meta.json` ext; `_note` names the heading of each |
| Implementation | [impl.md](impl.md) | Not required by the spec: where the hook and the tool that `goal set` registers are |

Runnable files: none.
