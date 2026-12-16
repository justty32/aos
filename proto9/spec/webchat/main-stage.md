This file contains main of the webchat interface, the part on keep-or-delete: how many conversations stay on the page and who deletes them (the four words, what W deletes itself, who deletes, after W stops and starts again).

# webchat: main (keep-or-delete)

← [webchat](readme.md)

W, the page, conversation, `ls`, `rm`, `forget`: see [main.md](main.md). `send`, `--session`, `--new`, `--throwaway`, `--keep`, send's exit codes, "How a new conversation is tidied up": see [main-send.md](main-send.md). `--from`, "When W stops", `webchat status`: see [main-queue.md](main-queue.md).

## Keep-or-delete

Every conversation W knows has a keep-or-delete, which `ls` prints:

| Word | Meaning |
|---|---|
| `current` | The conversation some name currently uses; a `send` with no flag goes to it. A name has at most one |
| `kept` | Kept: by an explicit `--keep`, or replaced by `--new` from a caller without a name. W never deletes it itself; it waits for a person to `rm` or `forget` it. `--session` still reaches it |
| `removing` | W is to delete it and has not yet. It takes no more messages (exit code 4) |
| `rm-by-hand` | W cannot delete it, and trying again will not help: the page gave it no number, the site has no way to delete, or this webchat proc has no `rm`. A person deletes it on the page, then uses `forget` |

Not decided yet (a new conversation waiting for its first answer, or a throwaway one being sent): `ls` shows `-`.

## What W deletes itself

W deletes only three kinds itself:

- The old conversation replaced by `--new`.
- A throwaway conversation that has been answered.
- A new conversation that was opened but not answered.

The first and the third apply only to conversations opened by a caller with a name.

- A conversation opened without a name (`-`) is never deleted by W itself, except one the caller explicitly made `--throwaway`.
- `current` and `kept` conversations are never deleted by W itself.
- W touches only what it opened (see "Conversation").

## Who deletes

`removing` conversations are W's to delete.

- When W cannot delete one now (the page is busy, W is not connected to the page, deleting failed halfway), it keeps it and tries again later. After W stops and starts again, it goes on trying.
- When to try, and after how many tries it becomes `rm-by-hand`, is implementation.
- While there are `rm-by-hand` conversations, `webchat status` lists one line after its first line saying how many.

## After W stops and starts again

Sends in progress when W stops get 3 per "When W stops". A conversation not decided yet at that moment is treated, after W starts again, as not answered, and is tidied up per "How a new conversation is tidied up".
