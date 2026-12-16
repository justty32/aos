This file contains main of the webchat interface, the part on the queue, the limit, and status: taking sends (the queue, `queue`, `--from`, the limit on conversations opened under a name, the limit on sends since W started, stopping) and limit and status (`limit`, the character total, `webchat status`).

# webchat: main (queue, limit, status)

← [webchat](readme.md)

W, the page, the caller, conversation, `ls`: see [main.md](main.md). `send`, its exit codes, "Which conversation send uses", "How a new conversation is tidied up", "Too long", "Does not fit": see [main-send.md](main-send.md). "Answer pending calls before stopping" and `W/state`: see aos-spec/proc.

## Taking sends

### Queue

The number of messages being sent to the page at once has a limit; how many is implementation and can be configured. Messages over the limit wait in a queue, first come first sent.

- Whether to leave a gap between two messages (so as not to send faster than a person types) is also implementation and can be configured.
- While W is not connected to the page (`offline` in "webchat status"), `send` does not queue: it returns 1 right away, or 5 when W knows a person must step in (for example, the login has expired).
- A `send` already waiting in the queue when the page disconnects keeps waiting. It is sent when the page is back, or returns 1 when its `-t` runs out (see "send -t").

### webchat queue

`queue`: the first line is `running <number being sent>/<limit> waiting <number waiting>`. Then one per line, first those being sent, then those waiting in order:

```
running|waiting TAB seconds so far TAB conversation id (- when not opened yet) TAB given name
```

- Seconds so far are counted from when W received the call, for those being sent too.
- No conversation content is printed.

### --from

`--from <name>`: a name the caller gives for itself. It is not checked. When not given, it is recorded as `-`. The name contains no spaces or TABs and has at most 256 characters.

The name is used in four places: for people reading the queue and `ls`; to record who opened a conversation (see "Conversation"); to pick the conversation when no flag is written (see "Which conversation send uses"); and to decide whether W tidies up for the caller (see "How a new conversation is tidied up").

- `-` is for people typing commands. Everyone who gives no name shares the name `-`, and so shares one current conversation.
- Programs (adapters, scripts) always give a name. W cannot tell a person from a program; a program that gives no name lands in the person's conversation.
- Because the name is not checked, another name is another caller: it does not reach the first name's conversation.

### Limit on conversations opened under a name

The number of conversations W knows at once that were opened by callers who gave a name has a limit; how many is implementation and can be configured.

- At the limit, a `send` from a caller with a name that would open a new conversation is not sent: exit code 5. stdout explains in English and asks a person to `rm` or `forget` first.
- `webchat status` then lists one line for it after its first line.
- Conversations opened without a name (`-`) do not count toward this number and are not held back by it.

### Limit on sends since W started

A webchat proc may limit how many sends it takes after it starts (`max_sends`). How many is implementation and can be configured; by default there is no limit.

- Every `send` that joins the queue counts, whatever its result. A `send` turned away before it joins the queue does not.
- At the limit, a `send` is not sent: exit code 5. stdout says in English that W takes no more sends until it is started again.
- `webchat status` then lists one line for it after its first line.
- The count starts from zero every time W starts.

### When W stops

When W stops (see "Answer pending calls before stopping" in aos-spec/proc):

- Sends that are waiting, and new sends that come in while stopping, get `stopping` right away with exit code 1.
- A send in progress whose message has not gone into the page yet (it is typed in but not sent) is not sent: exit code 1.
- A send whose message has gone in: W presses the page's stop and returns 3. W sends the end frames, then stops.

## Limit and status

### limit

`limit`: one line on stdout, one number: the most characters one message may have, and also the most characters a conversation may total. The two are the same number, and it does not vary by model. When there is no limit, it prints `-`.

- The readable file `W/webchat/limit` has the same content.
- The number is that webchat proc's setting (sites differ); how it is set is implementation.

### Character total

A conversation's character total is the characters of every message W sent into it plus the characters of every answer W got back from the page. What the page adds itself and W never handles (thinking, panels of the site's tools) is not counted, so the total is an estimated lower bound.

Characters are counted W's way, which is the way the page's input box counts: in UTF-16 units, so one Chinese character or one English letter counts 1. What a caller counts beforehand is only an estimate; W checks again (see "Too long" and "Does not fit").

### webchat status

`webchat status` (= `webchat state`) is W's state in the webchat domain, separate from `W/state` of aos-spec/proc. The first line is one of:

| Word | When |
|---|---|
| `offline` | Not connected to the page (the browser is not open, the tab is not open, the login has expired). `send` then returns 1 or 5 per "Queue" |
| `idle` | Connected; nothing is being sent |
| `busy` | Something is being sent or waiting |
| `stopping` | After stopping begins |

- What follows the first line is free, for example the reason for `offline`.
- The readable file `W/webchat/status` has the same content.
- When W ends (finished stopping, or killed), it removes `W/webchat/status`.
