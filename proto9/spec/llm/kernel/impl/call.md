This file is about what an `llm call` may bring to the standard llm kernel: the size and time of stdin, the checks on images, how much all calls together may hold, and the numbers of the door.

# kernel: implementation (call)

← [implementation](readme.md)

Nothing here is required by the spec. Below, L is the endpoint of the standard llm kernel. Exit codes: see "llm call exit codes" in main.

## stdin of one call

- At most 32 MiB.
- All of it within 60 s after the first line. A caller whose input is slow to make collects it first and then calls.

Over either: exit code 2, one English line, nothing sent, no ledger line.

A smaller size can be set with a `stdin` limit in `limits.json` (the reading `stdin`, see [main.md](main.md)). That limit gives 5.

## Images of one call

L checks every image of the call before it judges, queues or sends it. It does so for a model it asks itself and for a model behind another llm. For the latter it checks the copies in `"round"` too.

- The path is absolute and names a regular file.
- The first bytes are one of the four kinds and say the same kind as `"mime"`.
- At most 5 MiB and 25 million pixels each.
- At most 8 a message.
- At most 64 MiB in all for one call. An image given twice counts twice; the copies in `"round"` are held to the same number on their own.

The limits on one image and on one message are those of aos-spec/agent/image. Otherwise: exit code 2, nothing sent.

For a model L asks itself, what is sent is what was checked. For a model behind another llm, L passes the path on, and that llm opens the file again: it must check for itself.

## All calls together

L holds at most 256 MiB of all calls at once. Counted are the bytes of stdin and of the image files L sends itself. Images passed on by path do not count.

What a call brought counts from its arrival until the call ends. So calls waiting in the queue count too.

Past 256 MiB, L reads no further and the caller waits for room.

A call with no room within the 60 s ends: exit code 1, one English line, nothing sent, a ledger line with `"sent": false`. Images have 60 s of their own to find room.

The call that came first among those not ended never waits for room, so there is always one that can go on. The total can go over 256 MiB by what that one call brings.

## Calls through the door

For `L/llm/door` (see aos-spec/llm/kernel/door):

- At most 64 calls at once.
- The first line is at most 16 KiB and comes within 10 s.
- A `name` and a message's `id` given as a string are at most 512 characters, a `from` (often a root) at most 3840.

The size and time of stdin and the total over all calls are the same as on the other sock: there is one total for both.

## What the checks do not do

L opens the paths with its own rights and does not know what the caller may read. Whoever can call L can have any image L can read sent to a model. From the refusal they learn whether a file is there and how large it is.

The total counts bytes as they came. Parsed, they can take several times that in memory. One caller can use up the room for all.
