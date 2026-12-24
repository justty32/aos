This file is the main file of the attention spec, asking side: the item, the calls an agent makes to ask or tell the user something, their exit codes, and the states of an item.

# attention: main

← [attention](readme.md)

`ext`, "Calling a name not carried": see aos-spec/base/ext. Letters, `topic`, `re`, status: see aos-spec/agent/mail. `limits.json`, blocked calls, exit 5: see aos-spec/impl/std/limit. The standard, "Rejected: bad format", "Costly: note", the order, the limits: see the branch [standard.md](standard.md). The user's side and "How an answer travels": see [main-user.md](main-user.md). Below, U is the endpoint of the node that carries attention, and A is the root of the agent that asks.

## The item

An item is one thing for the user. The caller gives it as one JSON object on stdin:

| Key | Value | Meaning |
|---|---|---|
| `title` | one line, required | The conclusion, or the question |
| `text` | string | The body, conclusion first |
| `options` | list of `{"key", "text", "then"}` | What can be chosen; `then` says what choosing it leads to |
| `recommend`, `why` | strings | The key of the option the asker would choose, and the reason |
| `steps` | list of strings | What the user must do by hand, in order |
| `figures` | list of `{"type", "text"}` | Figures; the only type is `ascii` |
| `detail` | absolute path | A file with the long version; the item only names it |

Any other key, or a value of the wrong type, is rejected. An item is never changed after it is taken: attention does not merge, shorten or translate.

## ask and notify

`U attention ask --from A [--kind K] [--level L] [--by T] [--topic W]` queues one item that wants an answer. `U attention notify --from A [--level L] [--by T] [--topic W] [--replace KEY]` queues one that wants none.

- `--from` is required: the absolute root of the asker. Through a door (see [as-attention-reach.md](as-attention-reach.md)) it may be left out and is then the door's root. Answers and notices go to its mailbox. `--origin R` may name the agent on whose behalf A asks; the account charged is then R's.
- `--kind` (ask only): `decide` (pick one of 2 to 4 options; `recommend` is required), `review` (look at something), `do` (1 to 5 `steps` only the user can do), `open` (a free question, the default).
- `--level`: `high`, `normal` (default), `low`. A level is the caller's own claim; the limits bound how often `high` may be claimed.
- `--by T`: a UTC time after which the item is of no use. Past it the item expires. A notify with no `--by` expires after a number of days the standard gives.
- `--topic W`: which piece of work. Items of one topic are shown next to each other.
- `-t S` (ask only): after the item is taken, wait up to S seconds for the answer as `listen` does.
- `--replace KEY` (notify only): this note takes the place of the same sender's earlier note with the same key that the user has not seen (a progress line).

On success stdout holds `cost {...}` (what the item costs to read, as JSON), zero or more `note <name>: ...` lines, one line with the user-state, how many wait and how long an answer usually takes, and last the item's id. `ask` exits 3 (taken, not answered yet); `notify` exits 0.

The same sender sending the same title and text while the first still waits gets the first id back; nothing is queued twice.

## check and record

`U attention check ask|notify ...` takes the same words and stdin and judges only: the same exit code and the same first line as the real call would give, nothing queued, nothing counted.

`U attention record ask|notify ...` is for what was already shown to the user some other way (on the asker's own screen): it is judged and counted like a real call, but not queued. It exits 0.

## listen

`U attention listen [-t S] <id>` waits for the answer to an ask. Exit 0 with the answer on stdout; exit 3 when it is still not answered after S seconds (or a default); exit 1 when the item ended with no answer, the first line saying which way: `withdrawn`, `dropped` (followed by `: ` and the user's reason when given), `expired`, `replaced`, or `proxied` (see "An answer the butler gives" in the branch butler). Listening again later is always allowed.

## rm, get, ls

- `U attention rm <id>` withdraws an item that is still open. A waiting `listen` ends with `withdrawn`.
- `U attention get [-j] <id>` prints one item with its state. The id of a spoken message still waiting (`m<n>`) finds the open item of its round.
- `U attention ls [--from R] [--state S] [-j]` lists items: by default those still open, with `--state` those of one state or `all`.

`get` and `ls` change nothing: looking is not showing. Only `next` (the user's side) marks an item shown.

## status

`U attention status [--from R]` prints, first line, the user-state (see main-user); then how many asks and notes wait and how old the oldest ask is; then how long an answer usually takes; with `--from`, that asker's own numbers today. When parked spoken rounds have no item, one more line, after these, counts and names them. Through a door it shows that asker's numbers and who the door asks as. `U attention limit ls|status` and `U attention readings` are the calls of aos-spec/impl/std/limit.

An asker should read the first line before choosing what to ask: a user who is away answers late, so decide what can be decided and queue the rest as one item.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Done: a note taken, an answer printed, a read-only call answered |
| 1 | Ended with no answer (`listen`), no such item, or a broken standard or limit table |
| 2 | A wrong call: bad words, or an item that is not well formed (`bad format` lines, all at once) |
| 3 | Taken, not answered yet (`ask`, `listen`) |
| 5 | Over a limit: first line `over limit N (...)`; sending the same again does not help |

## The states of an item

```
queued ──next──▶ shown ──answer──▶ answered
   │               │
   │               ├──drop──▶ dropped
   ├───────────────┴──▶ expired (past --by) / withdrawn (rm)
   ├──▶ replaced (a newer note with the same --replace key)
   └──▶ proxied (the butler answered; the user may still answer)
```

A note ends when it is shown. An ask stays open, counted as waiting, until it is answered, dropped, expired or withdrawn. An answered ask may be answered again: the later words go out as a correction.

## Calling a node that does not carry it

`U attention ...` on a node that does not carry attention exits 2, first line `error: unknown call "attention ..."`. A node that is stopped answers as any stopped proc does (aos-spec/base/req).
