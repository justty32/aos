This file contains main of the webchat interface, the part on sending: `send` (the message, which conversation, how a new one is tidied up, `--keep`, `--model` and `--effort`, the answer, `-t`, too long, does not fit), its exit codes, and cancelling.

# webchat: main (send)

← [webchat](readme.md)

W, the page, the caller, conversation, id: see [main.md](main.md). The queue, `--from`, the limit, the character total: see [main-queue.md](main-queue.md). Keep-or-delete, current, `kept`: see [main-stage.md](main-stage.md). "Exit code" of an llm: see aos-spec/llm. "Unknown calls": see aos-spec/proc.

## send

### send sends one message

```
send [--session <id> | --new | --throwaway] [--keep] [-t S] [--from <name>] [-j] [--model <name>] [--effort <level>] [message...]
```

Sends one message to one conversation, waits until the page has finished answering, and gives the answer on stdout.

- It replies only when the answer is finished; there is no streaming. W decides when an answer is finished (sites differ).
- A conversation that is to be deleted is deleted by W after it has replied; the caller does not wait for that.

### The message

The message goes on stdin, as plain text in UTF-8. A person may also write it on argv after the flags (`W webchat send hello`); several words are joined back into one message with spaces.

### Which conversation send uses

Three flags say which conversation. Write at most one; with two or more, exit code 2.

- None of them: the message goes to the current conversation of this name (the name given with `--from`, or `-`). Only this one message is sent; the earlier text is what the page itself remembers.
- `--session <id>`: the message goes after the given conversation; only this one message is sent. Who opened it does not matter, and no name's current conversation changes.
- `--new`: open a new conversation and send to it.
- `--throwaway`: use once and discard. Open a new conversation and send this message; once it is answered (exit code 0 or 3), W deletes that conversation. No name's current conversation is touched.

With none of the three:

- If this name has no current conversation (none opened yet, removed by `rm` or `forget`, or gone from the page), a new one is opened and the message sent to it.
- Which conversation is decided when this message's turn to be sent comes, not when it enters the queue. When two messages of one name arrive together, the second goes to the conversation the first one opened.

### How a new conversation is tidied up

What happens to the new conversation and to the one that was current depends on whether the opener gave a name.

- A name was given (programs always give one; see "--from"): the new conversation becomes this name's current one only when it is answered (exit code 0), and W then deletes the previous current one from the page. If it is not answered (exit code 3, or the caller disconnects midway), W deletes the newly opened one and the previous current one stays current.
- No name (`-`, a person typing the command): W does not delete for a person. The new conversation becomes current once the message has gone in, answered or not. The previous current one stays, with keep-or-delete `kept`; to delete it, `rm` it yourself.

### --keep

`--keep`: the conversation W would delete this time is not deleted. It stays on the page, with keep-or-delete `kept`.

- With a name and `--new`, the previous current conversation stays. With `--throwaway`, the newly opened one stays.
- When there is nothing W would delete this time, writing `--keep` is not an error.

### --model and --effort

`--model`, `--effort`: which model and which thinking level this conversation uses. They are optional (see "Optional items"). They are accepted only together with `--new` or `--throwaway`: this spec offers no way to change the model of a conversation once it is opened.

- Given when continuing an old conversation (no flag, or `--session`): exit code 2; stdout says that a conversation's model is not changed after it is opened and that adding `--new` changes it.
- Not given: W does not touch what is selected on the page; the page's own default applies.
- Values are given in the page's own words (on some sites the thinking levels are in Chinese).
- A value that cannot be selected on the page: the message is not sent (see details).

### The answer

The answer is the body of what the page answered this time, as plain text. Whether the page's extras (thinking, panels of the site's tools, choices it asks back) count as part of the answer, and how they are handled, is up to that webchat proc.

`-j`: stdout is one line of JSON, `{"session": that conversation's id, "text": the answer}`. W may add other keys.

### send -t

`-t S` (`--timeout S`): wait at most S seconds, counted from when W receives this call, queueing included. Without it, W's default applies; how long is implementation.

- Time is up while the message is still in the queue: exit code 1.
- Time is up after the message went in: W presses the page's stop for it; exit code 3.

### Too long

A message over the limit (see "limit") is not sent: exit code 2. W does not split it into several messages for the caller, and does not turn it into a file upload.

### Does not fit

The message itself is within the limit, but the conversation's character total plus this message is over it (see "Character total"): the message is not sent, exit code 6. W does not quietly switch to another conversation for the caller.

### One message per conversation at a time

A conversation takes one message at a time. A message that arrives while that conversation is sending or being answered waits behind it (see "Queue").

## Exit codes and cancelling

### send's exit codes

| Exit code | Meaning |
|---|---|
| 0 | Answered |
| 1 | Not sent in; the conversation on the page is unchanged; trying again later may work |
| 2 | The call is wrong; it works only after you change it |
| 3 | Sent in, but no complete answer received. The conversation already holds this message, maybe with half an answer; do not send it again as it is |
| 4 | No such conversation. The message is not sent |
| 5 | Trying again will not help; a person must step in. The message is not sent |
| 6 | The conversation is full (see "Does not fit"). The message is not sent; the conversation is unchanged |

A `send` without `--session` never gets 4: when the current conversation is gone, a new one is opened per "Which conversation send uses". The reasons for each code are in details.

### stdout on non-zero

On non-zero, stdout explains the reason in English, on as many lines as it takes. For W's own reasons, the first line is `webchat <W's endpoint>: …`.

On 3, the page's own error message is attached as it is, and the last line is that conversation's id. The half answer already written is not given.

### Other subcommands use the same codes

Other subcommands use the same set of codes; they have no use for 3 and 6. An unknown subcommand follows "Unknown calls" in aos-spec/proc.

### webchat's 3 is not an llm's 3

webchat's 3 and the 3 of "Exit code" in aos-spec/llm do not mean the same thing. An adapter that makes a webchat proc into an llm must not pass this 3 on as the llm's exit code.

Such an adapter may pass 6 on as it is, with the same meaning: it does not fit, so compact first.

### Cancelling

Over a sock: when the caller closes the whole connection before it has received the whole reply, W stops waiting. A message still in the queue is taken out; for one already sent into the page, W presses the page's stop. Closing only the write half (stdin is finished) does not count. A call through `.in` / `.out` cannot be cancelled.

- The message already sent in stays in that conversation on the page; W does not take it back.
- Disconnecting while a new conversation is opened and not yet answered: that conversation is tidied up per "How a new conversation is tidied up". W deletes it when a name was given and leaves it when none was.
- Disconnecting while continuing an old conversation: that conversation stays, and its keep-or-delete does not change.
