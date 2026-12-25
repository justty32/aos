This file is about what one `llm call` may bring to the standard llm kernel: the size and time of stdin, and the checks on images.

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

## What the checks do not do

L opens the paths with its own rights and does not know what the caller may read. Whoever can call L can have any image L can read sent to a model. From the refusal they learn whether a file is there and how large it is.
