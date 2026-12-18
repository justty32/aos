This file covers "send requests on behalf of the user", split from the branch "the aos command" of the base spec: `aos req` sends requests and prints replies; `aos call` inspects X first, then chooses `aos req` or `aos exec`.

# base: the aos command sending requests on behalf of the user

← [cmd](readme.md)

Request, endpoint, and frame: see aos-spec/base/req. "Its own output and exit code" and "aos exec": see [main.md](main.md). "One way to call": see [call.md](../call.md). Below, X is the target object.

## aos req

`aos req X [argv…]`: send a request to X per aos-spec/base/req.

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
- Split the arriving reply into frames (see "Exit codes and frames" in aos-spec/base/req). Print `o` data to stdout and `e` data to stderr immediately. Use N from the end frame as the exit code.

### When aos req fails

Print the note on stderr per "Its own output and exit code".

| Case | Exit code |
|---|---|
| No request entry found | 127 |
| Cannot connect (see "Cannot connect" in aos-spec/base/req): sock refuses or times out, or `.in` / `.out` cannot be opened | 126 |
| Incomplete reply: missing end frame, unreadable header, or data after the end frame | 125 |

### No switching to run

Do not check for X's `.exec` or switch to running when X cannot accept a request or be connected to (see "No falling back between run and request" in aos-spec/base/req).

## aos call

`aos call X [argv…]` simplifies "One way to call": inspect X once and, when only one side can be called, choose `aos req` or `aos exec` for the caller.

- The exec side: `aos exec X [argv…]` has something to run (see "aos exec" in main.md). That is an attached program (X is a folder without its own exec metatable, and the first word names a folder `X/<word>` with one), or X runs itself (X is a folder with an exec metatable, or X is an executable file).
- The req side: a request entry is found per "Find where requests are accepted".
- Only the exec side: use `aos exec X [argv…]`.
- Only the req side: use `aos req X [argv…]`, including "When aos req fails".
- Both sides: choose neither. Exit code 2, nothing sent or run; one line on stderr names the file each side rests on and asks for `aos exec X [argv…]` or `aos req X [argv…]` (see "aos call" in main-detail.md).
- Neither side: if X is a folder, exit code 126 (see "aos call" in main-detail.md); otherwise use `aos exec X [argv…]`.
- X is required; omission is a usage error (exit code 2). `aos` does not parse words after X.

### aos call chooses once

Choose before sending or running anything. Never choose again.

- After choosing a request, connection failure gives 126 and an incomplete reply gives 125. Do not then run X.
- After choosing to run, an unrunnable X gives the result defined by `aos exec`. Do not then send a request.
- An attached program forwards words as a request itself; this is not a second `aos` choice. While X runs, both its attached program and its request entry exist, so `aos call X <domain> …` finds both sides: type `aos exec` for caller-side words, and `aos exec` or `aos req` for the domain's other words.
- To choose explicitly, use `aos req` or `aos exec`.
