This file covers "send requests on behalf of the user", split from the branch "the aos command" of the base spec: `aos req` sends requests and prints replies; `aos call` inspects X first, then chooses `aos req` or `aos exec`; details at the end of the file.

# base: the aos command sending requests on behalf of the user

← [cmd](readme.md)

Request, endpoint, and frame: see aos-spec/base/req. "Its own output and exit code" and "aos exec": see [main.md](main.md). "One way to call": see [call.md](../call.md). Below, X is the target object.

## aos req

`aos req X [argv…]`: send a request to X per aos-spec/base/req.

X is required. An empty X is a usage error: exit code 2, nothing sent; write the current folder as `.`.

### Find where requests are accepted

`Y/kernel/srv/<role>`: nearest holder (aos-spec/proc/kernel/srv).

In this order:

- X itself is a sock.
- The `.sock` that X's meta points to (see "Two ways to send a request" in aos-spec/base/req).
- `X/.sock`.
- `X.sock`.
- `X/.in` plus `X/.out`.
- `X.in` plus `X.out`.

For X shut in (see "Words that need the caller's side" in call.md), look from X's real path. A sock must be a real socket inside X's own instance; `.in` and `.out` must be real pipes there. A `.sock` mapping leading outside it is ignored. A link leading outside it is not followed and a pointer file is not taken: cannot connect, 126.

### Send and receive

- Write the first line per "Two ways to send a request" in aos-spec/base/req, then send stdin.
- Split the arriving reply into frames (see "Exit codes and frames" in aos-spec/base/req). Print `o` data to stdout and `e` data to stderr immediately. Use N from the end frame as the exit code.
- From an X that is shut in, or a kernel X that passes the request on to a proc that is, on a stream that is a terminal, what is not printable text is shown as `?`. Any other reply, and piped or redirected output, are unchanged. See "Send and receive" in details.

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

`aos call X [argv…]` simplifies "One way to call": inspect X once and choose `aos req` or `aos exec` for the caller.

Look at the files:

- The exec side: `aos exec X [argv…]` has something to run (see "aos exec" in main.md). That is an attached program (X is a folder without its own exec metatable, and the first word names a folder `X/<word>` with one), or X runs itself (X is a folder with an exec metatable, or X is an executable file).
- The req side: a request entry is found per "Find where requests are accepted".
- An attached program: use `aos exec X [argv…]`, also when X takes requests: it passes every other word on as a request.
- X shut in (see "Words that need the caller's side" in call.md), and `X/<first word>`, or X itself, is by its path a folder the caller's install has a program for, but that folder is gone or is something else: exit code 126, nothing sent or run (see "aos call" in Details below). A relative X is also taken from the env's `PWD`: the folder the caller stands in may be the one moved, and only `PWD` still has its old name. The agent inside can move the folder away; its words do not become a request because of that.
- Only the exec side: use `aos exec X [argv…]`.
- Only the req side: use `aos req X [argv…]`, including "When aos req fails".
- X runs itself and also takes requests: choose neither. Exit code 2, nothing sent or run; one line on stderr names the file each side rests on and asks for `aos exec X [argv…]` or `aos req X [argv…]` (see "aos call" in Details below).
- Neither side: if X is a folder, exit code 126 (see "aos call" in Details below); otherwise use `aos exec X [argv…]`.
- X is required; omission is a usage error (exit code 2), and so is an empty X: nothing sent or run; write the current folder as `.`. `aos` does not parse words after X.

### aos call chooses once

Choose before sending or running anything. Never choose again.

- After choosing a request, connection failure gives 126 and an incomplete reply gives 125. Do not then run X.
- After choosing to run, an unrunnable X gives the result defined by `aos exec`. Do not then send a request.
- An attached program forwards words as a request itself; this is not a second `aos` choice.
- To choose explicitly, use `aos req` or `aos exec`.

## Details

### Send and receive

- When stdin is a terminal, nothing special is done; it is read directly as usual.
- When the other side closes the connection first, any stdin not yet sent is dropped silently; this is not an error.
- A sock path longer than the system's limit for sock addresses can still be connected to.
- The reply of a shut-in X (see "Words that need the caller's side" in call.md) is chosen by an agent that is not trusted, and a terminal obeys control bytes. So on a terminal they are shown as `?`, as `ls` does with file names.
  - Kept: newline, tab, and every other valid UTF-8 character.
  - Shown as one `?` each: every other control character from U+0000 to U+001F (ESC, CR, BS and BEL among them), DEL, U+0080 to U+009F, and each byte that is not valid UTF-8.
  - A character split between two pieces of the reply is still one character.
  - It holds for stdout, stderr, and `aos`'s own line about a failed request; for `aos req`, `aos call`, and attached programs that pass words on as a request.
  - X counts as shut in also when X is outside but the place that takes its requests leads inside.
  - When X is a kernel and the words ask it to pass the request on (`kernel procs <proc id> <words>`, or `procs <proc id> <words>` to `X/kernel`; see "procs" in aos-spec/proc/kernel), the proc's instance `X/kernel/procs/<proc id>` is looked at the same way, and so on down through every `kernel procs`: the reply counts as shut in when any of them is, or when the instance cannot be seen from here.
  - It is judged from the caller: a caller inside the same instance is not covered.

### When aos req fails

- No place that accepts requests: `aos: <X> takes no requests now (no .sock, no .in/.out there): it is not running, or it never takes requests`
- Cannot connect: `aos: <X> is not running (cannot connect: <reason>)`
- Incomplete reply: explain per "Incomplete reply" in aos-spec/base/req and ask the reader to look at the other side's log, for example `aos: the reply from <X> ended without its closing frame "x N" …`, `aos: the reply from <X> is not in frames …`. Print this line on stderr after all reply content has been printed.

### aos call

X is a folder with no place that accepts requests and nothing `aos exec` would run: exit code 126, and the line names both.

```
aos: <X> takes no requests now and has no exec metatable: it is not running, and there is nothing to run
```

X runs itself and takes requests (see the rule "aos call" in this file): exit code 2, nothing sent or run; the line names what each side rests on.

```
aos: <X> answers both ways (exec: <file>; req: <place>); nothing done, aos call does not choose: type aos exec <X> <words…> or aos req <X> <words…>
```

`<file>` is the absolute path `aos exec` would run; `<place>` is the sock, or `.in` and `.out`; `<words…>` are the words after X, shell-quoted.

The folder of an attached program is gone from a shut-in X that takes requests: exit code 126, nothing sent or run.

```
aos: <X>/<word> is in an instance shut in a namespace and is not the folder the install made there (moved away?): its program cannot be run; nothing sent
```

Every other failure prints what `aos req` or `aos exec` prints.

When X is an aspect folder, some failures above and `aos help` add one line: see "Hints about aspect folders" in aos-spec/base/ext.
