This file contains main of the request spec: what a request is, two ways to send a request, each domain says where it accepts requests, exit codes and frames, only argv and stdin go with a request, no falling back between run and request, and the bundled program is a wrapper.

# req: main

← [req](readme.md)

Object, unix path, meta and `"mapping"`, exec: see aos-spec/base.

## What a request is

One request = endpoint + argv + stdin, giving a reply and an exit code.

- endpoint: an object (a unix path), the entry point for the request.
- argv: the function to run. Subdomains and subcommands come first, then arguments and modifiers. Arguments and modifiers are the same kind of thing (for example `--xxx yyy`); their spelling, order, and rules follow python's argparse. For the order of the words and the action words every level shares, see "Order of words" and "Shared action words" in aos-spec/base.
- stdin: the actual input.
- reply: the actual output, in two kinds of frames, stdout and stderr; the exit code also comes this way (see "Exit codes and frames").

Notation: when a spec writes `X a b c`, it means sending a request to endpoint X with argv `a b c`. When something is run (exec) instead, the rule says so.

## Two ways to send a request

N is the endpoint. There are two ways to send a request: sock, and separate write and read.

### sock

A sock is a file where the accepting side waits for connections; each connection carries bytes both ways. The file is a unix socket, or, where the accepting side cannot open one (Windows), a pointer file: a regular file that says where to connect (see "sock" in details).

- If N is a file, N itself is the sock.
- If N is a folder, first check whether `"mapping"` in N's meta has `".sock"` (meta and `"mapping"`: see "File names and lookup" in aos-spec/base). If what it points to is a sock, use that; if it points nowhere, or to something that is not a sock, use `N/.sock`.

After connecting, write argv on the first line (separated by spaces), then stdin. To end the input, close the writing half of the connection and keep the reading half. Read the reply from the same connection.

An input that did not end this way is not a whole input: a request that needs all of its stdin is not carried out when the caller goes away first (see "The end of the input" in details).

### Separate write and read

Write to `N/.in`, in the same format as for sock; read the reply from `N/.out`. The reply's frames, including the end frame, are written to `.out` (see "Exit codes and frames").

`.in` and `.out` are FIFOs. A system without FIFOs (Windows) has only sock.

When the endpoint is file X itself, X is the sock, and write and read cannot be separated.

### Alternative spelling

- `N.sock` is the same as `N/.sock`.
- `N.in`, `N.out` are the same as `N/.in`, `N/.out`.

### When both exist

When both `.sock` and `.in` / `.out` exist, use `.sock`.

### Cleanup

Whoever opens `.sock`, `.in` / `.out`, and so on and waits for requests is the accepting side. When it stops normally, it removes what it opened.

### Cannot connect

When the caller cannot connect (the sock refuses the connection, or the address in a pointer file does not answer in time; see details), treat the other side as not running. When no one accepts requests on `.in` / `.out`, handle it yourself (see "Only argv and stdin go with a request").

## Each domain says where it accepts requests

Each domain's spec defines the paths on which an endpoint accepts requests and the argv each path accepts.

## Exit codes and frames

Exit code: 0 means everything is fine. For the other values, see "Common exit codes" in aos-spec/base.

The reply is sent frame by frame. Each frame starts with a one-line frame header (ASCII, ending with a newline), followed by data when there is any:

| Frame header | Meaning |
|---|---|
| `o <n>` | The next n bytes are a piece of stdout |
| `e <n>` | The next n bytes are a piece of stderr |
| `x <N>` | End frame. N is the exit code of this request (0 to 255) |

The end frame is always the last frame; close the connection after sending it.

### How the caller receives

Use the data from `o` unchanged as output, the data from `e` as error output (if the caller cannot keep the two apart, joining them is fine), and the N of the end frame as the exit code. A caller that shows the reply of a shut-in endpoint on a terminal replaces control characters first (see "Send and receive" in aos-spec/base/cmd).

### Incomplete reply

These three cases count as failures:

- The reply ends without an end frame: the other side crashed, the connection broke halfway, or the other side does not follow this rule.
- A frame header cannot be read.
- Something comes after the end frame.

The caller supplies exit code 125, passes on what it has received, and explains on a new line in English that the reply is incomplete, asking the reader to look at the other side's log.

### Frames over .in and .out

The same frames are written to `.out`; close `.out` only after writing the end frame.

### Running and reading files have no frames

Running (see "exec" in aos-spec/base) and reading a file are not requests; they have no frames and no end frame.

## Only argv and stdin go with a request

Only argv and stdin go with a request. aos does not cover the things below; each uses the simplest default. Whoever wants different behavior supports it and says so.

- The reply has two kinds of frames, `o` and `e`: what goes in `e` is up to the other side; putting everything in `o` is fine.
- env is not sent: the other side uses its own env.
- Likewise for paths: cwd is the other side's.
- When the input written to `.in` counts as ended, and what happens when several sources write or read at the same time: handle these yourself.

## No falling back between run and request

Running and requesting do not stand in for each other (as in "Nothing else is an operation" in aos-spec/base). If a request cannot connect, it fails; it does not turn into running. If running fails to start, it does not turn into a request.

Looking first is not falling back. A caller may check whether the object accepts requests and then choose one of the two, as `aos call` does (see "aos call" in aos-spec/base). For an object that runs itself and also takes requests, `aos call` chooses neither and reports an error asking which one. The choice is made once: after it, a request that cannot connect still fails, and a run that cannot start still fails.

## The bundled program is a wrapper

For a proc that accepts requests (kernel, agent), the actual function is the request. The program it bundles for others to run is a wrapper for convenience: it still sends a request and only adds the one step that must be done on the caller's side.

- This applies only to running kernels and agents. Definitions not yet running and tools are programs to begin with; they have no sock to wrap, so they are not the wrappers this rule means.
- The wrapper of a domain is attached in the instance at `X/<domain>/.exec` and is called by running X with that domain's words (see "Words that need the caller's side" in aos-spec/base).
- Words that need no step on the caller's side: the wrapper passes them on unchanged as a request, and its stdout and exit code are that reply's. Running the wrapper with those words gives what the request gives. `help` is the exception: the wrapper should answer it itself (see "help of an attached program" in aos-spec/base).
- Sending mail is outside the scope of this rule; it follows aos-spec/agent/mail.
