This file contains the details of the request spec: edge cases of "Exit codes and frames" in main; each section uses the corresponding rule's heading from main.

# req: details (exit codes and frames)

← [req](readme.md)

## Exit codes and frames

### How frame headers are written

- n and N are decimal, with no extra leading zeros.
- n is at most 2147483647; a larger value counts as an unreadable frame header.
- Use one space between the letter and the number; only `\n` counts as a newline. A frame header, including its newline, is at most 32 bytes.
- n is a count of bytes, not characters.
- The data can contain any byte (NUL, newline, text that looks like a frame header); the length determines its extent.
- One piece can be split into several frames. A frame with n of 0 is allowed and means nothing.

Example: replying with `hi`, a newline, and exit code 0 gives the three lines below, each ending with a newline:

```
o 3
hi
x 0
```

The newline after `hi` is the third byte of the data. Once n bytes of data are read, the next frame header follows, with no extra newline in between.

### Forwarding replies

Whoever forwards someone else's reply:

- Passes `o` and `e` on unchanged; it may split them into frames again.
- Does not forward the other side's end frame, but uses its own. One reply has only one end frame.
- The exit code is still a single number; it cannot distinguish a failure in the forwarder from one in the forwarded side. When the forwarder itself fails, its English note says so, for example by naming its own endpoint.

### Requests from inside a run program

When a program being run sends a request internally (connecting to `.sock`, `.in` / `.out`):

- To whoever runs it, it is run, with no frames.
- To that `.sock`, it is the caller: it must unpack the frames, write `o` to its own stdout and `e` to its own stderr, and use N as its own exit code. With no end frame, it returns 125 and prints the English line per "Incomplete reply".
- Passing the stream out unchanged (for example a shell that only writes `nc -U x.sock`) does not meet this rule: frame headers become content, the exit code becomes that of the forwarding program, and failure becomes success.

### Incomplete reply

How to write the English line:

- Say which endpoint did not finish replying.
- Refer to the log defined in aos-spec/proc: `N log` and the file `N/log`. N is the endpoint; when the endpoint is written `N.sock` or `N/.sock`, drop that part. Look up `N/log` per "Finding the file" there; it may also be `N/log.*`.
- The caller does not know whether the other side has a log: only say to look at its log (if any); do not promise there is one.
- When the endpoint itself is a sock file (N itself is a sock, not `N.sock` as the alternative spelling of `N/.sock`), there is no `N/log` to point to: do not force a path; only say to look at the other side's log (if any).
