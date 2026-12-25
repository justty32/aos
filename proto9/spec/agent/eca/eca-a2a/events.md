This file is the "event file" branch of the eca-a2a extension: the lines in `X/eca/a2a/events.jsonl`, its limit, and who truncates it and when.

# eca-a2a: event file

← [eca-a2a](readme.md)

"Write little, and nothing that grows forever": see aos-spec/proc. The CLI adapter, open, and "Hooks write only what is read": see aos-spec/agent/eca. The inbox, putting in, and waiting for the answer: see main. Below, X is the endpoint of an eca; the CLI is the program running in the screen.

## The a2a event file

`X/eca/a2a/events.jsonl` has only five kinds of lines. Write them only if someone reads them (see eca's "Hooks write only what is read"):

| Line | When it is written | Who reads it |
|---|---|---|
| `start` | Whenever the CLI starts a conversation (at start, after `/clear`, after compact) | The CLI adapter, to find the inbox |
| `prompt` | The CLI has taken in a message put in by the CLI adapter; the line says so when it went into a turn a person started, without the person's words | The round waiting for the receipt; the agent, for a round that stopped waiting |
| `stop` | The CLI has truly finished a turn (see "The turn goes on after a Stop"), and a CLI adapter round is waiting, or the turn took in a message of `X/eca/a2a/put` | The round waiting for the answer, the next one with that message, or the agent, for a round that stopped waiting |
| `interrupt` | The CLI's turn was stopped (one Escape: no turn end comes), and a CLI adapter round is waiting | The round waiting for the answer: when it is the turn that took the round's messages in, the round is dropped (see the branch [interrupt.md](interrupt.md)) |
| `fail` | The CLI's own error ended the turn (no `stop` comes), on the same terms as `stop`; it holds the CLI's reason | The round waiting for the answer, the next one with that message, or the agent, for a round that stopped waiting: see "The CLI ends the turn with an error" in [interrupt.md](interrupt.md) |

- The CLI adapter creates `X/eca/a2a/waiting` before putting messages into the inbox and removes it when done waiting. A round counts as waiting only while this file exists.
- To tell whether the CLI is running a turn, read `X/eca/busy`, not this file.

## The turn goes on after a Stop

A hook of the source, the project, or the user may answer the CLI's `Stop` so that the CLI goes on in the same turn. That `Stop` is not the end of the turn:

- No `stop` line is written and `eca_stop` is not emitted. The turn stays busy, so `X eca close` is refused while a round waits for it, and letters are held.
- The answer of the turn is the text of its last `Stop`, as off screen.
- `ctl cancel`, one Escape, and an error in the part that goes on count as in any running turn.
- What decides is what the CLI says of itself, not a waiting time. If it says nothing, its `Stop` counts as the end of the turn: no agent stays busy for a missing sign.
- Background work the CLI leaves running does not hold the end of the turn back.
- When messages already wait behind the turn, the next turn starts at its end. The `stop` line is written, and the CLI stays busy.

## The a2a event file's limit

- Each `start` line restarts the file.
- If adding a line would exceed 1 MiB, restart the file too, with the last `start` line first.
- At a restart, also copy the receipts of the messages in `X/eca/a2a/put` and the end of the turn that took each in, then write the new line. Lines copied get `"carried": true`.
- To restart, write the whole file alongside the old one, then rename it into place. The writing hook does this only while holding the lock `X/eca/a2a/.lock`.
- A reader following the file must handle replacement: read the old file to the end, then the new file from the start. Skip `carried` lines, which it has already seen.
- eca open deletes `waiting`, `stopping`, and `compacting`. Of `put` and `events.jsonl` it keeps only the messages whose turn has ended, with their lines, marked `carried`; with none, it deletes both.
