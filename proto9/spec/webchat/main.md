This file is the main block of the webchat interface: its role, requests, page-side storage, cleanup, log, success and failure, and conversation commands.

# webchat: main

← [webchat](readme.md)

Request, endpoint, exit code, `.sock`: see aos-spec/base/req. proc, state, log, `ctl stop`: see aos-spec/proc. An llm converting to its vendor: see "What an llm is" in aos-spec/llm. Below, W is the endpoint of a webchat proc, the page is the chat page it wraps, and the caller is the side that calls W. `send` is in [main-send.md](main-send.md); the queue, `--from`, the limit, and status are in [main-queue.md](main-queue.md); keep-or-delete is in [main-stage.md](main-stage.md).

## Role

### What a webchat proc is

webchat wraps a web chat page, logged into a browser and normally used by a person, as a callable proc. This is a webchat proc.

- One webchat proc represents one site and one logged-in account.
- The proc handles site-specific conversion, as an llm does for its vendor. It decides how to operate the page: tabs, answer completion, and browser connection.
- This spec covers only communication between the caller and webchat proc.

### W is a proc

- W itself accepts requests (`.sock`).
- `state` (`status`), log, and `ctl stop` follow aos-spec/proc.
- W has the list in the instance like any object (see "The list in the instance" in aos-spec/base/ext). What W's level carries is `webchat`: `W ext ls` prints it. `ext add` cannot take on anything else, and `ext rm webchat` cannot take it off: exit code 1, nothing done.

### Where W accepts requests

Call W with words starting with `webchat`: `W webchat <subcommand>` (see "Order of words" in aos-spec/base).

Keep its files under `W/webchat/` (see "Wrap the endpoint's top level" in aos-spec/base/req). `W/webchat` accepts the same words without the leading `webchat`: the same call as `W webchat …`, written by path. It is one more place W takes requests, not another endpoint. Specs and examples write `W webchat …`.

### W manages sending to the page

W manages sending messages to the page. Since the page cannot answer many at once, sends wait in W's queue (see "Queue").

### The conversation stays on the page

Earlier conversation text stays on the page's platform; W stores no conversation content. The caller cannot see everything the page remembers. Users of this interface accept this.

### W tidies up what it opened

W deletes conversations it opens for programs, not those it opens for people (see "Keep-or-delete"). A calling program states whether to keep a conversation on each call; it need not return later to delete it.

### W's log

Follow the log of aos-spec/proc. Lines W writes are `<time> webchat: …`. Include no conversation content, whether messages or answers; only lengths and times.

### Success and failure

The exit code indicates success or failure. On failure, explain in English on stdout. webchat commands never print to stderr.

## Conversations

### Conversation

A conversation is one conversation on the page. W assigns its own id (`s1`, `s2`, …), continuing without reuse. Do not show the page's own conversation number; W handles it internally.

- W knows only conversations it opened through `send`, not those a person opened on the page.
- Record a conversation as soon as it opens on the page, without waiting for an answer.
- Record its opener's given name (see "--from"), keep-or-delete (see "Keep-or-delete"), and character total (see "Character total").
- Keep these records across restarts under `W/webchat/`; storage is up to the implementation.

### ls

`ls`: one conversation per line:

```
id TAB idle|busy TAB time opened TAB time of the last send TAB name the opener gave TAB keep-or-delete TAB character total
```

- `busy` means a message is being sent or answered in that conversation.
- Times follow "Format" in the log of aos-spec/proc. If no message has been sent, the last-send time is `-`.
- Keep-or-delete is one of the four words in "Keep-or-delete", or `-` if undecided.
- Print no conversation content.
- `-j`: one JSON object per line. Use `"stage"` for keep-or-delete (null if undecided) and `"used"` for the character total. W may add keys, for example the page URL so a person can open it.

### rm

`rm <id>`: delete the page conversation and remove W's record. `rm` is optional (see "Optional items").

- 0: the conversation is absent from the page: deleted, already gone, or known never to have appeared (the message was not sent).
- 1 if a message was sent but W never obtained the page's conversation number: it cannot be deleted. Set keep-or-delete to `rm-by-hand`.
- 4: W does not know the id.
- 1 if a message is being sent or answered: do not delete the conversation.
- If deletion fails (W is disconnected, deletion fails midway, or a person must intervene), return 1 or 5 per "send's exit codes" and explain in English on stdout. Keep the record so `rm` can be retried.
- If it was a name's current conversation, that name now has none. Its next message opens a new conversation per "Which conversation send uses".

### forget

`forget <id>`: remove W's record without touching the page conversation.

- Exit code 0.
- If W does not know the id: exit code 4.
- If a message is being sent or answered: exit code 1.
