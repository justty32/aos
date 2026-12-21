This file is the "compacting" branch of the claude extension: the CLI's own compacting, the `compact` item and its default, behavior while the screen is open, failures, automatic compacting, and what to restore; details are at the end.

# claude: compacting

← [claude](readme.md)

history, system, and the llm time limit: see aos-spec/agent. `X agent compact`, "compact pauses first", "Which part is replaced", "Replacing with the summary", "compact resumes", "compact fails", "The two compact events", and "No automatic compacting": see aos-spec/agent/compact. The CLI adapter, the screen, "Same conversation", "Three things left alone", "No compacting with a new conversation every round", "No compacting without AOS_AGENT_SELF", and the usage record: see aos-spec/agent/eca. "Slash messages are not put in": see aos-spec/agent/eca/eca-a2a. Starting the CLI, "Say so when it cannot be done", and items at the claude level: see main. `eca_compacted`: see the branch [hook.md](hook.md). Below, X is the endpoint of an eca carrying claude (see "Claude Code ecas carry claude by default" in main).

## The CLI compacts by itself

Claude Code compacts its conversation automatically when nearly full. A person can also request compacting in the screen. The user sets the threshold.

Per "Three things left alone" in aos-spec/agent/eca, the agent's history does not change with it. After compacting, `eca_compacted` fires.

## compact is on by default

`X agent compact` means the same on every agent; on an eca carrying claude, the CLI's own compacting is used instead of the summary call of aos-spec/agent/compact. Without claude, `X agent compact` follows aos-spec/agent/compact (see "Who can add claude" in main).

- An eca carrying claude carries `compact` unless it was taken off. Nothing registered means carried.
- `X eca claude ext rm compact` takes it off and registers that in the claude level's list in the instance (see "The list is a record" in aos-spec/base/ext). `X eca claude ext add compact` takes it on again. Either counts from the next `X agent compact`.
- If the llm line carries its own settings file (see "The user's own settings are left alone" in main), the CLI's compacting cannot be seen; if the CLI is not Claude Code, it has none. Then `compact` does not apply, and `X agent compact` follows aos-spec/agent/compact. `X eca claude ext ls` still lists `compact`, followed by one English warning line saying that it does not apply and why.
- Whether the CLI compacts is worked out at the start of `X agent compact`; a hook changing the list meanwhile takes effect at the next one.

## Without the compact item

With `compact` taken off, `X agent compact` follows aos-spec/agent/compact: ask the llm once for a summary and replace the earlier part of the agent's history.

This does not shorten the CLI's conversation: the summary request enters that conversation too.

## The compact item

With `compact`, `X agent compact [instructions]` instead asks the CLI to compact its own conversation. Make no separate model call for a summary.

- Hold the agent first per "compact pauses first"; run only one compact at a time.
- Ask the CLI to compact, passing the instructions unchanged.
- On success, replace the relevant part of the agent's history with one entry per "Replacing with the summary". Follow "Which part is replaced", but keep only unanswered messages, not an additional last K entries. Use the summary the CLI just wrote as the entry's text. If it is unavailable, write one sentence saying that the CLI compacted everything before this.
- Resume per "compact resumes" and emit `compacted`. Count `"replaced"` and `"kept"` from the agent's history. `eca_compacted` fires on the CLI's side as usual.
- `-k`: the CLI decides how much to keep; it cannot be specified. If given, return exit code 2, explain in English on stdout, and do nothing.
- If the CLI returns usage for this run, record it per the usage record in aos-spec/agent/eca, with `kind` `compact`.

## No compacting for them while the screen is open

With `compact` and the screen open, `X agent compact` returns exit code 1. stdout says in English to request compacting in the screen, or close the screen and call again. Nothing has started, so this is not "compact fails": do not pause the agent or emit `compact_failed`. A command cannot be put into the screen (see "Slash messages are not put in" in aos-spec/agent/eca/eca-a2a).

## Without AOS_AGENT_SELF

With or without `compact`, when the call for the summary would go out without `AOS_AGENT_SELF`, follow "No compacting without AOS_AGENT_SELF" in aos-spec/agent/eca: the CLI is not started, and this is "compact fails". It holds also when the start of `X agent compact` worked out that the CLI compacts and a hook took llm-self off before the call.

## When there is no conversation to compact

With `compact` and no CLI conversation yet, or with an agent that starts a new conversation every round (looked at first, before `-k` and the screen), follow "No compacting with a new conversation every round" in aos-spec/agent/eca. Return exit code 0 with one line on stdout starting with `nothing to compact`, and fire no events.

## The CLI fails to compact

If the CLI returns an error, reaches the llm time limit, or does not accept the command in this version, follow "compact fails". Leave history unchanged, return exit code 1 with the reason on stdout, emit `compact_failed`, and continue the original work.

## Automatic compacting is the CLI's

With `compact`, the CLI decides when to compact. The shipped automatic-compacting hook (see "No automatic compacting") does not call compact for an eca carrying this claude-level `compact` item.

## What to restore after compacting

system remains after compacting. For anything else the CLI must reread, register an agent hook on `eca_compacted`, or a CLI hook through `S/eca/claude/hooks.json`.

## Details

### The compact item

- This run carries no `"round"` and is not a round; use the same llm time limit.
