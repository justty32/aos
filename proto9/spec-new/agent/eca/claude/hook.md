This file is the "hooks" branch of the claude extension: the CLI's own tools are blocked with Claude Code's hooks, which come from the source; a step nobody can approve; and three CLI events become aos events; details at the end.

# claude: hooks

← [claude](readme.md)

hook, events, emit, "Emitted events only notify", "Emitted names are not reserved", `before_tool`, `tool`, `done`, and `AOS_AGENT_SELF`: see aos-spec/agent. log: see aos-spec/proc. The CLI adapter, the screen, "Three things left alone", and "The steps event file": see aos-spec/agent/eca. Starting the CLI, a round off screen, and "The user's own settings are left alone": see main. Below, X is the endpoint of an eca carrying claude and S is its source.

The CLI's hooks: programs Claude Code runs on its own events (before and after a tool call, at the end of a turn, when a conversation starts, after compacting…). The agent's hooks are registered on the agent's events; the two kinds are separate.

## eca's own hooks stay

The hooks that eca and its extensions register on the CLI (eca-a2a's, the steps') stay, with or without claude.

## The CLI's own tools are blocked with the CLI's hooks

The CLI's own tools (for example Bash, Write) do not go through the agent, and the agent's `before_tool` and `tool` do not see them; that stays so with claude. To block them, watch them, or change their arguments, use the CLI's hooks, which come from the source.

`S/eca/claude/hooks.json`: its content has the shape of the `"hooks"` part of a Claude Code settings file. Each time the adapter starts the CLI, it merges this with eca's own hooks and hands them to the CLI.

- These hooks run with `AOS_AGENT_SELF` in their env, so they can find this agent.
- If the file is there but cannot be read (not JSON, not an object): do not start the CLI. A round off screen counts as a failed llm call, and open returns a non-zero exit code; stdout says in English which file and why. If what should block cannot be attached, the CLI must not run.
- No such file means no hooks from the source; it is not an error.
- The user's own hooks and the project's hooks still run; this spec leaves them alone.

## A step nobody can approve

Nobody is there in a round off screen. A step the CLI does only after a person approves gets no answer, and the CLI treats it as denied.

Which steps need no asking is set by the flags on the llm line and the user's own settings; this spec leaves that alone. The adapter pre-approves only the agent's tools (those through aos-mcp).

## Three CLI events become aos events

With claude, the hooks the adapter registers emit three CLI events as agent events:

| Event | When | Extra keys in the event JSON |
|---|---|---|
| `eca_session` | The CLI begins a conversation: just started, continued one, cleared and started over, or compacted | `"session"`: that conversation's id; `"source"`: one of `startup`, `resume`, `clear`, `compact` |
| `eca_stop` | The CLI finishes a turn; a turn ended by an error counts too | `"hook"`: the CLI hook event it came from, `Stop` or `StopFailure`; `"error": true` when it ended by an error |
| `eca_compacted` | The CLI finishes compacting the conversation once | `"trigger"`: `manual` or `auto` |

- They only notify (see "Emitted events only notify" in aos-spec/agent), and the names are not reserved.
- They fire for turns a person types in the screen too: these are the CLI's events, not agent rounds. The agent's `done` still covers only the agent's own rounds.
- If one cannot be emitted (for example the agent has stopped), drop it: do not retry, and do not affect the CLI.
- Events that are too frequent (every tool call) are not passed on. To see every step, read "The steps event file" in aos-spec/agent/eca.

## Details

### The CLI's own tools are blocked with the CLI's hooks

- How they are handed over: written into `"hooks"` in the settings the adapter hands over.
- How to block and how to change arguments follow Claude Code's hooks: the event before a tool call is `PreToolUse`.
- `claude -p` ends without waiting for hooks that are still running: at the end of a round off screen, a slow hook may be cut off.

### Three CLI events become aos events

The matching Claude Code hook events: `eca_session` is `SessionStart`; `eca_stop` is `Stop` and `StopFailure`; `eca_compacted` is `PostCompact`.
