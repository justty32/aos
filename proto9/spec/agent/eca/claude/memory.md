This file is the "memory" branch of the claude extension: project instructions, passing system to the CLI, auto memory off by default, and the `memory` item for keeping it in the instance.

# claude: memory

← [claude](readme.md)

system, "agent has no cwd of its own", and "Carry on from the instance": see aos-spec/agent. "A new conversation every round" and "Same conversation": see aos-spec/agent/eca. Starting the CLI, "The user's own settings are left alone", "Say so when it cannot be done", and items at the claude level: see main. Below, X is the endpoint of an eca carrying claude.

Auto memory: the folder of notes Claude Code writes and reads itself. It has one entry file, `MEMORY.md`, and one markdown file per note. The CLI decides what to note and when.

## Project instructions are left alone

The CLI reads project instructions (`CLAUDE.md`, `AGENTS.md`, `.claude/rules/`) based on cwd, and reads the user's instructions itself. These belong to the project and user, not this agent. The adapter does not create, change, or block them.

After the agent's cwd changes (see "agent has no cwd of its own" in aos-spec/agent), the next CLI start reads files from the new cwd.

## system is appended

Append the text of `X agent system` after the CLI's default system prompt; do not replace the whole prompt. Keep the CLI's instructions for its own tools.

If system changes during a conversation, use the new text from the next CLI start.

## Auto memory is off by default

With claude but without the `memory` item, the adapter turns auto memory off at CLI start.

By default, the CLI keeps auto memory per repo (or per cwd outside a repo). Agents working in the same repo and the user's sessions there would share it, with no way to tell who wrote each note.

For notes across rounds, follow "A new conversation every round" in aos-spec/agent/eca: the agent writes files itself.

## The memory item

With `memory`, enable the CLI's auto memory and keep it in `X/eca/claude/memory/`. Each agent has its own, shared with neither other agents nor the user's sessions.

- At each start, the CLI reads only the beginning of the entry file (how much is up to the CLI). It reads the rest when needed.
- aos does not check or tidy its contents. People and other programs can read, change, or delete them directly.
- It follows "Carry on from the instance": keep it after the agent stops and starts again, changes cwd, or changes the signed-in account.
- On removing `memory`, turn auto memory off from the next CLI start per "Auto memory is off by default". Keep `X/eca/claude/memory/`; adding the item again carries on with it.
- If the CLI cannot keep memory at the given location (for example the version is too old), write a warning per "Say so when it cannot be done" in main. Then turn auto memory off to avoid writing to the shared folder.

## Subagent memory is left alone

A subagent the CLI starts itself can have its own memory folder under the user's config folder or the project's `.claude/`. It is outside the instance; this spec leaves it alone.
