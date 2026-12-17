This file contains main of the mail spec: sender, recipient, letters, delivery, and receiving.

# mail: main

← [mail](../readme.md)

exec, metatable, `AOS_MTPP`: see aos-spec/base. log: see aos-spec/proc. start, wake: see aos-spec/proc/kernel. An agent's endpoint: see aos-spec/agent. Below, X is the mailbox owner's endpoint (an agent), and R is the recipient's endpoint.

## Sender and recipient

Sender and recipient must both be agent instances that follow aos-spec/agent.

- The sender is always the mailbox owner: a letter sent by `X agent mail send` has X's endpoint as `"from"`, regardless of who called send (its brain through a tool, a hook, timer, tools call). send does not accept `--from`.
- A non-agent (a script, a kernel…) cannot be a sender itself. It must use an agent's send, making that agent the sender.
- The recipient does not verify the sender: for a letter received by `put`, do not check whether `"from"` is an agent or actually called `put`.
- A recipient may be a folder that stands for an agent elsewhere: it holds that agent's delivery program and takes letters for it, and something else carries them on. Sending to it is the same as sending to an agent; such a folder takes nothing but letters.

## Letters

A letter is a JSON object.

- Required: `"id"`, `"from"`, `"to"` (endpoint, absolute path), `"at"` (UTC, written as `2026-12-07T14:46:38Z`), `"status"`, `"title"` (one nonempty line without TAB or other control characters [Unicode category Cc]).
- Optional: `"text"` (body), `"re"` (id of the letter being answered), `"reply_to"` (endpoint for replies instead).
- Optional: `"topic"` (the matter: a nonempty, single-line tag of at most 80 characters, without TAB or other control characters [Unicode category Cc]). Letters about the same matter share a topic so they can be listed together (`ls --topic`); replies keep it. Receive and read letters without a topic as usual.
- Suggested keys: `"outputs"` (where results are), `"not_done"` (what was not done), `"decide"` (what the other side must decide). Omit empty keys.

Any other keys may be added; the mailbox keeps them without reading them. Never change a sent letter; send another to add information.

## status

status accepts only six values:

- `REQUEST`: please do something.
- `PROGRESS`: not done yet; a progress report.
- `DONE`: done.
- `BLOCKED`: stuck.
- `NEEDS-USER`: only the user can decide; I stop here.
- `FAILED`: gave up.

The last four are final. Anyone accepting a `REQUEST` must eventually send a final reply (with re). Taking a long time is not `BLOCKED`. Nothing checks this.

## Delivery

To send a letter to R, the sending side runs R's delivery program and passes the whole letter (JSON, UTF-8) on stdin.

- The delivery program is fixed at `R/agent/mail/.exec`, with argv `put`. It runs in the sending side's own process.
- The fixed location does not follow `AOS_MTPP`. Its file name matches the exec metatable, so `aos exec R/agent/mail put` also runs it; the definition of sending does not rely on this.
- Mailbox storage (folders, file names, format) is up to the recipient's implementation. Apart from running the delivery program, the sender touches nothing under `R/agent/mail/`.
- If the delivery program is missing or cannot run, delivery fails with a non-zero exit code. Try no other route.
- The delivery program writes no log; errors go to stdout as below.

## put

`put`: receive one letter. The delivery program accepts only `put`; for anything else, return a non-zero exit code and explain in English on stdout. It is intended for send. Anyone running it directly to send a letter must still meet "Sender and recipient" (`put` does not check).

- Check that the letter parses as a JSON object, has required keys, uses one of the six status values, and follows "Letters" for `"title"` and `"topic"`. Otherwise, reject it with a non-zero exit code and an English explanation on stdout. For finer points, see details.
- On acceptance, assign a number, put the letter in the mailbox, and send `new_mail`. Return exit code 0 with empty stdout.

## When R is running or stopped

- While R runs, the delivery program passes the letter to R's process, which immediately numbers it, puts it in the mailbox, and sends `new_mail`.
- While R is stopped or asleep, still receive letters: the delivery program checks them per "put" and stores valid letters. Numbering and `new_mail` wait until R starts. Return exit code 0 and print one English line on stdout, for example `R is not running; the letter will be read when it starts.`
- When R starts and takes stored letters into the mailbox, do not recheck for TAB or other control characters. Replace control characters with spaces when printing (see details).
- Passing letters to R's process and storing them while stopped are up to R's implementation.

## Receiving

Exit code 0 from `put` means the letter was received: a running recipient immediately takes it into the mailbox; a stopped or sleeping one waits until startup. The recipient need not check anything on a schedule.

- A letter does not wake the recipient. To wake it, call its managing kernel (wake, start).
- `put` rejects bad letters immediately, so the sender knows at once; they never enter the mailbox.

## Unreadable letters are deleted

Delete anything already in the mailbox that later becomes unreadable (for example, a letter stored while X was stopped that cannot be read per "Letters" on startup). Assign no number, send no event, and do not notify the sender.

On deletion, print one English warning line on the agent's stderr, which goes into `X/log`. Give only the reason, not content, for example `2026-12-08T09:30:01Z mail: deleted a letter it could not read (not a JSON object)`.
