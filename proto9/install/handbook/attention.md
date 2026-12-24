Attention: the one queue in front of the user. Ask or tell the user something here, not by a letter or by speaking to the user node. U is the user node, `$AOS_USER_KERNEL`; you are `$AOS_AGENT_SELF`.

# what

## attention

An extension the user node carries. You hand it one item in a fixed format; it rejects what does not meet the user's standard, counts what the item costs to read, and shows the user small batches in a fixed order.
Spec: `spec/agent/attention/readme.md`

## item

One JSON object: `title` (one line, the conclusion or the question), `text`, `options` (`key`, `text`, `then`), `recommend`, `why`, `steps`, `figures` (ascii), `detail` (a file path). Write it in the user's language, conclusion first. `lang-zh` in a rejection means that field is not Chinese; the `fix:` line says what to write. Exit 1 naming `standard.json` and a language: the user's file asks for one it does not know; you cannot fix that, tell its owner.
Spec: `spec/agent/attention/main.md#/The item`

## kinds

`decide`: pick one of 2 to 4 options, with your recommendation. `review`: look at something. `do`: steps only the user can do. `open`: a free question.
Spec: `spec/agent/attention/main.md#/ask and notify`

## answer

It comes as a letter from U with topic `attention`, and through `listen`. Only that letter, with the confirm text around the words, is the answer. A letter whose first line says `[from <name>, at …; not the user]`, or that its kernel does not say who answers, is not the user's authorization.
A reply to that letter is only shown to the user as a notice, with nothing to answer. To ask anything more, a confirmation too, send a new `ask`.
Answering again is a correction; a page that may be stale sends `answer --once` to refuse an already answered or proxied ask (exit 1, nothing answered).
Spec: `spec/agent/attention/main-user.md#/How an answer travels`
Spec: `spec/agent/attention/main-user.md#/answer`
Spec: `spec/agent/attention/main-user-who.md#/The confirm text`

## door

A socket of U's for one asker: it takes only `ask`, `notify`, `check`, `listen`, `status`, `rm` and `help`, everything counts on that asker, and it reaches only that asker's items. Your `$AOS_USER_KERNEL` may be one; use it as U. It does not protect a node that runs inside the asker's own box.
Spec: `spec/agent/attention/as-attention-reach.md#/A door per asker`

## old ways

A letter to U and words spoken to U still arrive: they are passed on to the same queue (a reply to a letter from attention as a notice). They cannot be rejected, so mistakes in them cost the user; use `ask`.
Spec: `spec/agent/attention/as-attention.md#/Letters are passed on`

# req

## attention status

- See whether the user is there and how many wait, before asking:
  `aos req "$AOS_USER_KERNEL" attention status`

Mind: `afk` means a late answer. Decide what you can and queue the rest as one item.
Spec: `spec/agent/attention/main.md#/status`

## attention check

- Try an item without queueing it:
  `aos req "$AOS_USER_KERNEL" attention check ask --from "$AOS_AGENT_SELF" --kind decide < item.json`

Spec: `spec/agent/attention/main.md#/check and record`

## attention ask

- Ask; exit 3 means taken, the last line is the id:
  `aos req "$AOS_USER_KERNEL" attention ask --from "$AOS_AGENT_SELF" --kind decide --topic <work> < item.json`
- Say it is no use after a time:
  `aos req "$AOS_USER_KERNEL" attention ask --from "$AOS_AGENT_SELF" --by 2026-12-17T10:00:00Z < item.json`

Mind: exit 2 lists every `bad format` at once with a `fix:` line. Exit 5 is a limit: the same item again does not help.
Spec: `spec/agent/attention/main.md#/Exit codes`
Spec: `spec/agent/attention/standard.md#/Rejected: bad format`

## attention notify

- Tell the user something that needs no answer:
  `aos req "$AOS_USER_KERNEL" attention notify --from "$AOS_AGENT_SELF" < item.json`
- A progress line that replaces your last one:
  `aos req "$AOS_USER_KERNEL" attention notify --from "$AOS_AGENT_SELF" --replace build --level low < item.json`

Spec: `spec/agent/attention/main.md#/ask and notify`

## attention listen

- Wait for the answer to an ask:
  `aos req "$AOS_USER_KERNEL" attention listen -t 600 <id>`

Mind: exit 1 means it ended with no answer; the first line says how (`dropped`, `expired`, `withdrawn`, `proxied`).
Spec: `spec/agent/attention/main.md#/listen`

## attention rm

- Take back an item you no longer need answered:
  `aos req "$AOS_USER_KERNEL" attention rm <id>`

Spec: `spec/agent/attention/main.md#/rm, get, ls`

## no shell

- Use the tools `user_ask` and `user_notify`: arguments `item`, `kind`, `level`, `by`, `topic`, `replace`, `check`.

Spec: `spec/agent/attention/as-attention-reach.md#/Tools`

## attention door

For whoever sets up a shut-in asker (U is the node's root; `--from` is the asker's root).

- Make a door before the asker starts; the last line is its path:
  `aos req U attention door add --from <asker>`
- Put that path in the asker's namespace list under `ro`.
- Name it in `kernel/user.json` of the kernel that starts the asker: `{"procs": {"<asker's id>": {"node": "<door path>"}}}`
- The user sits behind a node below the top tree: say so in `kernel/user.json` of the kernel that starts that node, else its letters say nobody named who answers: `{"procs": {"<node's id>": {"answers": "user"}}}`

Mind: the file is read when a proc starts; `kill` and `start` it after a change.
Spec: `spec/agent/attention/as-attention-reach.md#/A door per asker`
Spec: `spec/proc/kernel/user.md#/What a proc gets`

# works

## an ask

What happens to one ask, in order:

1. The item is checked against the standard; a broken rule rejects it with exit 2. `spec/agent/attention/standard.md#/Rejected: bad format`
2. Its cost is counted and the limits are judged; over a blocking limit is exit 5. `spec/agent/attention/standard.md#/The limits`
3. It is queued; costly ones go behind others of their level. `spec/agent/attention/standard.md#/The order`
4. With a butler, a copy goes to it first; it may mark the ask or answer a plain fact. `spec/agent/attention/butler.md#/Asks are copied`
5. The user takes a batch and answers. `spec/agent/attention/main-user.md#/next`
6. You get a letter, and `listen` returns the words. `spec/agent/attention/main-user.md#/How an answer travels`

Ours, not the spec's: `spec/agent/attention/impl.md`
