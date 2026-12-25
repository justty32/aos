This file is the implementation file of the eca-a2a extension: which CLIs have an inbox here, how a message is wrapped for Claude Code's inbox, how long delivery may take, how the switch is turned off, and how a turn in the screen is stopped.

# eca-a2a: implementation

← [eca-a2a](readme.md)

Nothing in this file is required by the spec: another implementation may support other CLIs, wrap messages another way, or choose another number.

## Put into the screen first

- Only Claude Code has an inbox here; codex and pi have none, so for them the switch is in effect off.
- The inbox is the socket Claude Code names in `CLAUDE_CODE_MESSAGING_SOCKET` in the env of its `SessionStart` hook. The screen's hooks are given with `--settings X/eca/a2a/settings.json`: `SessionStart`, `UserPromptSubmit`, `Stop`, `StopFailure`, `Interrupt`, `PreCompact`, and `PostCompact`, each running `eca-a2a-hook X`, with `"crossSessionInbound": "accept"`.
- When the CLI has told no inbox yet (no `SessionStart` seen), eca-llm looks once at the screen's visible text (`tmux capture-pane`, a few seconds at most). If Claude Code's "trust this folder" question is on it ("Trust this folder?", "Trust this repository?", older: "Do you trust the files in this folder?"; matched case-insensitively), the blocked reason says the CLI waits on that question and gives the attach command; a failed capture keeps the general reason. Only the reason text changes, not the exit code.

## Each message names its sender

Each message is one JSON line on the socket, `{"type": "user", "message": {"role": "user", "content": …}}`. The content is wrapped as `<cross-session-message from="aos-<12 hex digits>" from-name="<sender>">`, the text, one line saying aos put it in for its agent, and the closing tag.

- The 12 hex digits are new for each message. When `UserPromptSubmit` sees them, the message counts as taken in.
- The sender drops `"`, `<`, `>`, `&`, and control characters. Past 1024 characters only its tail is kept, after `...`. An empty one is `aos-notify`.

## Delivered

T defaults to 30 seconds. `eca-llm --a2a-wait S` changes it.

The CLI is busy while either mark of its hooks is there:

- `X/eca/busy`, a turn is running: put at `UserPromptSubmit`, taken off at the end of the turn (see [impl-turn-end.md](impl-turn-end.md)), `StopFailure`, `SessionStart` (except the one a compaction causes), and the `Interrupt` of that turn. One older than 3 hours counts for nothing.
- `X/eca/a2a/compacting`, it is compacting: put at `PreCompact`, taken off at `PostCompact` or at the next of the other hooks. Claude Code runs no hook when a compaction fails or is stopped, so one older than 600 seconds counts for nothing; `AOS_A2A_COMPACT_MAX` in the adapter's env changes that number.

A busy spell pauses the count of T; it does not start it again. A command a person types with a leading `/` that runs no turn and does not compact is not seen, and counts as idle.

## The eca-a2a switch

- `eca-llm` takes its own flags after the CLI's name and before the CLI's flags. `--no-a2a` turns it off; `--a2a` turns it on; the last one written counts.
- When the CLI's own flags carry `--settings`, it is off: eca-llm neither merges nor replaces that file.
- For an eca that does not carry eca-a2a, the agent puts `--a2a-unlisted` after the CLI's name when it calls eca-llm; `X agent llm` still prints the line as set.
- `X eca peek status` says which, on its `a2a:` line.

## Not put in twice

`X/eca/a2a/put` holds one entry a message put in and not answered to the agent yet: `[{"id": the message's id, "sha": a hash of its last line, "ack": its receipt id}]`. eca-llm writes it just before the inbox gets the messages; a later round knows its own by `id` and `sha`. The agent takes a round's entries out before the model call after its answer, and at once when they are cancelled. eca open keeps only the entries whose turn has ended. Entries whose turn an error ended stay until their messages are put in again, answered, or cancelled, so that the round does not go on for the others alone.

eca-llm looks for them before anything else, with the screen open or not: when all of the round's messages have their answer, it prints that and starts nothing; with no screen, it hands the CLI only the others.

## The round goes on when the CLI takes its words in

While a stopped round has messages in `X/eca/a2a/put`, the agent looks once a second at the event file for their receipts. It runs the round again when all are there and each one's turn runs or has ended: once at the receipts, and once more at the end of their turn if the round stopped again meanwhile. X's log gets one line.

## The CLI ends the turn with an error

Claude Code runs the hook `StopFailure` instead of `Stop`. It carries `error` (a type: `rate_limit`, `server_error`, `model_not_found`, ...), `last_assistant_message` (the error as the screen shows it), sometimes `error_details`, and the turn's `prompt_id`; a message that joined a running turn has the `prompt_id` of that turn.

- The hook writes the `fail` line: `{"why": the reason, "prompt_id"}`. The reason is the shown text on one line, at most 300 characters, with the type before it, or the details when there is no text.
- There is no field for the time a usage limit resets; it is in the text (`You've hit your session limit · resets 3:45pm`). A text with "hit your" or "resets" is called a usage limit. The type alone is not enough: a short throttle that is not the plan's limit is `rate_limit` too.
- For a round that has stopped waiting, the agent's look once a second finds the line, changes the reason, and writes it to X's log.
- After a usage limit Claude Code may wait in the screen and go on with the task by itself at the reset. That answer stays in the screen; the round does not get it.

## The CLI has not started yet

The agent, which already looks once a second whether the screen is still there while a round it stopped waits, also looks for a `start` line with a live socket. It runs the round again when its reason is that one and none of its messages is in `X/eca/a2a/put`; once for the same messages and screen.

## A cancelled round stops its turn

- The agent sends the key, after the cancelled or timed-out call is over: eca-llm is killed with its whole group and cannot. It uses `tmux send-keys … Escape` on the screen's own server (`ecaa2aesc.py`).
- What it reads: `X/eca/a2a/waiting`, which eca-llm leaves behind when killed and which holds the receipt ids of its messages (`{"ids"}`), the event file, and `X/eca/busy`. It removes `waiting` in every case, also when the agent is stopping or the screen is gone.
- Whose turn it is: a message that joins a running turn has that turn's `prompt_id` at `UserPromptSubmit`. The hook keeps the `prompt_id` of the last turn that aos did not start in `X/eca/a2a/person` (never the words); the `prompt` line of a message with that id gets `"person": true`. eca open removes the file.
- Claude Code runs its `Interrupt` hook on that Escape, not `Stop`; the hook carries the turn's `prompt_id`, the same as at that turn's `UserPromptSubmit`. The `prompt` and `interrupt` lines and `X/eca/busy` keep it.

## A person stops the turn

- eca-llm ends its wait on an `interrupt` line whose `prompt_id` is one of the turns that took its messages in, before they were answered. It writes `X/eca/a2a/stopped` (`{"ids": the round's message ids, "at"}`) and exits 1.
- After each model call of a round the agent reads and removes `X/eca/a2a/stopped`. If it names exactly that round's ids and was written after the call started, the agent drops the round as `ctl cancel` does and writes the log line. eca open removes the file too.
