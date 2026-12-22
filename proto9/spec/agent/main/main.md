This file contains main of the agent spec: where it accepts requests, conversation (say, ask, listen, chat), and success and failure (exit codes, exit code 3).

# agent: main

← [agent](../readme.md)

Request, endpoint, exit code, end frame: see aos-spec/base/req. proc: see aos-spec/proc. "Failed llm call": see [llm.md](llm.md). Below, X is the endpoint of a running agent. A round starts when the agent takes in messages and continues through model and tool calls until those messages are answered.

## Requests

### Where agent accepts requests

An agent is called at X with words starting with `agent`: `X agent <subcommand>`. A running agent also opens `X/agent/.sock`, which takes the same calls without the leading `agent`; it is one more place X takes requests, not another endpoint. `X/agent` is X's agent aspect folder (see "Two spellings of one call" in aos-spec/base/ext) and has no `X/agent/.exec`. Specs and examples write `X agent …`.

## Conversation

### say

`X agent say`: send it one message through stdin. A person may also write the message after argv, for example `X agent say please check the log`.

- It replies as soon as it accepts the message, without waiting for the work to finish. Exit code 0 means accepted; the last line of stdout is the message's id.
- When the message is written after argv, see details for how it is split from flags.
- For an unknown word starting with `-` (for example `-x`), return exit code 2 (the call is wrong), reject the message, and explain in English on stdout.

### ask

`X agent ask`: like say, but waits for an answer; stdout is the answer.

### ask waits too long

`-t S` (`--timeout S`) sets the limit; without it, a default applies. On timeout, the exit code is non-zero and depends on how far the message got:

- Not yet taken in (in the queue, or waiting for the next model call): withdraw it automatically, as if it had never been said. The exit code is not 3.
- Already taken into this round: it cannot be withdrawn and will still be answered. Return exit code 3; the last line of stdout is the message's id.
- Not yet taken in, but already passed to a CLI turn that is running (see "Joining a running turn" in aos-spec/agent/eca): it cannot be withdrawn either. Return exit code 3, as above.

Both cases explain in English on stdout; for examples, see details.

### listen

`X agent listen <id>`: get the answer to a message sent with say; if there is no answer yet, wait. Optional.

`X agent listen` with no id:

- Give the earliest reply not yet heard, one per call. If none, wait for the earliest message still waiting and give its answer.
- If neither exists, exit 2 with a line on stdout saying there is nothing to listen for. For a selected message, the output and exit code are the same as for `listen <id>`.
- A reply is heard when `listen` (with or without an id) or `ask` returns it, or `chat` prints it. An `ask` that exits 3 has not heard it. Cancelled and withdrawn answers are replies too.
- Earliest means by message number (`m2` before `m10`).
- A waiting message has an id and no answer yet. It may be in the inbox, in a round, stopped, parked or queued for retry.

### Message acceptance time

Each accepted message carries `at`, the time the agent accepted it, in UTC as `YYYY-MM-DDTHH:MM:SSZ`. Keep it on the inbox entry while the message waits there, and in the save. The history entry does not carry it. If the entry already has an acceptance time, use that value under `at` rather than storing it twice.

### How many messages a round takes

If someone speaks while the agent is working on a message, the new message is added before the next model call by default. Messages taken into the same round share one answer.

Both say and ask accept `--queue` to queue the message instead: take it in only after the round finishes, with one answer per message.

### chat

`X agent chat`: a loop of say and listen. Read a message, say it, listen until the answer is printed, then read the next message, until stdin ends. Others speaking in the middle are ignored.

When this round's llm call fails, chat does not just wait; see "chat on a failed llm call".

### Exit code when chat ends

- Every message was answered: exit code 0.
- Some message was rejected or failed: exit code 1.
- The last message is stuck in a round whose llm call failed: exit code 3; the last line of stdout is that message's id.

### Both 1 and 3 when chat ends

If there are both rejected or failed messages (exit code 1) and a message stuck in a round whose llm call failed (exit code 3), return 3. The last line of stdout is the id of the message still stopped, which is not necessarily the last message chat read.

## Success and failure

### Exit code tells success

The exit code indicates success or failure. This is the same for running (exec), `.sock`, and `.in`/`.out` (see "Exit codes and frames" in aos-spec/base/req). The codes 0, 1, 2, and 3 mean what "Common exit codes" in aos-spec/base says. On failure, stdout explains the reason in English, in any number of lines.

- Exit code 3: this message (or request) was accepted but is not done yet; do not send it again. For anything about a message, the last line of stdout is the message's id; use `listen <id>` later to get the answer.
- Any other non-zero code: it was not accepted or not done; you may send it again if you want.

### Exit code 3 only where stated

Use exit code 3 only where a rule explicitly says to return 3. All such cases are listed in details.
