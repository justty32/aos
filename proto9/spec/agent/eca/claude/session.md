This file is the "conversation" branch of the claude extension: CLI-side storage, starting and reporting a new conversation when continuation fails, and following a person's switch in the screen; details are at the end.

# claude: the conversation

← [claude](readme.md)

history: see aos-spec/agent. log: see aos-spec/proc. The CLI adapter, the screen, "Same conversation", and "Three things left alone": see aos-spec/agent/eca. Starting the CLI and a round off screen: see main. `eca_session`: see the branch [hook.md](hook.md). Below, X is the endpoint of an eca carrying claude.

## The conversation's content is on the CLI's side

Per "Same conversation" in aos-spec/agent/eca, the adapter records the conversation's identity in the instance. Claude Code stores its content (the transcript) in the user's config folder, not the instance. aos does not copy or change it.

The conversation therefore cannot be continued if the instance moves to another machine, the config folder changes, the CLI deletes the old transcript on expiry, or someone deletes the transcript.

## A new conversation when it cannot be continued

If the CLI cannot find or refuses to continue the conversation, the adapter starts and records a new one and still passes it this round. Do not treat this as a first start:

- Write one English line to `X/log` explaining why the old conversation could not be continued and which one replaced it.
- Prepend a recap to the messages passed to the CLI this round: say the previous conversation could not be continued, then attach the last few entries from the agent's history. The implementation decides how many.
- Emit `eca_session` with `"source"` `startup` and an extra `"lost"`: the old conversation's id.

The agent keeps history in the instance to provide context when a conversation cannot be continued.

If the recorded conversation is gone when opening the screen, open a new conversation with a new id. Record the id, write the log line, and emit the event. Prepend the recap once, to the next round off screen. Only an open that goes ahead does this: when open refuses (for example "When the guard cannot be attached" in aos-spec/agent/eca/guard), the recorded conversation and its marks stay as they were.

## A person switches the conversation in the screen

If a person clears the screen's conversation and starts over, or switches to another conversation, calls through the llm continue the conversation last used in the screen. The agent's history does not change with it (see "Three things left alone" in aos-spec/agent/eca).

A copy of the conversation that the CLI moves to the background as the screen is left ("move to background") is not such a switch: it goes on under an id of its own, and the agent continues the conversation the screen had.

## What stays with the conversation on the CLI's side

The CLI keeps its own goal, scheduled tasks, and background work with the conversation; aos does not know about them. Continuing the conversation may restore some of them. See the branch [keep.md](keep.md).

## Details

### A new conversation when it cannot be continued

- If only the signed-in account changes within the same config folder, continue the conversation; this does not count as "cannot be continued".
- If the id is recorded but the CLI never saved the conversation (the screen was opened and closed without a message), start a new conversation with the same id. This does not count as "cannot be continued"; add no recap.
