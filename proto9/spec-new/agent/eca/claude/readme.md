This file is the spec for claude, an eca extension: for an eca whose CLI is Claude Code, which aos duties Claude Code's own features take over, and how aos stays in charge.

# claude: the claude extension

← [eca](../readme.md)

claude exists only as an eca extension. An eca carrying it declares that its CLI is Claude Code. Claude Code has its own memory, skills, hooks, compacting, messaging between sessions, goals, and scheduling. This spec matches each one to an aos duty: hand it over, join the two sides, or keep using aos's.

Main covers being an extension, who is in charge of what (aos declares and the CLI does, the user's own settings are left alone, what is handed over stays in the instance, say so when it cannot be done, agents still talk through aos), and the duty table. Each branch covers one area: memory, skills, hooks, compacting, the conversation, and what stays with aos.

How to use Claude Code's features is in its own documentation; this spec has only the rules on the aos side. Read this to use Claude Code as an eca's CLI, or to build the CLI adapter.

## Why

eca uses the CLI as the model, and the agent rules stay unchanged. Claude Code also takes notes, compacts its conversation, runs hooks, and talks to other sessions by itself: the same job is done once on each side, or each side assumes the other did it. This spec settles who does each job. What is handed over still stays in the agent's own folder, so it can go along when the CLI is changed.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | As an extension (who can add it, adding and removing, items at this level, where its things are, stopping and starting again), who is in charge of what, the duty table |
| Branch | [memory.md](memory.md) | Memory: project instructions are left alone, system is appended, auto memory is off by default, the `memory` item |
| Branch | [skills.md](skills.md) | Skills: tools still go through aos-mcp, skills come from the source, tool or skill, how to call one |
| Branch | [hook.md](hook.md) | Hooks: the CLI's own tools are blocked with the CLI's hooks, a step nobody can approve, three CLI events become aos events |
| Branch | [compact.md](compact.md) | Compacting: the CLI compacts by itself, the `compact` item, while the screen is open, failure, automatic compacting, what to restore afterwards; details at the end |
| Branch | [session.md](session.md) | The conversation: its content is on the CLI's side, a new one when it cannot be continued, a person switching it in the screen; details at the end |
| Branch | [keep.md](keep.md) | What stays with aos: letters, the inbox, subagents and agent teams, goal, timing |
| Implementation | [impl.md](impl.md) | Not required by the spec: which flags, settings, env, and hook events of Claude Code the standard adapter uses for each rule |

Runnable files: none. The implementation is outside this folder: eca-llm (its `claude` part) and the hooks it registers, in `proto9/experiments/agent-1207`.
