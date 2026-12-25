This file contains main of the mail spec: sender, recipient, letters, delivery, and receiving.

# mail: main

← [mail](../readme.md)

exec, metatable, `AOS_MTPP`: see aos-spec/base. log: see aos-spec/proc. start, wake: see aos-spec/proc/kernel. An agent's endpoint: see aos-spec/agent. Below, X is the mailbox owner's endpoint (an agent), and R is the recipient's endpoint.

## Sender and recipient

Sender and recipient must both be agent instances that follow aos-spec/agent.

- The sender is always the mailbox owner: a letter sent by `X agent mail send` has X's endpoint as `"from"`, regardless of who called send (its brain through a tool, a hook, timer, tools call). send does not accept `--from`.
- A non-agent (a script, a kernel…) cannot be a sender itself. It must use an agent's send, making that agent the sender.
- The recipient does not verify the sender: for a letter received by `put`, do not check whether `"from"` is an agent or actually called `put`.
- A recipient may be a folder that stands for an agent elsewhere: it has a mail door for that agent and takes letters for it, and something else carries them on. Sending to it is the same as sending to an agent; such a folder takes nothing but letters.

## Letters

A letter is a JSON object.

- Required: `"id"`, `"from"`, `"to"` (endpoint, absolute path), `"title"` (one nonempty line without TAB or other control characters [Unicode category Cc]).
- `"from"`, `"to"` and `"reply_to"` are each one line of text without control characters; `put` refuses others. It does not check what they name.
- Everything else is optional. Common keys: `"at"` (UTC, written as `2026-12-07T14:46:38Z`; send fills it in), `"text"` (body), `"re"` (id of the letter being answered), `"reply_to"` (endpoint for replies instead).
- Optional: `"topic"` (the matter: a nonempty, single-line tag of at most 80 characters, without TAB or other control characters [Unicode category Cc]). Letters about the same matter share a topic so they can be listed together (`ls --topic`); replies keep it. Receive and read letters without a topic as usual.
- Suggested keys: `"outputs"` (where results are), `"not_done"` (what was not done), `"decide"` (what the other side must decide). Omit empty keys.

A letter is JSON, so any other key may be added, with any JSON value. The mailbox keeps every key unchanged without reading it: `put` and taking in letters at start never reject or drop a key they do not know, `send -j` passes keys through, and `ls -j` and `show -j` print them unchanged. No reader requires an optional key. Never change a sent letter; send another to add information.

## Delivery

To send a letter to R, the sending side puts it into R's mail door, `R/agent/mail/door/`, in its own process. It runs nothing of R's.

- R's root is an absolute path. R itself may be a link; below it no name is followed through a link (`agent`, `mail`, `door`, `door/spool`, `door/.sock`). Each of `agent`, `mail`, `door` and `door/spool` must be a real folder, and `door` and `door/spool` must be owned by the sender's user. If not, the letter is not sent.
- First the sender checks the letter as in "put" (it is not sent unchecked), and that it is at most 1 MiB.
- If `door/.sock` is a sock (a unix socket or a pointer file; see "sock" in aos-spec/base/req) that answers, the sender hands it the call `put` with the letter on stdin. Its answer is the result; at most 64 KiB of it is read. It waits at most 5 s to connect and 20 s in all. If a pointer file's port takes the connection but says nothing within 1 s, R is running and busy: the letter is not sent, the exit code is non-zero, and the sender may try again later.
- If there is no `door/.sock`, it is no sock, or it refuses (for a pointer file also: its port takes no connection within 1 s, or it answers the token with something else than "ok"), the sender writes the same bytes into `door/spool/`. The file is `<time in ns, 20 digits>-<sender pid>.json`: first written as `.<name>.tmp` (created new, no link followed, mode 0600), then renamed to `<name>`. Names sort in the order the letters came. The sender does not write if the spool already holds as many entries as R allows, or as many bytes with this letter (2000 and 32 MiB unless R says otherwise: "Box and spool limits" in details), or its own share of them (a quarter).
- The recipient reads `door/spool/` (and `R/agent/mail/spool/`) as input nobody vouches for: names starting with `.` are left (taken away when older than an hour), a link is not followed, only a plain file of at most 1 MiB is read. A letter's file is taken away once the mailbox holding the letter is saved ("Receiving"); any other entry once looked at.
- If `R/agent/mail/door` is not there (an agent from before mail 0.8.0), the letter is not sent. `R/agent/mail/.exec` (see event.md) puts into the door too; a sender does not run it.
- Mailbox storage (folders, file names, format) is up to the recipient's implementation.

Exit codes of the sender: 0 received (a running R numbered it; a stopped R has it in the spool, and stdout has one English line such as `R is not running; the letter will be read when it starts.`); non-zero not received, with an English explanation on stdout (1 not taken or refused, 2 R is not an absolute path, 127 no such folder, 126 R is busy or cannot be reached, the letter is not in; 124 and 125 R did not answer or broke off, so the letter may be in: ask R before sending again; or the exit code R itself gave). Try no other route.

## put

`put`: receive one letter. The door's `.sock` accepts only `put`; for anything else it returns a non-zero exit code and explains in English on stdout. Anyone who puts a letter into a door by hand must still meet "Sender and recipient" (`put` does not check).

- Check that the letter parses as a JSON object, is at most 100 deep, has the required keys, and follows "Letters" for `"title"` and `"topic"`. Otherwise, reject it with a non-zero exit code and an English explanation on stdout. For finer points, see details. The sender runs the same check first, so a bad letter is never put into a spool.
- On acceptance, assign a number, put the letter in the mailbox, and send `new_mail`. Return exit code 0 with empty stdout.

## When R is running or stopped

- While R runs, its `door/.sock` takes the letter, which immediately numbers it, puts it in the mailbox, and sends `new_mail`.
- While R is stopped or asleep, nothing answers at `door/.sock`, so the sender spools the letter. Numbering and `new_mail` wait until R starts.
- When R starts and takes spooled letters into the mailbox, do not recheck for TAB or other control characters. A spooled letter that cannot be read is deleted (see below). Replace control characters with spaces when printing (see details).

## Receiving

Exit code 0 from the sender means the letter was received: a running recipient immediately takes it into the mailbox; a stopped or sleeping one waits until startup. The recipient need not check anything on a schedule.

- A letter does not wake the recipient. To wake it, call its managing kernel (wake, start).
- A bad letter is rejected by the sender at once, so the sender knows; it never enters the mailbox.
- If the mailbox is full, letters wait in the spool until some are read; so do those of a sender whose share of it is full.
- A letter from the spool is saved in the instance before its file is deleted, and with it which files were taken; so an agent cut off at any point ("Cut off" in aos-spec/agent) neither loses a letter nor takes one in twice. A running recipient saves the letter before it answers 0; when it cannot save, it refuses the letter and the mailbox does not have it.

## Unreadable letters are deleted

Delete anything already in the mailbox that later becomes unreadable (for example, a letter stored while X was stopped that cannot be read per "Letters" on startup). Assign no number, send no event, and do not notify the sender.

On deletion, print one English warning line on the agent's stderr, which goes into `X/log`. Give only the reason, not content, for example `2026-12-08T09:30:01Z mail: deleted a letter it could not read (not a JSON object)`.
