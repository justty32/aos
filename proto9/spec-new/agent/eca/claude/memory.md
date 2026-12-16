This file is the "memory" branch of the claude extension: project instruction files are left alone, how system reaches the CLI, auto memory is off by default, and the `memory` item that keeps auto memory in the instance; details at the end.

# claude: memory

← [claude](readme.md)

system, "agent has no cwd of its own", and "Carry on from the instance": see aos-spec/agent. "A new conversation every round" and "Same conversation": see aos-spec/agent/eca. Starting the CLI, "The user's own settings are left alone", "Say so when it cannot be done", and items at the claude level: see main. Below, X is the endpoint of an eca carrying claude.

Auto memory: the folder of notes Claude Code writes and reads by itself. It has one entry file, `MEMORY.md`, and one markdown file per note; the CLI decides what to note and when.

## Project instructions are left alone

The CLI reads the project's instruction files (`CLAUDE.md`, `AGENTS.md`, `.claude/rules/`) by its cwd, and the user's own, by itself. Those belong to the project and the user, not to this agent: the adapter does not create, change, or block them.

After the agent's cwd changes (see "agent has no cwd of its own" in aos-spec/agent), the next start of the CLI reads the new cwd's files.

## system is appended

Hand the text of `X agent system` to the CLI appended after its own default system prompt; do not replace the whole prompt. The CLI's instructions for its own tools stay.

If system changes in the middle of a conversation, use the new text from the next start of the CLI.

## Auto memory is off by default

With claude but without the `memory` item, the adapter turns auto memory off when it starts the CLI.

By default the CLI keeps auto memory per repo (or per cwd outside a repo). Several agents working in the same repo, and the sessions the user opens there, would write into the same one, and nobody could tell who noted what.

For notes across rounds, follow "A new conversation every round" in aos-spec/agent/eca: the agent writes them into files itself.

## The memory item

With `memory`, the CLI's auto memory is on and kept in `X/eca/claude/memory/`. Each agent has its own; it is not shared with other agents or with the user's own sessions.

- At each start the CLI reads only the beginning of the entry file (how much is up to the CLI); it reads the rest when needed.
- aos does not check or tidy what is in it. People and other programs can read, change, and delete it directly.
- It follows "Carry on from the instance": it stays the same one after the agent stops and starts again, changes cwd, or changes the signed-in account.
- Removing `memory`: from the next start of the CLI, turn auto memory off per "Auto memory is off by default". Keep `X/eca/claude/memory/`; adding the item again carries on with it.
- If the CLI will not keep it in the given place (for example the version is too old): write a warning line per "Say so when it cannot be done" in main. The adapter then turns auto memory off, so that it does not write into the shared one.

## Subagent memory is left alone

A subagent the CLI starts by itself can have a memory folder of its own, under the user's config folder or the project's `.claude/`. It is not in the instance, and this spec leaves it alone.

## Details

### system is appended

- How: `--append-system-prompt`.
- Claude Code records the first system prompt on the conversation and reuses it. When the adapter sees that system differs from what it handed over last time, it tells the CLI to read it again for that start (`--system-prompt-snapshot off`).

### Auto memory is off by default

How: `"autoMemoryEnabled": false` in the settings the adapter hands over.

### The memory item

How: `"autoMemoryEnabled": true` in the settings the adapter hands over, and `"autoMemoryDirectory"` set to the absolute path of `X/eca/claude/memory`. Create the folder first if it is missing.
