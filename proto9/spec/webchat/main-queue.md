This file is the queue, limit, and status part of the webchat interface's main block: queueing sends, caller names, conversation and send limits, stopping, character totals, and status.

# webchat: main (queue, limit, status)

← [webchat](readme.md)

W, the page, the caller, conversation, `ls`: see [main.md](main.md). `send`, its exit codes, "Which conversation send uses", "How a new conversation is tidied up", "Too long", "Does not fit": see [main-send.md](main-send.md). "Answer pending calls before stopping" and `W/state`: see aos-spec/proc.

## Taking sends

### Queue

Limit the number of messages sent to the page concurrently. The implementation chooses a configurable limit. Queue messages beyond it, first come, first sent.

- The implementation may also provide a configurable gap between messages, counted from when the previous message's send ended (answer in, or failed) and not from when it started, to avoid sending faster than a person types.
- While disconnected from the page (`offline` in "webchat status"), do not queue `send`: return 1 immediately, or 5 if W knows a person must intervene (for example expired login).
- Sends already queued when the page disconnects keep waiting. Send them when it reconnects, or return 1 when `-t` expires (see "send -t").

### webchat queue

`queue`: the first line is `running <number being sent>/<limit> waiting <number waiting>`. Then list one send per line, active sends first, followed by queued sends in order:

```
running|waiting TAB seconds so far TAB conversation id (- when not opened yet) TAB given name
```

- Measure seconds from receipt by W, including for active sends.
- Print no conversation content.

### --from

`--from <name>`: a self-reported caller name, not verified. If omitted, record `-`. Accept 1 to 3840 bytes of UTF-8 with no TAB, newline or other control character; a space may be in it. Refuse any other (exit code 2), naming the limit and, for a long one, the length received. An agent's full root path fits.

Use the name in the queue and `ls`, to record the opener (see "Conversation"), to select a conversation without a flag (see "Which conversation send uses"), and to decide cleanup (see "How a new conversation is tidied up").

- `-` is for people typing commands. All unnamed callers share it and one current conversation.
- Programs (adapters, scripts) always give a name. W cannot distinguish people from programs; an unnamed program uses the person's conversation.
- Names are not verified. A different name identifies a different caller and does not reach the first name's conversation.

### Limit on conversations opened under a name

Limit the number of conversations W knows that were opened by named callers. The implementation chooses a configurable limit.

- At the limit, refuse a named caller's `send` that would open a new conversation: return 5, with an English explanation on stdout asking a person to `rm` or `forget` first.
- Add one line about this after the first line of `webchat status`.
- Unnamed (`-`) conversations neither count toward this limit nor are blocked by it.

### Limit on sends since W started

A webchat proc may limit sends since startup (`max_sends`). The implementation chooses a configurable value; by default, there is no limit.

- Count every `send` that enters the queue, regardless of result. Do not count sends rejected before queueing.
- At the limit, send nothing and return 5. Explain in English on stdout that W accepts no more sends until restarted.
- Add one line about this after the first line of `webchat status`.
- Reset the count to zero at each W start.

### When W stops

When W stops (see "Answer pending calls before stopping" in aos-spec/proc):

- Immediately reply `stopping` with exit code 1 to queued sends and new sends received while stopping.
- For a send in progress but not yet submitted to the page (typed but not sent), do not submit it; return 1.
- For an already submitted message, press stop on the page and return 7. Send the end frames, then stop.

## Limit and status

### limit

`limit`: print one number on one stdout line: the maximum characters in one message or an entire conversation. These limits are equal and do not vary by model. Without a limit, print `-`.

- The readable file `W/webchat/limit` has the same content.
- The value is a webchat proc setting, since sites differ. How to set it is up to the implementation.

### Character total

Sum the characters in every message W sends and every answer it receives for that conversation. Do not count page content W never handles (thinking, site-tool panels). The total is therefore an estimated lower bound.

Count as the page's input box does: UTF-16 units, where one Chinese character or English letter counts as 1. A caller's advance count is only an estimate; W checks again (see "Too long" and "Does not fit").

### webchat status

`webchat status` (= `webchat state`) is W's webchat-domain state, separate from `W/state` in aos-spec/proc. The first line is one of:

| Word | When |
|---|---|
| `offline` | Disconnected from the page (browser or tab closed, login expired). `send` returns 1 or 5 per "Queue" |
| `idle` | Connected; nothing is being sent |
| `busy` | Something is being sent or waiting |
| `stopping` | Stopping has begun |

- The rest is unspecified, for example the `offline` reason.
- The readable file `W/webchat/status` has the same content.
- Remove `W/webchat/status` when W ends, whether stopped or killed.
