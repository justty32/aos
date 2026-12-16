This file is the "compacting" branch of the claude extension: the CLI compacts its conversation by itself, the `compact` item makes `X agent compact` ask the CLI to compact, and what happens while the screen is open, on failure, for automatic compacting, and afterwards; details at the end.

# claude: compacting

← [claude](readme.md)

history, system, and the llm time limit: see aos-spec/agent. `X agent compact`, "compact pauses first", "Which part is replaced", "Replacing with the summary", "compact resumes", "compact fails", "The two compact events", and "No automatic compacting": see aos-spec/agent/compact. The CLI adapter, the screen, "Same conversation", "Three things left alone", "No compacting with a new conversation every round", and the usage record: see aos-spec/agent/eca. "Slash messages are not put in": see aos-spec/agent/eca/eca-a2a. Starting the CLI, "Say so when it cannot be done", and items at the claude level: see main. `eca_compacted`: see the branch [hook.md](hook.md). Below, X is the endpoint of an eca carrying claude.

## The CLI compacts by itself

Claude Code compacts its conversation by itself when it is nearly full, and a person can ask for it in the screen. How full is the user's own setting.

Per "Three things left alone" in aos-spec/agent/eca, the agent's history does not follow. After compacting, `eca_compacted` fires.

## Without the compact item

`X agent compact` follows aos-spec/agent/compact: ask the llm once for a summary and replace the earlier part of the history on the agent's side.

The conversation on the CLI's side does not get shorter by this: the call for the summary goes into that conversation too.

## The compact item

With `compact`, `X agent compact [instructions]` asks the CLI to compact its own conversation instead, and makes no separate model call for a summary.

- Pause first per "compact pauses first"; only one runs at a time.
- Ask the CLI to compact, handing it the instructions as they are.
- On success, replace the part of the agent's history to be replaced (per "Which part is replaced", messages not answered yet are not replaced; no last K entries are kept besides) with one entry shaped per "Replacing with the summary", whose text is the summary the CLI wrote this time. If the summary cannot be obtained, write one sentence saying that everything before this was compacted by the CLI.
- Resume per "compact resumes" and emit `compacted`, with `"replaced"` and `"kept"` counted from the agent's history. `eca_compacted` fires on the CLI's side as usual.
- `-k`: how much to keep is up to the CLI and cannot be given. With `-k`, return exit code 2, explain in English on stdout, and do nothing.
- If the CLI returns usage for that run, record it per the usage record in aos-spec/agent/eca, with `kind` `compact`.

## No compacting for them while the screen is open

With `compact` and the screen open, `X agent compact` returns exit code 1; stdout says in English to ask for it in the screen, or to close the screen and call again. Nothing was started, so this is not "compact fails": the agent is not paused and no `compact_failed` is emitted. A command cannot be put into the screen (see "Slash messages are not put in" in aos-spec/agent/eca/eca-a2a).

## When there is no conversation to compact

With `compact` and no conversation on the CLI's side yet, or with an agent that starts a new conversation every round: follow "No compacting with a new conversation every round" in aos-spec/agent/eca. Return exit code 0 with one line on stdout starting with `nothing to compact`, and fire no events.

## The CLI fails to compact

If the CLI returns an error, reaches the llm time limit, or this version does not take the command: follow "compact fails". Leave history unchanged, return exit code 1 with the reason on stdout, emit `compact_failed`, and continue the original work.

## Automatic compacting is the CLI's

With `compact`, the CLI decides when to compact. The shipped automatic-compacting hook (see "No automatic compacting") does not call compact for an agent carrying `compact`.

## What to restore after compacting

system is still there after compacting. For anything else the CLI must read again afterwards, register an agent hook on `eca_compacted`, or register a CLI hook through `S/eca/claude/hooks.json`.

## Details

### The compact item

- How to ask the CLI to compact: start the CLI once off screen on the same conversation and hand it `/compact <instructions>`.
- The summary comes from the CLI's `PostCompact` hook.
- This run carries no `"round"` and is not a round; it uses the same llm time limit.
