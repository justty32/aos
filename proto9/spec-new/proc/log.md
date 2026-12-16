This file covers the "log" branch of the proc spec: the optional `X/log`, a record for people to read; whether it exists and which file to use, who writes to it (content sources, who opens the file, limits), what to write (format, what stays out), how to read it, and suggestions; details are at the end.

# proc: log

← [proc](readme.md)

A log is a record for people to read: when a proc started, when it stopped, and what happened in between. A model reading it as text also counts as a person reading it.

The log belongs to the proc: `X/log` is at the endpoint's top level (see "Wrap the endpoint's top level" in aos-spec/base/req).

Endpoint, the endpoint's top level, request, end frame: see aos-spec/base/req. What starts it, target: see main. X is the endpoint of a proc.

## Whether it exists and which file

### log is optional

`X/log` is a readable file. If it is absent, no log is provided.

When a request to this proc gets no end frame (see "Exit codes and frames" in aos-spec/base/req), the caller tells people to look at this log.

### Finding the file

`X/log` is a text file; its name may have any extension. When there are several, choose only one, in this order:

```
log > log.json > log.md > log.txt > others (default sort by letters and digits)
```

Below, `X/log` means the file chosen by this rule when reading (`X log`), or the file opened by whoever opens it when opening or trimming.

## Who writes into it

### Where the content comes from

The text in `X/log` comes only from the stdout and stderr of this proc's long-running process, connected by what starts it (see "Who opens the file").

A proc that wants to log prints to its own stderr; it does not open a file of its own to write `X/log`.

### Who opens the file

By default, nobody opens it: the proc's stdout and stderr go to `/dev/null` (on a system without it, to its equivalent).

Only when whoever requests the proc's start asks for a log does what starts it open the file and connect the proc's stdout and stderr to it.

### Limits

Before each start, if a file is opened, whoever opens it does two things:

- If `X/log` is over 1 MiB, keep only the last 64 KiB, starting at a whole line.
- Then write a separator line: `<time> <domain>: starting <target>`.

## What to write

### Format

One thing per line, in English. No fixed fields, no levels.

### What stays out of the log

Passwords and keys, the whole env, and conversation content (messages, answers, system prompts, tool inputs and results).

## Reading

### How to read it

`X log` prints only the last 20 lines. If these 20 lines exceed 1 KiB (1024 bytes), it prints only the last 1 KiB, starting at a whole line.

To see the whole file or follow it, read it directly: `cat X/log`, `tail -f X/log`.

## Suggestions

### Logs of subdomains

The spec does not govern this; the following are only suggestions.

- Most subdomains are built on the proc spec. They should all write to `X/log`: print to the same stderr, with the domain name at the start of the line, per "Format".
- Only for special needs, put logs under `X/logs/`, for example `X/logs/<domain>.log`, `X/logs/<domain>/<name>.log`; or put them somewhere of your own.

### log is not the source of truth

Suggestion: the log is only a record for people to read, not the source of truth. Other things each have their own place:

| What to see | Where |
|---|---|
| The current situation | `state`, `status` |
| Warnings not yet handled | From the second line of each domain's own status, for example `X <domain> status` |
| Success or failure of this call, and why | Exit code and stdout |
| Conversations | That domain's own conversation record |
| Things to tell programs | Events (see aos-spec/base/hook) |

The log records what none of the above has: start, stop, internal errors nobody else can catch, and the target's raw output. A reason already in a reply need not be copied into the log.

## Details

### log is optional

The reason for a failure is still written to stdout; no separate `.err` is opened.

### Finding the file

- Always read the content as plain text, including `.json`, with no special handling.
- `log.jsonl`, `log.1` and the like also count under the name log; when there are several, choose only one.
- Whoever opens the file (see "Who opens the file") uses the file name given by whoever requested the proc's start; the name may have an extension.
- `X log` looks only for `log` and `log.*`, in the order above. If another file name was given (for example `out.txt`), it is not found.
- When an old `X/log` is already at the endpoint, the old file is found first. Example: `log.txt` is given while the old `X/log` is still there; the old file is printed.
- When the target's cwd is its endpoint, do not open a file named `log` (or `log.*`) there yourself.

### Where the content comes from

- A command's reply is not a log.
- A process that is run (exec), such as `.exec` or a hook program, does not log. Where its stderr goes is set by what runs it (see "exec" in aos-spec/base).
- When another spec says "commands never print to stderr", it governs the commands' replies. The stderr of a long-running process goes to the log (to `/dev/null` when there is no log), not into a reply, so logging to stderr does not break such a rule.
- When a spec says "goes into `X/log`" or "write a line in `X/log`", it means when there is a log. When there is no log, that line has nowhere to go, and no file is opened for it.
- When stdout goes to a file, it is usually block-buffered: text arrives late, and the last lines are lost when the process is killed. stderr is not, so print to stderr.

### Who opens the file

- If what starts it has already connected it (to a log or to `/dev/null`), the proc does not open one itself. The spec of what starts it defines how the proc knows it is already connected.
- If nobody connects it, the proc decides for itself: connect to its own `X/log`, or provide no log.
- Always open in append mode, with permissions for the owner only (on unix: `O_APPEND`, 0600).

### Limits

- "Each time before starting it": the first start and every start after a stop both count.
- There is no limit while running; a proc that prints too much is responsible for it.
- People may truncate `X/log` to 0 at any time; with the file opened in append mode, writing continues after truncation.
- Apart from these two cases (keeping only the last part before a start, and people truncating to 0), nobody changes what has already been written.

### Format

- Lines written by aos's own programs read `<time> <domain>: <one sentence>`.
- Time is UTC, written as `2026-12-07T14:46:38Z`.
- What the target prints goes in unchanged.

### What stays out of the log

What starts it does not filter the target's output; the target is responsible for it.

### How to read it

- When the last line alone exceeds 1 KiB, print the last 1 KiB of that line.
- `X state` still prints the whole file.
- When there is no `X/log`, return a non-zero exit code and explain in English on stdout, per the details of "A proc with a sock also accepts state and log" in main.
- For a proc with a sock, X trims the output itself.
- For a proc without a sock, read `X/log` directly: no process trims the output, so you read the whole file.

### Logs of subdomains

- Each subdomain opens, writes, and clears `X/logs/` itself. What starts it does not touch it: no trimming, no separator lines.
- `X log` prints only `X/log`, not `X/logs/`.
- `X/logs/` belongs to the proc spec and, like `X/log`, may be at the endpoint's top level: "belongs to the proc spec" in "Wrap the endpoint's top level" in aos-spec/base/req also covers `logs` and `log` with an extension.
- Suggestion: records for programs to read (conversations, usage, accounts, events) are not called log and do not go in `X/log` or `X/logs/`; put them under your own domain with another name.
