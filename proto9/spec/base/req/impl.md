This file is the implementation file of the request spec: how the standard implementation reaches a unix socket with a long path, and how it writes an argument as a JSON string.

# req: implementation

← [req](readme.md)

Nothing in this file is required by the spec: another implementation may reach long paths another way or escape more.

## sock

A unix socket path holds at most 107 bytes, and endpoints nest (`K/kernel/procs/<id>/kernel/procs/<id>/…`). For a path of 100 bytes or more, the standard implementation opens the socket's folder and binds or connects through `/proc/self/fd/<the folder's fd>/<name>`. This works only on Linux.

## The first line

An argument written as a JSON string keeps non-ASCII characters as they are: only `"`, `\`, and control characters are escaped.
