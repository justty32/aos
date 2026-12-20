This file contains main of the mail spec (numbers, sending, reading): letter numbers, sending with `send`, and reading with `ls`, `show`, `rm`.

# mail: main (numbers, sending, reading)

← [mail](../readme.md)

"How absolute paths are recognized": see aos-spec/proc. Splitting messages from flags: see say in aos-spec/agent. Letters, delivery, `put`: see [main.md](main.md). Below, X is the mailbox owner's endpoint, and R is the recipient's endpoint.

## Numbers

Each received or sent letter uses a number from one sequence, 1, 2, 3…, continuing without reuse.

A sent letter's `"id"` is its number in the sender's mailbox. A received reply's `"re"` therefore identifies the original sent letter's number.

## send

`send [--to <endpoint>] [--re <number>] [--topic T] [--keep] [-j] [title...]`: send one letter.

- stdin: the first line is the title; the body starts on the second line. The title may instead follow argv, making all of stdin the body. Split it from flags as in agent's say, treating the title as that rule's message.
- The title must follow "Letters" (one nonempty line without TAB or other control characters). Otherwise, return a non-zero exit code, explain in English on stdout, and send nothing.
- `-j`: stdin is one JSON object containing `"title"`, `"text"`, and any other keys; every key goes into the letter unchanged. The keys send fills in itself cannot be given; see details.
- At least one of `--to` (or `"to"` in `-j` JSON) and `--re` is required. `--to` must be an absolute path, recognized per "How absolute paths are recognized" in aos-spec/proc. A `--to` through a stand-in folder is sent to, and kept as, its real path ("Store real paths only" in aos-spec/base).
- Send by putting the whole letter into R's mail door in your own process, as in "Delivery" (nothing of R's is run). Sending to yourself works the same way.
- `--keep`: keep a sent copy in your mailbox. Otherwise, keep nothing, but still allocate a number for `"id"`.

## Replies and topic in send

- `--re <number>`: reply to that received letter in the mailbox, setting `"re"` to its id. Without `--to`, send to its `reply_to`, or its `from` if there is none. For edge cases, see details.
- `--topic T`: identify the matter (one nonempty line of at most 80 characters, without TAB or other control characters; otherwise, return a non-zero exit code and send nothing). It can instead be included in `-j` JSON; do not give both `--topic` and JSON `"topic"`.
- A reply using `--re` without a topic keeps the original letter's `"topic"`, if present, automatically grouping follow-ups and replies. If that topic does not follow "Letters", omit topic from the reply.

## Exit code of send

- Exit code 0 means the delivery succeeded: the recipient accepted the letter, or it was spooled while the recipient was stopped. The last line of stdout is the letter's number. Pass on any English line the delivery gave before the number.
- If delivery fails (the letter could not be put into the door, or R answered non-zero), return a non-zero exit code and explain in English on stdout, also passing on the explanation. Nothing was sent or kept on your side; send again if needed.

## Gone after reading

By default, a letter is gone once read; add `--keep` to retain it. Kept letters are never deleted automatically, and there is no limit.

There is no "list open items": letters disappear after reading, so they cannot be retrieved, the sender has no record, and to-dos vanish. Anyone needing them must use `--keep`.

## ls

`ls`: one letter per line; columns in details. By default, list the last 20 letters; `-a` lists all, `-n K` the last K.

- `--new`: only unseen received letters. `--in`, `--out`: only received or sent letters, respectively. `--topic T`: only letters whose `"topic"` is exactly T, received or sent; omit letters without a topic. `-j`: one JSON per line (the unchanged letter plus its number, direction, and seen state).
- Apply filters first, then take the last letters using `-n` or the default 20.
- `ls` does not count as reading and removes no letters.

## show and rm

- `show [--keep] <number>`: print the letter, then remove it from the mailbox. With `--keep`, retain it and mark a received letter as seen. For the format, see details.
- `rm <number>...`: delete.
- If there is no such number, `show` and `rm` return a non-zero exit code and explain in English on stdout. This holds when the mailbox is empty too.
- An empty mailbox is not an error for `ls` only: `ls` returns exit code 0.
