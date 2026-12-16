This file contains the details of the webchat interface: edge cases of some rules in main; each section's heading is the heading of that rule in main.

# webchat: details

← [webchat](readme.md)

W is the endpoint of a webchat proc.

## The message

On argv, the flags come before the message: from the first word that is not a flag to the end, everything is the message. To start the message with `-`, write `--` before it.

```
W webchat send --new -- -1 is a negative number
```

`send help`, with `help` as the only word after `send`, answers per "help" in aos-spec/base: it prints what `send` accepts and sends nothing. To send the text `help`, give it on stdin or after `--`.

## --model and --effort

- The name cannot be selected on the page, or matches more than one: the message is not sent, exit code 2.
- The thinking-level button does not appear within the wait: the message is not sent, exit code 1. The page may be slow, or this model may have no thinking level; the two cannot be told apart.

## send's exit codes

Reasons for 1:

- W is not connected to the page.
- The page's input box holds text someone is in the middle of typing; W does not overwrite it.
- Time is up while still in the queue.
- W is stopping.
- The thinking-level button on the page did not appear within the wait.

Reasons for 2:

- argv is not understood.
- The message is empty.
- The message is too long (see "Too long").
- An optional item this webchat proc does not have (see "Optional items").
- The given model or thinking level cannot be selected on the page.

Reasons for 3:

- It waited too long: `-t` timed out, and W pressed the page's stop for it.
- The page answered with its own error message; a used-up quota counts.
- The answer was stopped halfway.
- The page disappeared midway.

Reasons for 4:

- W does not know the id.
- W is about to delete it (keep-or-delete is `removing`).
- It is gone from the page: a person deleted it, the platform cleaned it up, or it cannot be opened. Once W finds it gone, W no longer knows it.

Reasons for 5:

- The login has expired.
- The page wants a person to verify.
- The page changed and W no longer recognizes it.
- A hook blocked it (see "Blocked by a hook").
- A limit is reached (see "Limit on conversations opened under a name" and "Limit on sends since W started").

When the trouble is found only after the message went in, the code is 3, not 5.

After a 6: to go on, add `--new` and open another conversation. The page does not carry the earlier text over.

## stdout on non-zero

An example of W's own reason:

```
webchat /home/u/.aos/k/kernel/procs/3: unknown session "s9"
```

## webchat status

A stale `W/webchat/status` left behind when W is killed by force (SIGKILL or the like) is not handled: if `W/state` is not there, do not trust `W/webchat/status`.
