This file is the spec for claude, an eca extension: which jobs Claude Code's features take over and how aos stays in charge.

# claude: the claude extension

← [eca](../readme.md)

claude exists only as an eca extension. Carrying it declares that the eca's CLI is Claude Code. Claude Code has its own memory, skills, hooks, compacting, session messaging, goals, and scheduling. This spec assigns each a role: hand the job to the CLI, connect both sides, or keep it in aos.

Main covers the extension, responsibilities, and duty table. Branches cover memory, skills, hooks, compacting, conversations, and what stays with aos.

Claude Code's documentation explains its features; this spec defines only aos-side rules. Read this to use Claude Code as an eca's CLI or build the adapter.

## Why

eca uses the CLI as its model while retaining agent rules. Claude Code also takes notes, compacts, runs hooks, and messages other sessions. Without assigned responsibilities, both sides may do the same work or assume the other did it. This spec assigns each job and keeps stored content in the agent's folder where possible, so it can be carried over when the CLI changes.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | As an extension (adding, carried by default on Claude Code, removing, items, storage, restarting), responsibilities, duty table |
| Branch | [memory.md](memory.md) | Project instructions, appended system, auto memory off by default, `memory` item |
| Branch | [skills.md](skills.md) | aos-mcp tools, source skills, choosing a tool or skill, calling skills |
| Branch | [hook.md](hook.md) | CLI tool hooks, approval without a person, three CLI events as aos events |
| Branch | [compact.md](compact.md) | CLI compacting, `compact` item (on by default), screen open, failure, automatic compacting, restoration; details at the end |
| Branch | [session.md](session.md) | CLI-side storage, lost conversations, a person's screen switch; details at the end |
| Branch | [keep.md](keep.md) | What stays with aos: letters, inbox, subagents and teams, goal, timing |
| Implementation | [impl.md](impl.md) | Not required by the spec: standard adapter flags, settings, env, and CLI hooks |
| Declaration | [decl.json](decl.json) | Read-only requires of an eca carrying claude: the claude word and its two lists, the source's list, skills are not tools |

Runnable files: none. The implementation is outside this folder: eca-llm (its `claude` part) and its registered hooks in `proto9/lib/agent/eca`.
