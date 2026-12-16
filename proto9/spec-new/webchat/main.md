This file contains main of the webchat interface: role (what a webchat proc is, W is a proc, where it accepts requests, what stays on the page, who tidies up, log, success and failure) and conversations (ids, `ls`, `rm`, `forget`).

# webchat: main

← [webchat](readme.md)

Request, endpoint, exit code, `.sock`: see aos-spec/base/req. proc, state, log, `ctl stop`: see aos-spec/proc. An llm converting to its vendor: see "What an llm is" in aos-spec/llm. Below, W is the endpoint of a webchat proc, the page is the chat page it wraps, and the caller is the side that calls W. `send` is in [main-send.md](main-send.md); the queue, `--from`, the limit, and status are in [main-queue.md](main-queue.md); keep-or-delete is in [main-stage.md](main-stage.md).

## Role

### What a webchat proc is

webchat: one web chat page (logged in in a browser, the kind a person types into by hand), wrapped as a proc that can be called. That proc is a webchat proc.

- One webchat proc is one site and one logged-in account.
- The webchat proc itself converts to whichever site it uses, as an llm does with its vendor. How the page is operated (how many tabs it opens, how it tells that an answer is finished, how it connects to the browser) is up to that webchat proc.
- This spec covers only how the caller and the webchat proc talk.

### W is a proc

- W itself accepts requests (`.sock`).
- `state` (`status`), log, and `ctl stop` follow aos-spec/proc.

### Where W accepts requests

W is called with words that start with `webchat`: `W webchat <subcommand>` (see "Order of words" in aos-spec/base).

W keeps all its own files under `W/webchat/` (see "Wrap the endpoint's top level" in aos-spec/base/req). That is layout, not a second way to call it: `W/webchat` takes the same words without the leading `webchat`, and specs and examples write `W webchat …`.

### W manages sending to the page

A webchat proc manages "sending messages to the page". The page cannot answer many messages at once, so sends wait in a queue at W (see "Queue").

### The conversation stays on the page

The earlier text of a conversation stays on the page's side (the platform's side); W stores no conversation content. The caller cannot see everything the page remembers. Whoever uses this interface accepts that.

### W tidies up what it opened

Of the conversations W opens on the page, W deletes the ones opened by programs; it does not delete for a person the ones a person opened (see "Keep-or-delete"). A calling program only says each time whether to keep one; it need not remember to come back and delete.

### W's log

Follows the log of aos-spec/proc: lines W writes itself are `<time> webchat: …`. No conversation content (neither messages nor answers); only lengths and times.

### Success and failure

Success or failure is told by the exit code; on failure, stdout explains the reason in English. webchat's commands never print to stderr.

## Conversations

### Conversation

A conversation is one conversation on the page. W gives it an id of its own (`s1`, `s2`, …; the numbering goes on and no id is used twice). The page's own number for it is W's business and is not shown.

- W knows only the conversations it opened itself (the ones `send` opened). A conversation a person opened on the page is not known.
- W records a conversation as soon as it is really opened on the page, without waiting for its answer.
- For each conversation W records who opened it (the name the opener gave, see "--from"), its keep-or-delete (see "Keep-or-delete"), and its character total (see "Character total").
- When W stops and starts again, it still knows them. They are stored under `W/webchat/`; how is implementation.

### ls

`ls`: one conversation per line:

```
id TAB idle|busy TAB time opened TAB time of the last send TAB name the opener gave TAB keep-or-delete TAB character total
```

- `busy` means that conversation is sending or being answered.
- Times are written as in "Format" in the log of aos-spec/proc. A conversation that has had no message sent yet has `-` as the time of the last send.
- Keep-or-delete is one of the four words in "Keep-or-delete", or `-` when not decided yet.
- No conversation content is printed.
- `-j`: one JSON per line. The key of keep-or-delete is `"stage"` (null when not decided yet) and the key of the character total is `"used"`. W may add other keys, for example the address of that conversation on the page, so a person can open it.

### rm

`rm <id>`: delete that conversation from the page; W no longer knows it either. `rm` is optional (see "Optional items").

- Exit code 0 means the conversation is not on the page: it was deleted, it was already gone, or W is sure it never appeared on the page (the message had not been sent).
- The message was sent but W never got the page's number for it: it cannot be deleted. Exit code 1, and its keep-or-delete becomes `rm-by-hand`.
- W does not know the id: exit code 4.
- The conversation is sending or being answered: exit code 1; it is not deleted.
- It cannot be deleted (W is not connected to the page, deleting failed halfway, a person must step in): exit code 1 or 5 as in "send's exit codes", and stdout explains in English. W still knows the conversation; `rm` can be tried again later.
- If the removed conversation was the current one of some name, that name has no current one any more; its next message opens a new one per "Which conversation send uses".

### forget

`forget <id>`: W no longer knows that conversation; the conversation on the page is not touched.

- Exit code 0.
- W does not know the id: exit code 4.
- The conversation is sending or being answered: exit code 1.
