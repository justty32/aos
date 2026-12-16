This file covers "send requests on behalf of the user" split off from the branch "the aos command" of the base spec: `aos req` finds where X accepts requests, sends the request, and prints the reply.

# base: the aos command sending requests on behalf of the user

← [cmd](readme.md)

Request, endpoint, and frame: see aos-spec/base/req. "Its own output and exit code": see [main.md](main.md). Below, X is the target object.

## aos req

`aos req X [argv…]`: sends a request to X per aos-spec/base/req.

### Find where requests are accepted

Look in this order:

- X itself is a sock.
- The `.sock` that X's meta points to (see "Two ways to send a request" in aos-spec/base/req).
- `X/.sock`.
- `X.sock`.
- `X/.in` plus `X/.out`.
- `X.in` plus `X.out`.

### Send and receive

- Write the first line per "Two ways to send a request" in aos-spec/base/req, then send stdin.
- Split the reply into frames as it arrives (see "Exit codes and frames" in aos-spec/base/req): print `o` frames to stdout and `e` frames to stderr as soon as data arrives. The N of the end frame is the exit code.

### When aos req fails

The note is printed on stderr per "Its own output and exit code".

| Case | Exit code |
|---|---|
| No place that accepts requests | 127 |
| Cannot connect (see "Cannot connect" in aos-spec/base/req): the sock refuses the connection or does not answer in time, or `.in` / `.out` cannot be opened | 126 |
| Incomplete reply: no end frame, an unreadable frame header, or something after the end frame | 125 |

### No switching to run

It does not check whether X has a `.exec`: if X does not accept requests or cannot be connected to, it never switches to running (see "No falling back between run and request" in aos-spec/base/req).
