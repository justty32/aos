This file contains the details of the request spec: edge cases of "Two ways to send a request" in main; each section uses the corresponding rule's heading from main. The details of exit codes and frames are in [main-detail-frame.md](main-detail-frame.md).

# req: details

← [req](readme.md)

## Two ways to send a request

### sock

A sock is one of two kinds. The caller looks at the file to tell which:

| Kind | The file | How to connect |
|---|---|---|
| unix socket | A unix socket | Connect to the file |
| Pointer file | A regular file holding one line, `tcp 127.0.0.1:<port> <token>` | Connect to that port on 127.0.0.1, send `<token>` and a newline, then read one line `ok` |

From there on, both kinds carry the same bytes: the first line, stdin, and the reply's frames.

- The accepting side opens a unix socket on unix, and a pointer file on Windows.
- A caller handles every kind its system can connect to. A caller on unix handles both, so it also reaches a proc on Windows.
- `<port>` is a decimal TCP port. `<token>` is a random string without spaces (for example 32 hex digits), new each time the sock is opened. The port is open to every program on the machine; the token shows that the caller could read the file.
- The accepting side listens first, then puts the pointer file in place whole: a caller never reads half a line.
- The accepting side answers the token line at once with one line, `ok` and a newline, before it reads anything else. The line is not part of the reply and is not in a frame.
- The accepting side closes a connection whose first line is not the token, without a reply and without `ok`.
- A regular file at a sock's name that does not hold such a line is not a sock.

### The first line

The first line is a single line ending with a newline; arguments are separated by blanks. A blank is any white-space character: space, TAB, and Unicode white space such as the full-width space. Both the caller and the accepting side follow these rules.

The caller:

- When an argument contains a blank or a newline, is empty, or starts with `"`, write it as a JSON string: add `"` at both ends and escape inside as JSON does: `"` and `\` become `\"` and `\\`; newline, TAB, and other control characters (U+0000 to U+001F) become `\n`, `\t`, or `\u00XX` and are never put raw inside the quotes. An empty argument is written `""`.
- Write everything else unchanged.
- An empty argv: the first line is an empty line.

The accepting side:

- A run of blanks is one gap; blanks at the start or end of the line are not arguments. An empty line, or one with only blanks, is an empty argv.
- Read a piece starting with `"` as a JSON string; everything through its closing `"` counts as one argument. The closing `"` must be followed by a blank or the end of the line.
- A `"` not at the start of an argument is an ordinary character (`a"b` is just `a"b`).
- Invalid format: an unclosed quote at the end of the line, a closing `"` directly followed by another character, an invalid escape (including a raw control character inside the quotes, for example a TAB not written as `\t`), or an argument that reads as holding a NUL or a lone surrogate (`\u0000`, `\ud800` to `\udfff`; no program can take such an argument). The accepting side runs nothing and replies per "Exit codes and frames" in main: an English note in an `o` frame (the reply's stdout), and a non-zero exit code in the end frame.

Only double quotes are recognized; this does not mimic the shell: single quotes and `$` are ordinary characters.

### The end of the input

This is about a sock. A request whose words need no stdin does not wait for the end of the input.

- The writing half closed, the reading half still open: the input has ended.
- The whole connection closed before the accepting side read the end of the input (the caller was killed, for example): the input was cut off. The accepting side does not carry out a request that needs all of its stdin. It cannot tell this from a caller that ended its input and left at once, so a caller that wants the request done stays until the end frame.
- The accepting side stops before the end of the input: also cut off. It does not carry out such a request, and replies with a non-zero exit code.
- A request that takes its input piece by piece (for example one message a line) keeps the pieces that came whole.
- Whoever forwards a request passes this on: its caller gone before the end of the input, it closes its own connection whole, not just the writing half. When the forwarder itself stops, it does not end the input either.
- On a pointer file's connection the two kinds of closing may look the same to the accepting side; it then takes both as the end.

While a request that needs all of its stdin has got none of it, the accepting side should say so once after a few seconds, in an `e` frame: one line in English, that it waits for the end of stdin and how to give none. It goes on waiting: a slow input is not an empty one.

### Forwarding argv

Whoever forwards argv passes on arguments identical to those received: forward the line unchanged, or rewrite it per "The first line".

### Alternative spelling

When several are there, the caller takes the first one found in this order:

- N itself is a sock (a unix socket or a pointer file; see "sock").
- The `.sock` that N's meta points to (see "sock" in main).
- `N/.sock`, then `N.sock`.
- `N/.in` with `N/.out`, then `N.in` with `N.out`. Both must be there and both must be FIFOs.

Only the one taken is used. If it cannot be connected to, the call cannot connect (see "Cannot connect"); it does not fall back to the next one.

### Cleanup

- Also remove anything opened using the alternative spelling: `N.sock`, `N.in`, `N.out`, `X/<domain>.sock` from the branch [top.md](top.md), and so on. When the endpoint itself is a sock file, remove that file.
- If these are left behind, others will think the endpoint still accepts requests. Checks that only look and send nothing (for example the look in "One way to call" in aos-spec/base) count it as accepting requests; whoever connects reaches a sock no one answers, or gets stuck on an `.in` no one reads.
- A process killed forcibly (for example by SIGKILL) cannot clean up after itself: a proc is cleaned up by the kernel that manages it; without a managing kernel, it can only be left as it is.

### Cannot connect

- unix socket: when nobody listens, the connection is refused at once.
- Pointer file: after the accepting side is killed, its old port may not refuse at once (about 2 seconds on Windows; from WSL, possibly never). The caller waits at most 1 second for the connection; if there is none by then, it cannot connect.
- Pointer file, once connected: the caller waits at most 1 second for the `ok` line after it sends the token. With no `ok` by then (nothing came, the connection closed, or something else came), the call fails per "Incomplete reply" (exit code 125).
- After `ok` there is no time limit: a request may run long.
- The old port may later belong to another program. What comes back is then not `ok`: the call fails the same way and never counts as a success.

### Order of opening several socks

A suggestion; not following it is not an error: when one process opens several socks (for example `X/.sock` and also `X/<domain>/.sock`), open the deeper ones first and the topmost one last.

- Then, when the topmost one answers, the deeper ones all answer too, and callers need only wait for the topmost one.
- If the topmost one is opened first instead: when the process is killed hard and started again, the old deeper socks are still there, so for a moment a caller may connect to an old one and fail to get through.
