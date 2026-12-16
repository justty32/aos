This file covers "send requests on behalf of the user" split off from the branch "the aos command" of the base spec: `aos req` finds where X accepts requests, sends the request, and prints the reply; `aos call`, a simplification, looks at X first and then does what `aos req` or `aos exec` does.

# base: the aos command sending requests on behalf of the user

← [cmd](readme.md)

Request, endpoint, and frame: see aos-spec/base/req. "Its own output and exit code" and "aos exec": see [main.md](main.md). "One way to call": see [call.md](../call.md). Below, X is the target object.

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

## aos call

`aos call X [argv…]` is a simplification on top of the form in "One way to call": it looks at X once and picks `aos req` or `aos exec` for the caller.

- First look for an attached program: X is a folder with no exec metatable of its own, and the first word names a folder `X/<word>` that has one (see "aos exec" in main.md). It is there: from here on it is `aos exec X [argv…]`, even when X accepts requests.
- It is not there: look for a place that accepts requests, per "Find where requests are accepted". One is found: from here on it is `aos req X [argv…]`, "When aos req fails" included.
- None is found: from here on it is `aos exec X [argv…]`.
- X must be given; leaving it out is a usage error (exit code 2). `aos` does not parse the words after X.

### aos call chooses once

The choice is made before anything is sent or run, and it is not made again.

- After choosing the request: a sock that cannot be connected to gives 126, and an incomplete reply gives 125. `aos` does not go on to run X.
- After choosing to run: when X cannot be run, the result is what `aos exec` gives. `aos` does not go on to send a request.
- An attached program that passes words on as a request does that itself; it is not a second choice by `aos`. So `aos call X <domain> …` reaches both the words done on the caller's side and the domain's other words.
- To say which one yourself, type `aos req` or `aos exec`.
