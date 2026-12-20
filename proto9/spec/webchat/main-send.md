This file is the sending part of the webchat interface's main block: messages, conversation selection and cleanup, flags, answers, timeouts, size limits, exit codes, and cancellation.

# webchat: main (send)

← [webchat](readme.md)

W, the page, the caller, conversation, id: see [main.md](main.md). The queue, `--from`, the limit, the character total: see [main-queue.md](main-queue.md). Keep-or-delete, current, `kept`: see [main-stage.md](main-stage.md). "Exit code" of an llm: see aos-spec/llm. "Unknown calls": see aos-spec/proc.

## send

### send sends one message

```
send [--session <id> | --new | --throwaway] [--keep] [-t S] [--from <name>] [-j] [--model <name>] [--effort <level>] [message...]
```

Send one message to one conversation, wait for the page to finish answering, and return the answer on stdout.

- Reply only after the answer is complete; no streaming. W decides when an answer is complete (sites differ).
- W deletes a conversation due for deletion after replying; the caller does not wait for deletion.

### The message

Read the message from stdin as UTF-8 plain text. A person may instead put it in argv after the flags (`W webchat send hello`). Join multiple words with spaces.

### Which conversation send uses

Three flags select the conversation. Accept at most one; return exit code 2 for two or more.

- None: use this name's current conversation (the name from `--from`, or `-`). Send only this message; the page remembers earlier text.
- `--session <id>`: continue the given conversation with this message. Its opener does not matter; change no name's current conversation.
- `--new`: open a conversation and send to it.
- `--throwaway`: open a conversation for this message, then delete it after the answer (exit code 0 or 7). Change no name's current conversation.

With none of these flags:

- If the name has no current conversation (none opened, removed by `rm` or `forget`, or gone from the page), open one and send to it.
- Select the conversation when the message reaches its turn, not when queued. If two messages from one name arrive together, the second uses the conversation opened by the first.

### How a new conversation is tidied up

The new and previous conversations are handled according to whether the opener gave a name.

- With a name (programs always give one; see "--from"), make the new conversation current only after an answer (exit code 0), then delete the previous current conversation. Without an answer (exit code 7 or disconnection midway), delete the new one and keep the previous one current.
- Without a name (`-`, a person typing), W does not delete for the person. Make the new conversation current once the message is sent, answered or not. Keep the previous one with keep-or-delete `kept`; a person deletes it with `rm`.

### --keep

`--keep`: keep the conversation W would otherwise delete on this call. Leave it on the page with keep-or-delete `kept`.

- With a name and `--new`, keep the previous current conversation. With `--throwaway`, keep the new one.
- If W would delete nothing, `--keep` is not an error.

### --model and --effort

`--model` and `--effort` select the conversation's model and effort. They are optional (see "Optional items") and accepted only with `--new` or `--throwaway`. This spec provides no way to change an existing conversation's model.

- When continuing a conversation (no flag or `--session`), return exit code 2. stdout explains that its model cannot change after opening and suggests `--new`.
- If omitted, leave the page's selection untouched; its own default applies.
- Use values as shown on the page (some sites show effort in Chinese).
- If a value cannot be selected, do not send the message (see details).

### The answer

Return the body of this answer as plain text. The webchat proc decides whether to include extras (thinking, site-tool panels, follow-up choices) and how to handle them.

With `-j`, stdout is one JSON line: `{"session": that conversation's id, "text": the answer}`. W may add keys.

### send -t

`-t S` (`--timeout S`): wait at most S seconds from receipt by W, including queueing. S is a finite number above 0 (not `inf` or `nan`); anything else is exit code 2 and nothing is taken. Without it, use W's default, chosen by the implementation.

- Timeout while queued: exit code 1.
- Timeout after sending: W presses stop on the page; exit code 7.

### Too long

If the message exceeds "limit", do not send it; return exit code 2. Do not split it or turn it into a file upload.

### Does not fit

If the message fits but the conversation's character total plus this message exceeds the limit (see "Character total"), do not send it; return exit code 6. Do not silently switch conversations.

### One message per conversation at a time

A conversation accepts one message at a time. Messages arriving while one is being sent or answered wait behind it (see "Queue").

## Exit codes and cancelling

### send's exit codes

| Exit code | Meaning |
|---|---|
| 0 | Answered |
| 1 | Not sent; the page conversation is unchanged; retrying later may work |
| 2 | The call is wrong; change it before retrying |
| 4 | No such conversation; the message was not sent |
| 5 | Retrying will not help; a person must intervene. The message was not sent |
| 6 | The conversation is full (see "Does not fit"). The message was not sent; the conversation is unchanged |
| 7 | Sent, but no complete answer received. The conversation contains this message, possibly with part of an answer; do not resend it unchanged |

Without `--session`, `send` never returns 4: a missing current conversation is replaced per "Which conversation send uses". Details list the reasons for each code.

### stdout on non-zero

On non-zero, explain the reason in English on stdout, in as many lines as needed. For W's own failures, start with `webchat <W's endpoint>: …`.

On 7, attach the page's error message unchanged and print the conversation id on the last line. Do not return the partial answer.

### Other subcommands use the same codes

Other subcommands use the same codes, except 6 and 7. Unknown subcommands follow "Unknown calls" in aos-spec/proc.

### Code 3 is base's

`send` never returns 3: it keeps the meaning in aos-spec/base/call ("Accepted, not finished yet"). webchat's own "sent, but no complete answer" is 7, which is no llm code either: an adapter exposing webchat as an llm must not pass 7 through as the llm's exit code.

It may pass 6 through unchanged: the content does not fit, so compact first.

### Cancelling

Over a sock, W stops waiting if the caller fully disconnects before receiving the complete reply. Remove a queued message; for a sent message, press stop on the page. Closing only the write half after stdin does not count. Calls over `.in` / `.out` cannot be cancelled.

- A sent message stays in the page conversation; do not withdraw it.
- If disconnected before a new conversation is answered, follow "How a new conversation is tidied up": delete it for a named caller and keep it for an unnamed one.
- If disconnected while continuing an old conversation, keep it and leave its keep-or-delete unchanged.
