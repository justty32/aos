This file is the "hooks" branch of the claude extension: source-defined CLI hooks, steps nobody can approve, and three CLI events emitted as aos events.

# claude: hooks

← [claude](readme.md)

hook, events, emit, "Emitted events only notify", "Emitted names are not reserved", `before_tool`, `tool`, `done`, and `AOS_AGENT_SELF`: see aos-spec/agent. log: see aos-spec/proc. The CLI adapter, the screen, "Three things left alone", and "The steps event file": see aos-spec/agent/eca. Starting the CLI, a round off screen, and "The user's own settings are left alone": see main. Below, X is the endpoint of an eca carrying claude and S is its source.

The CLI's hooks are programs Claude Code runs on its own events (before and after a tool call, at the end of a turn, when a conversation starts, after compacting…). The agent's hooks are registered on agent events; the two kinds are separate.

## eca's own hooks stay

The hooks eca and its extensions register on the CLI (for eca-a2a, steps, the guard: aos-spec/agent/eca/guard, and memory kills: aos-spec/agent/eca/kernel/impl/mem) remain, with or without claude.

## The CLI's own tools are blocked with the CLI's hooks

The CLI's own tools (for example Bash, Write) do not go through the agent. The agent's `before_tool` and `tool` do not see them; claude does not change this. To block or watch them, or change their arguments, use CLI hooks from the source.

`S/eca/claude/hooks.json` has the format of the `"hooks"` part of a Claude Code settings file. At each CLI start, the adapter merges it with eca's own hooks and passes them to the CLI.

- These hooks get `AOS_AGENT_SELF` in env so they can find this agent.
- If the file exists but cannot be read (not JSON or not an object), do not start the CLI. For a round off screen, count this as a failed llm call; for open, return a non-zero exit code. stdout explains in English which file and why. If hooks that should block cannot be attached, the CLI must not run.
- A missing file means no hooks from the source; it is not an error.
- The user's and project's hooks still run; this spec leaves them alone.

## A step nobody can approve

No person is present in a round off screen. If a step needs a person's approval, no answer is given, and the CLI treats it as denied.

Flags on the llm line and the user's settings decide which steps need no approval; this spec leaves that alone. The adapter pre-approves only the agent's tools (those through aos-mcp).

## Three CLI events become aos events

With claude, the adapter's registered hooks emit three CLI events as agent events:

| Event | When | Extra keys in the event JSON |
|---|---|---|
| `eca_session` | The CLI starts, resumes, clears, or compacts a conversation | `"session"`: that conversation's id; `"source"`: one of `startup`, `resume`, `clear`, `compact` |
| `eca_stop` | The CLI finishes a turn, including one ended by an error or stopped | `"hook"`: the source CLI hook event, `Stop`, `StopFailure`, or `Interrupt` (in a screen with eca-a2a, the turn was stopped by one Escape: see aos-spec/agent/eca/eca-a2a/interrupt); `"error": true` if it ended by an error |
| `eca_compacted` | The CLI finishes compacting a conversation | `"trigger"`: `manual` or `auto` |

- They only notify (see "Emitted events only notify" in aos-spec/agent), and their names are not reserved.
- They also fire for turns a person types in the screen: these are CLI events, not agent rounds. The agent's `done` still covers only its own rounds.
- If an event cannot be emitted (for example the agent has stopped), drop it without retrying or affecting the CLI.
- Do not forward frequent events (every tool call). To see every step, read "The steps event file" in aos-spec/agent/eca.
