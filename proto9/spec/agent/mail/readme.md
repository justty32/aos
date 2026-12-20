This file is the spec of mail, an agent subdomain: put a letter in another agent's mailbox.

# mail: the mail spec

← [agent](../readme.md)

Each agent has one mailbox, with everything under `X/agent/mail/`. Letters do not enter the conversation. The recipient decides when to read them and whether to act: a letter is information or a request, not an order. To send a letter, run the recipient's delivery program `R/agent/mail/.exec`; the recipient receives it even while stopped or asleep. The mailbox owner uses `send`, `ls`, `show`, `rm`.

Sending a letter is a separate category: it is neither a request nor exec; this spec defines delivery. say and ask enter the conversation now and require the other side to be running. mail waits in the mailbox, even while the other side is stopped or asleep, and identifies replies. Both can be used.

Read this if you send or read letters or build an agent.

## Why

With only say and ask, agents cannot communicate while the other side is stopped or report whether work is done. mail puts the letter in the recipient's mailbox to read when it starts, and identifies which letter a reply answers.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main/main.md](main/main.md) | Sender, recipient, and letters (required keys, any other key); delivery and receiving (delivery program, `put`, while stopped, bad letters) |
| Main | [main/send.md](main/send.md) | Numbers, sending (`send`), reading (`ls`, `show`, `rm`) |
| Main | [main/event.md](main/event.md) | The event `new_mail`, who can use it, log; hooking up to agent (requests, delivery program, taking in letters at start, stopping) |
| Details | [main/detail.md](main/detail.md) | Edge cases of some rules in main: `put` checks, `send -j` and `--re`, `ls` and `show` formats, the line `mail_notify` prints |
| Declaration | [decl/](decl/main.json) | Read-only requires of an agent with a mailbox, one file per page (`main.json`, `send.json`, `event.json`, `detail.json`): the delivery program is there and refuses bad letters and other words, `show`/`rm` of a missing number and refused `send` forms change nothing, `ls` columns and filters, `hook ls` has `new_mail`, no stderr; each `_note` names the heading of every require |
| Implementation | [impl.md](impl.md) | Not required by the spec: where the shipped `mail_notify` is, and `mail_gate`, a hook that can stand in for it |

Runnable files: none.
