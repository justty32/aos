This file is the implementation file of the request spec: how the standard implementation reaches a unix socket with a long path, how it sees that a caller went away, and how it writes an argument as a JSON string.

# req: implementation

← [req](readme.md)

Nothing in this file is required by the spec: another implementation may reach long paths another way or escape more.

## sock

A unix socket path holds at most 107 bytes, and endpoints nest (`K/kernel/procs/<id>/kernel/procs/<id>/…`). For a path of 100 bytes or more, the standard implementation opens the socket's folder and binds or connects through `/proc/self/fd/<the folder's fd>/<name>`. This works only on Linux.

## The end of the input

On a unix socket, a read that gives nothing means the end of the input; if the connection then also shows a hang-up (`POLLHUP`), or the read fails with `ECONNRESET`, the caller is gone and the input was cut off. A request cut off this way leaves one line in the log with its first two words.

The line about waiting comes after 3 seconds: `note: this request takes stdin and waits for its end; nothing has come for 3 s (for no input: < /dev/null)`.

## The first line

An argument written as a JSON string keeps non-ASCII characters as they are: only `"`, `\`, and control characters are escaped.
