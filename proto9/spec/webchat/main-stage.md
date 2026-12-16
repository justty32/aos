This file is the keep-or-delete part of the webchat interface's main block: conversation states, automatic deletion, responsibility for cleanup, and restarting.

# webchat: main (keep-or-delete)

← [webchat](readme.md)

W, the page, conversation, `ls`, `rm`, `forget`: see [main.md](main.md). `send`, `--session`, `--new`, `--throwaway`, `--keep`, send's exit codes, "How a new conversation is tidied up": see [main-send.md](main-send.md). `--from`, "When W stops", `webchat status`: see [main-queue.md](main-queue.md).

## Keep-or-delete

Every conversation W knows has a keep-or-delete value printed by `ls`:

| Word | Meaning |
|---|---|
| `current` | A name's current conversation; `send` without a flag uses it. Each name has at most one |
| `kept` | Retained by `--keep`, or replaced by an unnamed caller's `--new`. W never deletes it automatically; a person uses `rm` or `forget`. `--session` still reaches it |
| `removing` | Waiting for W to delete it. Accept no more messages (exit code 4) |
| `rm-by-hand` | W cannot delete it and retrying will not help: no page conversation number, no site deletion feature, or no `rm` in this proc. A person deletes it on the page, then calls `forget` |

If undecided (a new conversation awaiting its first answer, or a throwaway send in progress), `ls` prints `-`.

## What W deletes itself

W automatically deletes only:

- An old conversation replaced by `--new`.
- An answered throwaway conversation.
- A newly opened conversation that received no answer.

The first and third apply only to named callers.

- Never automatically delete unnamed (`-`) conversations unless explicitly made `--throwaway`.
- Never automatically delete `current` or `kept` conversations.
- Touch only conversations W opened (see "Conversation").

## Who deletes

W is responsible for deleting `removing` conversations.

- If deletion is temporarily impossible (page busy, disconnected, or deletion failed midway), keep the record and retry later, including after restarting W.
- The implementation decides when to retry and how many attempts lead to `rm-by-hand`.
- While any conversations are `rm-by-hand`, add one line after the first line of `webchat status` giving their count.

## After W stops and starts again

Sends in progress at stop return 3 per "When W stops". On restart, treat conversations undecided at stop as unanswered and clean up per "How a new conversation is tidied up".
