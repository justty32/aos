This file is the "conversation" branch of the claude extension: the content of the same conversation is kept on the CLI's side, a new one is started and reported when it cannot be continued, and a switch made by a person in the screen is followed; details at the end.

# claude: the conversation

← [claude](readme.md)

history: see aos-spec/agent. log: see aos-spec/proc. The CLI adapter, the screen, "Same conversation", and "Three things left alone": see aos-spec/agent/eca. Starting the CLI and a round off screen: see main. `eca_session`: see the branch [hook.md](hook.md). Below, X is the endpoint of an eca carrying claude.

## The conversation's content is on the CLI's side

Per "Same conversation" in aos-spec/agent/eca, the adapter records in the instance which conversation it is. The content of that conversation (the transcript) is stored by Claude Code in the user's config folder, not in the instance; aos does not copy or change it.

So the conversation cannot be continued in these cases: the instance moved to another machine, the config folder changed to another one, the CLI deleted the old transcript when it expired, or someone deleted the transcript.

## A new conversation when it cannot be continued

If the CLI cannot find the conversation to continue, or refuses to continue it, the adapter starts a new one, records the new one, and still hands over this round. It is not treated as a first time:

- Write one English line to `X/log`: the old conversation could not be continued, why, and which one replaced it.
- Put a recap before the messages handed to the CLI this round: say that the previous conversation could not be continued, then attach the last few entries of the history on the agent's side. How many is up to the implementation.
- Emit `eca_session` with `"source"` `startup` and an extra `"lost"`: the old conversation's id.

The agent's history stays in the instance for exactly this: to fill in when the conversation cannot be continued.

If the recorded conversation is gone when the screen is opened: open the screen on a new conversation with a new id, record the new id, write the log line, and emit the event. The recap is put before the messages of the next round off screen, once.

## A person switches the conversation in the screen

After a person clears the conversation in the screen and starts over, or switches to continue another one, calls through the llm continue the conversation the screen was last in. The agent's history does not follow (see "Three things left alone" in aos-spec/agent/eca).

## What stays with the conversation on the CLI's side

The CLI's own goal, the timed tasks it scheduled, and the background work it started are kept with that conversation on the CLI's side, and aos does not know about them. When the conversation is continued, the CLI may bring some of them back. See the branch [keep.md](keep.md).

## Details

### The conversation's content is on the CLI's side

- Where the transcript is: `projects/<project>/<the conversation's id>.jsonl` under the config folder; by default `<project>` comes from cwd.
- The adapter can keep all of one agent's transcripts under the same `<project>`, whatever the cwd (env `CLAUDE_CODE_PROJECT_DIR_NAME`); whether it does is up to the implementation.
- How long old transcripts are kept is the user's setting `cleanupPeriodDays`.

### A new conversation when it cannot be continued

- If only the signed-in account changed within the same config folder: continue that conversation all the same (`--allow-account-switch`); this does not count as "cannot be continued".
- If the id is recorded but the CLI never saved that conversation (the screen was opened and closed without a word): start a new conversation under the same id; this does not count as "cannot be continued", and no recap is added.
