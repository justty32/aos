This file contains details of webchat rules in main; each section uses the corresponding rule's heading.

# webchat: details

← [webchat](readme.md)

W is the endpoint of a webchat proc.

## The message

In argv, flags precede the message. Everything from the first non-flag word onward is message text. To start with `-`, put `--` before the message.

```
W webchat send --new -- -1 is a negative number
```

`send help`, with no other word after `send`, follows "help" in aos-spec/base: print what `send` accepts and send nothing. To send the text `help`, use stdin or put it after `--`.

## --model and --effort

- If a name cannot be selected or matches multiple page options, send nothing and return 2.
- If the effort button does not appear in time, send nothing and return 1. W cannot distinguish a slow page from a model without effort selection.

## send's exit codes

Reasons for 1:

- W is disconnected from the page.
- The input box contains a person's unfinished text; W does not overwrite it.
- Timeout while queued.
- W is stopping.
- The effort button did not appear in time.
- The page did not take the message: after the send click no new question appeared in the conversation (the page may show its own notice, such as an error toast). The conversation is unchanged.

Reasons for 2:

- Invalid argv (including a `-t` that is not a finite number above 0).
- Empty message.
- Message too long (see "Too long").
- Unsupported optional item (see "Optional items").
- Model or effort cannot be selected on the page.

Reasons for 7:

- `-t` expired, and W pressed stop on the page.
- The page returned an error after the message showed in the conversation, including exhausted quota.
- The answer was stopped midway.
- The page disappeared midway.

Reasons for 4:

- W does not know the id.
- The conversation is awaiting deletion (keep-or-delete `removing`).
- The conversation is gone: deleted by a person or platform, or no longer openable. Once W detects this, remove its record.

Reasons for 5:

- Login expired.
- The page requires human verification.
- The page changed and W no longer recognizes it.
- A hook blocked the send (see "Blocked by a hook").
- A limit was reached (see "Limit on conversations opened under a name" and "Limit on sends since W started").

If detected only after sending the message, return 7, not 5. The same holds for what would give 2 or 4: after the message went in, 7. A conversation found gone then still has its record removed.

After 6, continue with `--new` to open another conversation. The page does not carry earlier text over.

## stdout on non-zero

An example of W's own reason:

```
webchat /home/u/aos/run/root/kernel/procs/3: unknown session "s9"
```

## webchat status

Do not handle stale `W/webchat/status` left after a forced kill (for example SIGKILL). If `W/state` is absent, do not trust `W/webchat/status`.
