This file contains main of the mail spec (events and hooking up to agent): `new_mail`, the default `mail_notify`, access, log, success and failure, and connecting the mailbox to agent.

# mail: main (events and hooking up to agent)

← [mail](../readme.md)

Request, endpoint, `.sock`: see aos-spec/base/req. log, "Answer pending calls before stopping": see aos-spec/proc. The kernel's kill: see aos-spec/proc/kernel. emit, hook, `--from`, `started`, success and failure, "Carry on from the instance", `S/agent/hooks/` of the source: see aos-spec/agent. tools call: see aos-spec/agent/tools-call. timer: see aos-spec/agent/timer. Letters, delivery, the mail door, `put`: see [main.md](main.md). Numbers, send, ls: see [send.md](send.md). Below, X is the mailbox owner's endpoint.

## Events, who can use it, log

### new_mail

When the mailbox takes in a new letter, use emit to send `new_mail` (not a built-in event). JSON content: `"agent"`, `"letters": [{"n": number, "from", "title", "re", "topic"}, ...]` (include `"re"` and `"topic"` only if present in the letter).

- While running, send one event per letter. Combine letters arriving while stopped or asleep into one event at startup. Exclude letters deleted as unreadable.
- The startup event also includes `"unread"`, with the same fields as `"letters"`: unseen received letters already in the mailbox before the stop (listed by `ls --new`, not taken in this time). This announces previously unread letters again at startup.
- If no new letters were taken in but there is `"unread"`, still send the event at that time with empty `"letters"`. If neither exists, send no event. Events without `"unread"` work as before.

### mail_notify

The shipped source registers a notify hook named `mail_notify` on `new_mail` by default. It says one line to the agent itself; for the text, see details.

- Include `--from`: if all listed letters (`"letters"` and `"unread"`) share one sender that is an absolute path, use that sender so the reader can identify it at a glance. With multiple senders, use `"agent"` from event JSON. The hook has no `AOS_AGENT_SELF`; it writes `--from` itself per agent's `--from`. Replies still use `mail send`.
- List at most 5 letters each from `"letters"` and `"unread"`; give a count for the rest.
- To stop notifications, use `X agent hook new_mail rm mail_notify`. To select letters, replace it with your own hook. An agent without the hook must call `ls` itself.

### Who can use the mailbox

Anyone who can say to the agent can use its mailbox, as with agent's emit, tools call in tools-call, and timer.

Someone sending in X's name is therefore not necessarily X's brain (for example its child agent, timer, hook, or a tools call caller). The mailbox cannot identify who pressed send. A letter is not authorization: `"from"` is not verified.

### mail's log

Keep no separate log (per aos-spec/proc's log suggestions). Letters and mailbox records are not log. Only on error, print one line on the agent's stderr, into `X/log`, as `<time> mail: <one sentence>`. Include only the number and other side, not title or body (conversation content stays out of the log).

### mail's success and failure

The exit code indicates success or failure. On failure, explain the reason in English on stdout, in any number of lines. mail commands never print to stderr, as with agent commands; warnings in "Unreadable letters are deleted" and "mail's log" are the long-running process's log. Do not use exit codes 3 or 4.

## Hooking up to agent

### Requests of the mailbox owner

The mailbox owner's subcommands are requests to agent, called as `X agent mail <subcommand>` (see "Order of words" in aos-spec/base). `X/agent` takes the same words without the leading `agent` (`X/agent mail <subcommand>`): the same call, written by the path of X's agent aspect folder (see "Two spellings of one call" in aos-spec/base/ext). Specs and examples write `X agent mail …`.

### The mail door is always there

Keep `X/agent/mail/door/` (with `spool/`) in place whether the agent is running, stopped, or asleep, so other agents can deliver letters. While X runs, `door/.sock` takes one letter a call (`put`); remove it with the other sockets when stopping. `X/agent/mail/.exec` stays too: a program that puts the letter on its stdin into this door, for whoever runs it by path (aos-spec/proc/portable).

Mailbox storage follows agent's "Carry on from the instance" and is up to the implementation. Only the door's location is fixed, by "Delivery".

### The mailbox is carried on

The mailbox (received letters, numbers, seen state) follows agent's "Carry on from the instance". Take in letters spooled in the door while stopped or asleep when the agent starts.

### Taking in letters at start

After the agent can accept messages, first take in and number letters spooled in the door. After sending `started`, send `new_mail` per "new_mail" (one combined event for received letters, plus previously unread letters).

- Hold mail subcommands from startup until the combined `new_mail` is sent; run them afterward.
- Afterward, also take in stored letters on every mail subcommand call: a letter sent before the agent could accept messages may finish being stored later.

### Where the default notify hook lives

The default notify hook is `S/agent/hooks/new_mail/notify/mail_notify`, per the agent source's folder layout.

### Remove socks first when stopping

When stopping (per "Answer pending calls before stopping" in aos-spec/proc; kernel kill allows at most 5 seconds), immediately remove `X/.sock`, `X/agent/.sock`, and other entries covered by "Cleanup" in aos-spec/base/req. Do not wait for pending replies. Letters sent afterward wait in the door's spool. Finish answering send and put calls in progress before stopping.
