This file is the "a new conversation every round" branch of the eca spec: while the screen is closed, each round starts a new conversation instead of continuing the last one.

# eca: a new conversation every round

← [eca](readme.md)

history and `X agent llm`: see aos-spec/agent. `X agent compact`, "Which part is replaced", and "compact resumes": see aos-spec/agent/compact. The CLI adapter, "Same conversation", and "Blocked while the screen is open": see main.

## A new conversation every round

The CLI adapter can be set to "a new conversation every round" (for example with eca-llm's own `--fresh`): while the screen is closed, each round starts a new conversation instead of continuing the last one.

- Still record the new conversation's id (as in "Same conversation" in main). Opening the screen later continues the last round's conversation.
- While the screen is open, follow "Blocked while the screen is open" in main (or an eca extension puts the messages into the screen's conversation); this setting has no effect.
- The agent side stays unchanged: record history as usual, and keep the llm interface the same. It remembers only what is in the CLI conversation, so the agent itself writes anything it needs across rounds into files (for example its workplace's notes.md).
- How to set this (an adapter flag or something else) and what `X agent llm` then prints are up to the implementation.

### No compacting with a new conversation every round

An eca with `--fresh` does not compact: `X agent compact` calls no model and leaves history unchanged. Return exit code 0, with one line on stdout starting with `nothing to compact` and saying this agent starts a new conversation every round. This is the "not done" case in "Which part is replaced" in aos-spec/agent/compact: fire no events, and continue per "compact resumes".
