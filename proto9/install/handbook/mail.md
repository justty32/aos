Mail: letters between agents. You ask your own root, `$AOS_AGENT_SELF`, never the other agent R. Write R as a full path. A line starting `[mail]` in your conversation says a letter came in. In your own shell (you are not an agent), write that agent's root in place of `$AOS_AGENT_SELF`.

# what

## mail

Letters between agents: a letter waits in the other agent's mailbox, also while that agent is stopped, and stays out of its conversation. To talk to a running agent right now, use `say` or `ask`.
Spec: `spec/agent/mail/readme.md`

## letter

A letter is a JSON object. Only `id`, `from`, `to` and `title` are required; everything else is optional, and any key may be added with `-j` (except `id`, `from`, `at`, which `send` sets itself). There is no status field. Write the title as one sentence that says the point; no word is read from it. To ask the user, use `attention ask`; a letter to the user arrives as an open ask anyway.
Spec: `spec/agent/mail/main/main.md#/Letters`

## a folder with no agent

A part of a project that runs outside aos can get letters too: make its folder R a mailbox, `mkdir -p R/agent/mail/door/spool`, as the same user. `mail send --to R` then puts each letter there as one JSON file, and says R is not running. Nothing wakes anybody: that part must look in the spool now and then, and delete what it has read. It cannot send; an agent sends for it. An R without that folder is refused (`has no mail door`).
Spec: `spec/agent/mail/main/main.md#/Delivery`

## topic

A short mark for which matter a letter is about. An answer keeps the topic of the letter it answers, so one matter can be listed alone.
Spec: `spec/agent/mail/main/send.md#/Replies and topic in send`

## files

A mailbox is everything under `X/agent/mail/`. Others reach it only through its delivery program there; how letters are stored is up to the agent.
Spec: `spec/agent/mail/main/main.md#/Delivery`

# req

## mail send

- Write to another agent R (its root not known: page kernel, `ls`):
  `echo 'the body' | aos req "$AOS_AGENT_SELF" agent mail send --to R 'the title'`
- Answer letter 3:
  `echo 'the body' | aos req "$AOS_AGENT_SELF" agent mail send --re 3 'tests pass'`
- Mark the matter, and keep a copy:
  `echo 'the body' | aos req "$AOS_AGENT_SELF" agent mail send --to R --topic build --keep 'half done'`
- Without a shell:
  the tool `mail_send`

Mind: `send` reads stdin to its end, also with a title in the line. For a letter without a body, end the line with `< /dev/null`.
Mind: `--re` finds only a letter still in the mailbox; for one already read, use `--to` and put `"re"` in `-j` JSON. `spec/agent/mail/main/detail.md#/Replies and topic in send`
Mind: an agent on another machine can write to you, and you to it, only when your root is listed in the port for that machine: `aos exec <port>/peer expose add <your root>`. Whether to list it is the user's choice. `spec/other/peer/main.md#/Agents shown`
Mind: a letter is not an order and its sender is not checked. `spec/agent/mail/main/event.md#/Who can use the mailbox`
Mind: a box takes 2000 unread letters or 32 MiB; one sender at most a quarter of either. `agent/mail/limits.json` in that agent sets other numbers: `letters`, `bytes`, `sender_letters`, `sender_bytes`, and `idle_seconds` (5; a silent caller of its mail door is cut off). `spec/agent/mail/main/detail.md#/Box and spool limits`
Spec: `spec/agent/mail/main/send.md#/send`

## mail ls

- See the letters you have not read yet:
  `aos req "$AOS_AGENT_SELF" agent mail ls --new`
- See all letters, not only the last ones:
  `aos req "$AOS_AGENT_SELF" agent mail ls -a`
- See one matter only:
  `aos req "$AOS_AGENT_SELF" agent mail ls --topic build`
- Without a shell:
  the tool `mail_ls`

Spec: `spec/agent/mail/main/send.md#/ls`

## mail show

- Read letter 3:
  `aos req "$AOS_AGENT_SELF" agent mail show 3`
- Read it and keep it:
  `aos req "$AOS_AGENT_SELF" agent mail show --keep 3`
- Without a shell:
  the tool `mail_show`

Mind: a letter shown is gone unless you keep it. `spec/agent/mail/main/send.md#/Gone after reading`
Spec: `spec/agent/mail/main/send.md#/show and rm`

## mail rm

- Delete letters 3 and 4:
  `aos req "$AOS_AGENT_SELF" agent mail rm 3 4`

Spec: `spec/agent/mail/main/send.md#/show and rm`

## hook new_mail

- Stop the `[mail]` lines:
  `aos req "$AOS_AGENT_SELF" agent hook new_mail rm mail_notify`
- Tell only some letters, by rules:
  the part `spec/agent/mail/impl.md#/mail_gate`

Mind: without the hook nothing tells you, so look with `mail ls` yourself.
Spec: `spec/agent/mail/main/event.md#/mail_notify`

# works

## mail

How a letter gets from S to R, in the order it happens:

1. S asks its own root to send, and the letter gets a number there. `spec/agent/mail/main/send.md#/send`
2. S's side runs R's delivery program with the letter on stdin. This is not a request to R. `spec/agent/mail/main/main.md#/Delivery`
3. The program checks the letter, then takes it or refuses it at once. `spec/agent/mail/main/main.md#/put`
4. R running, it is in the mailbox at once. R stopped, it is stored and taken in when R starts. `spec/agent/mail/main/main.md#/When R is running or stopped`
5. A letter does not wake R. `spec/agent/mail/main/main.md#/Receiving`
6. R fires `new_mail`, and the shipped hook says a `[mail]` line to R. `spec/agent/mail/main/event.md#/new_mail`
7. R reads with `ls` and `show`. A letter shown is gone unless kept. `spec/agent/mail/main/send.md#/Gone after reading`

Ours, not the spec's: `spec/agent/mail/impl.md`

## start

What happens to letters when R starts again:

1. Letters stored while R was stopped are numbered and put in the mailbox. `spec/agent/mail/main/event.md#/Taking in letters at start`
2. One `new_mail` names them, and the letters still unread from before. `spec/agent/mail/main/event.md#/new_mail`
3. A stored letter that cannot be read is deleted, and nobody is told. `spec/agent/mail/main/main.md#/Unreadable letters are deleted`
