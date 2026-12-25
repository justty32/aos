This file covers the "log" branch of the proc spec: the optional log, file lookup, writers, limits, content, reading, and suggestions; details are at the end.

# proc: log

← [proc](readme.md)

A log is for people to read: when a proc started, stopped, and what happened between. A model reading it as text counts too.

The log belongs to proc: `X/log` is at the endpoint's top level (see "Wrap the endpoint's top level" in aos-spec/base/req).

Endpoint, the endpoint's top level, request, end frame: see aos-spec/base/req. What starts it, target: see main. X is the endpoint of a proc.

## Whether it exists and which file

### log is optional

`X/log` is a readable file. If absent, no log is provided.

If a request gets no end frame (see "Exit codes and frames" in aos-spec/base/req), the caller directs people to this log.

### Finding the file

`X/log` is a text file with any extension. If several exist, choose one in this order:

```
log > log.json > log.md > log.txt > others (sorted by character code, so log.10 comes before log.2)
```

Below, `X/log` means the file selected by this rule for reading (`X log`), or the opened file for opening and trimming.

## Who writes into it

### Where the content comes from

`X/log` contains only stdout and stderr from this proc's long-running process, connected by what starts it (see "Who opens the file").

To log, a proc prints to its own stderr rather than opening `X/log` itself.

### Who opens the file

By default, open no log: send the proc's stdout and stderr to `/dev/null` or the system's equivalent.

Only if whoever requests startup asks for a log does what starts it open the file and connect stdout and stderr.

### Limits

Before each start, whoever opens the file does two things:

- If `X/log` exceeds 1 MiB, keep the last 64 KiB, starting at a whole line. Whoever opens the file may let both numbers be set (the kernel does: "Log limits" in aos-spec/proc/kernel/log).
- Write a separator: `<time> <domain>: starting <target>`.

## What to write

### Format

One thing per line, in English. No fixed fields or levels.

### What stays out of the log

Passwords, keys, the whole env, and conversation content (messages, answers, system prompts, tool inputs and results).

## Reading

### How to read it

`X log` prints the last 20 lines. If they exceed 1 KiB (1024 bytes), print only the last 1 KiB, starting at a whole line.

Read the file directly to see all of it or follow it: `cat X/log`, `tail -f X/log`.

What an agent said and did is not in its log: that is its history, `X agent history ls -n 10` (aos-spec/agent).

## Suggestions

### Logs of subdomains

These are suggestions, not requirements.

- Most subdomains build on proc. Write to `X/log` through the same stderr, with the domain name at the line's start per "Format".
- For special needs, use `X/logs/`, for example `X/logs/<domain>.log` or `X/logs/<domain>/<name>.log`, or a location of your own.

### log is not the source of truth

Suggestion: use the log for people to read, not as the source of truth. Other records have their own places:

| What to see | Where |
|---|---|
| Current state | `state`, `status` |
| Unhandled warnings | From the second line of each domain's status, for example `X <domain> status` |
| This call's success or failure and reason | Exit code and stdout |
| Conversations | The domain's conversation record |

The log records what these do not: starts, stops, internal errors nobody else can catch, and raw target output. Reasons already in replies need not be copied to the log.

## Details

### log is optional

Still print failure reasons on stdout; open no separate `.err`.

### Finding the file

- Read all formats, including `.json`, as plain text.
- `log.jsonl`, `log.1`, and similar names also count as log; choose only one.
- Whoever opens the file (see "Who opens the file") uses the name supplied by whoever requested startup, including any extension.
- `X log` searches only `log` and `log.*` in the order above. Other names (for example `out.txt`) are not found.
- An existing `X/log` is found first. For example, if `log.txt` is specified but an old `X/log` remains, print the old file.
- If the target's cwd is its endpoint, do not open your own `log` or `log.*` there.

### Where the content comes from

- A command's reply is not a log.
- A program run with exec, such as `.exec`, does not log. What runs it decides where stderr goes (see "exec" in aos-spec/base).
- A spec's rule that "commands never print to stderr" applies to replies. A long-running process's stderr goes to its log (or `/dev/null` without a log), not a reply, so logging there does not break that rule.
- "goes into `X/log`" or "write a line in `X/log`" applies only if a log exists. Otherwise, discard the line; open no file for it.
- File-connected stdout is usually block-buffered. Text arrives late, and killing the process loses its last lines. stderr is not, so print there.

### Who opens the file

- If what starts it already connected output to a log or `/dev/null`, the proc opens no log itself. The spec of what starts it defines how the proc knows this.
- If nobody connects output, the proc chooses whether to connect its own `X/log` or provide no log.
- Open in append mode, with owner-only permissions (on unix: `O_APPEND`, 0600).

### Limits

- Include the first start and every restart after a stop.
- There is no running-time limit; the proc is responsible for excessive output.
- People may truncate `X/log` to 0 at any time. Append-mode writing continues afterward.
- Apart from pre-start trimming and people truncating to 0, change no existing content.

### Format

- aos programs write `<time> <domain>: <one sentence>`.
- Use UTC time: `2026-12-07T14:46:38Z`.
- Include target output unchanged.

### What stays out of the log

What starts it does not filter target output; the target is responsible.

### How to read it

- If the last line alone exceeds 1 KiB, print its last 1 KiB.
- `X state` still prints the whole file.
- Without `X/log`, return non-zero and explain in English on stdout per the details of "A proc with a sock also accepts state and log" in main.
- A proc with a sock trims the output itself.
- Without a sock, read `X/log` directly; no process trims it, so the whole file is read.

### Logs of subdomains

- Each subdomain opens, writes, and clears `X/logs/` itself. What starts it neither trims it nor writes separators.
- `X log` prints only `X/log`, not `X/logs/`.
- `X/logs/` belongs to proc and may be at the endpoint's top level. The phrase "belongs to the proc spec" in "Wrap the endpoint's top level" in aos-spec/base/req includes `logs` and `log` with an extension.
- Suggestion: do not call program-readable records (conversations, usage, accounts, events) log or put them in `X/log` or `X/logs/`. Use another name under your domain.
