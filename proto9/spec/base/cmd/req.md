This file covers "send requests on behalf of the user", split from the branch "the aos command" of the base spec: `aos req` sends requests and prints replies; `aos call` inspects X first, then chooses `aos req` or `aos exec`; details at the end of the file.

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

X's declaration comes first (see "aos call looks at the declaration first"). Only when no entry of it answers these words, or X has no declaration, look at the files as below:

- The exec side: `aos exec X [argv…]` has something to run (see "aos exec" in main.md). That is an attached program (X is a folder without its own exec metatable, and the first word names a folder `X/<word>` with one), or X runs itself (X is a folder with an exec metatable, or X is an executable file).
- The req side: a request entry is found per "Find where requests are accepted".
- Only the exec side: use `aos exec X [argv…]`.
- Only the req side: use `aos req X [argv…]`, including "When aos req fails".
- Both sides: choose neither. Exit code 2, nothing sent or run; one line on stderr names the file each side rests on and asks for `aos exec X [argv…]` or `aos req X [argv…]` (see "aos call" in Details below).
- Neither side: if X is a folder, exit code 126 (see "aos call" in Details below); otherwise use `aos exec X [argv…]`.
- X is required; omission is a usage error (exit code 2). `aos` does not parse words after X.

### aos call looks at the declaration first

When X has a declaration (see [decl.md](../decl.md) of base), `aos call` first looks up the words after X on each side, per "Asking without a side" there. Reading a declaration only reads files; X is not called.

- An entry answers on one side only: that side. This holds even when the files show both sides.
- Entries answer on both sides: choose neither, as when the files show both sides: exit code 2, nothing sent or run. In that line each side is written `"<key>" in <absolute path of the declaration file>`, for example `exec: "exec a open" in /r/X/.decl/a.json`.
- No entry answers on either side: look at the files as above.
- What is written wrong in the declaration: one warning line each, as for `aos decl` (see "aos decl" in [decl.md](decl.md)).

When a side chosen by the declaration cannot be sent or run by `aos` itself (`aos req` or `aos exec` printed its own failure line), print one more line saying which entry it was chosen by. An exit code from X does not count and adds no line.

```
aos: aos call chose aos <exec|req> by the declaration "<key>" in <absolute path of the declaration file>
```

### aos call chooses once

Choose before sending or running anything. Never choose again.

- After choosing a request, connection failure gives 126 and an incomplete reply gives 125. Do not then run X.
- After choosing to run, an unrunnable X gives the result defined by `aos exec`. Do not then send a request.
- The same holds when the declaration chose: a stale declaration whose side fails is a failure; the other side is not tried.
- An attached program forwards words as a request itself; this is not a second `aos` choice. While X runs, both its attached program and its request entry exist, so `aos call X <domain> …` finds both sides: type `aos exec` for caller-side words, and `aos exec` or `aos req` for the domain's other words.
- To choose explicitly, use `aos req` or `aos exec`.

## Details

### Send and receive

- When stdin is a terminal, nothing special is done; it is read directly as usual.
- When the other side closes the connection first, any stdin not yet sent is dropped silently; this is not an error.
- A sock path longer than the system's limit for sock addresses can still be connected to.

### When aos req fails

- No place that accepts requests: `aos: <X> takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests`
- Cannot connect: `aos: <X> is not running (cannot connect: <reason>)`
- Incomplete reply: explain per "Incomplete reply" in aos-spec/base/req and ask the reader to look at the other side's log, for example `aos: the reply from <X> ended without its closing frame "x N" …`, `aos: the reply from <X> is not in frames …`. Print this line on stderr after all reply content has been printed.

### aos call

X is a folder with no place that accepts requests and nothing `aos exec` would run: exit code 126, and the line names both.

```
aos: <X> takes no requests now and has no exec metatable: it is not running, and there is nothing to run
```

Both sides exist (see the rule "aos call" in this file): exit code 2, nothing sent or run; the line names what each side rests on.

```
aos: <X> answers both ways (exec: <file>; req: <place>); nothing done, aos call does not choose: type aos exec <X> <words…> or aos req <X> <words…>
```

`<file>` is the absolute path `aos exec` would run; `<place>` is the sock, or `.in` and `.out`; `<words…>` are the words after X, shell-quoted.

Every other failure prints what `aos req` or `aos exec` prints.

When X is an aspect folder, some failures above and `aos help` add one line: see "Hints about aspect folders" in aos-spec/base/ext.
