This file is the "a new conversation every round" branch of the eca spec: while the screen is closed, each round starts a new conversation instead of continuing the last one; and no compacting without `AOS_AGENT_SELF`.

# eca: a new conversation every round

← [eca](readme.md)

history, `X agent llm`, and `before_llm`: see aos-spec/agent. llm-self: see aos-spec/agent/llm-self. `X agent compact`, "Which part is replaced", "compact resumes", and "compact fails": see aos-spec/agent/compact. The CLI adapter, "Same conversation", "Blocked while the screen is open", and "The adapter uses AOS_AGENT_SELF": see main.

## A new conversation every round

The CLI adapter can be set to "a new conversation every round": while the screen is closed, each round starts a new conversation instead of continuing the last one.

- Still record the new conversation's id (as in "Same conversation" in main). Opening the screen later continues the last round's conversation.
- While the screen is open, follow "Blocked while the screen is open" in main (or an eca extension puts the messages into the screen's conversation); this setting has no effect.
- The agent side stays unchanged: record history as usual, and keep the llm interface the same. It remembers only what is in the CLI conversation, so the agent itself writes anything it needs across rounds into files (for example its workplace's notes.md).
- How to set this (an adapter flag or something else) and what `X agent llm` then prints are up to the implementation.

### No compacting with a new conversation every round

An eca set to a new conversation every round does not compact: `X agent compact` calls no model and leaves history unchanged. Return exit code 0, with one line on stdout starting with `nothing to compact` and saying this agent starts a new conversation every round. This is the "not done" case in "Which part is replaced" in aos-spec/agent/compact: fire no events, and continue per "compact resumes".

### No compacting without AOS_AGENT_SELF

Without `AOS_AGENT_SELF` the CLI adapter does not know the agent ("The adapter uses AOS_AGENT_SELF" in main), so it has no conversation of the agent: each call is a new conversation of its own. The CLI would answer the summary request without the entries it replaces.

So when the call for the summary of `X agent compact` would go out without `AOS_AGENT_SELF` (the agent does not carry llm-self), the agent does not call the llm. This is "compact fails": history unchanged, exit code 1, stdout says why in English, `compact_failed` fires. It is looked at when the call goes out, after `before_llm`, so a hook that takes llm-self off meanwhile counts. "No compacting with a new conversation every round" is looked at first.

## A fork's recap

For a round with an agent endpoint and no session id to resume, including with `--fresh`, read `X/eca/fork-recap.txt` if it exists. Put its text before the round's prompt, separated by a blank line. Do not use it for compact.

If the turn that used the recap succeeds (exit code 0), remove the file. A failed turn leaves it in place for the next try. While the file is there and there is no session id to resume, `eca open` is refused: a new conversation started by the screen would never get the recap. `agent clear` removes the file.
