This file is the "as-attention" branch of the attention spec: which node carries attention, where its things are, how letters and spoken rounds are passed on to it, and stop and start.

# attention: as-attention

← [attention](readme.md)

`ext`, the list, "Remove now: rm", "The list is a record": see aos-spec/base/ext. "What X's level can add and remove": see aos-spec/agent. Notify hooks, `new_mail`, `parked`: see aos-spec/agent (hook) and aos-spec/agent/mail. Parking: see aos-spec/agent (park). Tools: see aos-spec/agent. The calls: see [main.md](main.md) and [main-user.md](main-user.md). Finding the node, doors and the tools: see [as-attention-reach.md](as-attention-reach.md). Below, X is the endpoint of the agent that carries attention.

## Which node carries it

attention is carried at level X: `X ext add attention`, `X ext rm attention`, or named in the source folder's top-level list. It is meant for the one node the user sits behind, whose llm is the user (a human agent). Nobody checks that: an agent with a model as its llm may carry it, and then queues what is meant for whoever reads its queue.

One-shot agents cannot carry it (they have no endpoint).

## Where its things are

- Requests: at X, words starting with `attention`; and at `X/attention/.sock`, the same calls without that first word. Both exist only while it is carried. `X/attention` is X's attention aspect folder (see "Two spellings of one call" in aos-spec/base/ext); there is no `X/attention/.exec`.
- `X/attention/`: its own folder: the items, the ledger, the node's own standard and limit table when it has them (see the branch standard). The folder stays when attention is taken off and is read again when it is put back.
- `X/attention/doors.json` and `X/attention/door/<name>/.sock`: one socket per asker (see "A door per asker").
- `X/user-state.json` is the node's, not attention's (see "user-state" in main-user).

## Letters are passed on

While attention is carried, a notify hook `mail_to_user` is on `new_mail`. Every letter that arrives in X's mailbox becomes one item, so a letter does not get around the queue:

By default every start and `ext add` puts `mail_to_user` and `talk_to_user` (below) on again, so a replaced or removed one comes back and a letter does not get around the queue. With `"hooks": "keep"` in `X/attention/conf.json` the hooks of these two names stay as the agent's hook list has them, and `ext add` puts on only one that is not there; who sets `keep` takes that guarantee on. Any other value counts as `set` and gets one log line.

Every letter that arrives becomes an ask of kind `open`, except a reply to a letter attention sent: its `re` names that letter, and it comes from the one that letter went to. Such a reply becomes a notice: a `notify` of level `normal`, which the user sees and does not answer. Nothing in the title or the text is read, so a question in such a reply is shown as a notice too. A sender who wants an answer calls `attention ask` (or the `user_ask` tool), also to ask further about an answer; to only tell the user something, `attention notify` (or `user_notify`).

- Passing a letter on does not change, move or mark it read. The item names its number, so the user can read the original in the mailbox.
- A letter is never rejected: the sender did not call attention and cannot be answered with exit 2. What breaks the standard is marked on the item instead. A letter not in the user's language is shown as one line (who, which letter), never as its text.
- The item counts on the sender's account like one sent with `ask`, or with `notify` for a notice.
- Answering the item replies to the letter and marks it read (see "How an answer travels" in main-user). The letter behind a notice is marked read when the notice is shown; one that expires unseen leaves its letter unread.
- Letters already in the mailbox when attention is put on stay as they are: only letters arriving after that are passed on.

## Spoken rounds are passed on

While attention is carried, a notify hook `talk_to_user` is on `parked`. When somebody speaks to the user node directly (`X agent ask`) and the round is parked waiting for the human, the round becomes one ask of kind `open`, from the speaker. Answering the item answers the round and releases it; dropping the item cancels every message of the round still waiting and takes it off the desk (a refusal leaves the item). Nothing is blocked: the speaker's call goes through as before.

A round answered on the desk directly ends its item as answered; a round cancelled on the desk or with `agent ctl cancel` ends its item as `dropped`. An item does not end while its round has no outcome yet, whether it is parked, put back by retry or running. When the round of an answered item is found parked (the node ended before it ran with the answer), the stored answer is delivered once more; if that fails, or it is found parked again, the item goes back in the queue. A `parked` event for a round that already has its item changes nothing.

The hook hands the event to `X attention forward talk`, which any caller of `X` can send too. Message ids name files on the human desk, so an event that is not an object, or whose `ids` are not a list of ids the desk takes (`human-llm` in aos-spec/llm/impl), is exit code 2 with one line; nothing is read and no item is made.

**Import, once.** After `ext add attention`, and on a node that carried attention before it kept this record, the rounds already parked and on the desk are brought in once, after the agent is up.

**One round, one item.** The event and the import follow the same rules. A round with exactly the messages of one seen before is skipped. A round whose messages all belong to open or answered items adds nothing. A round that shares a message with an open item and has a new one extends that item, which is queued again. Any other round is a new item. A stored answer is delivered again only to a round with no message the item did not have.

**Outside the queue.** A parked round with a message in no open or answered item has nothing to answer here: a hook that failed, an item withdrawn with `attention rm`, a round of an llm that keeps no desk here. `next` and `status` name such rounds. Letters already in the mailbox are not counted.

## When it is taken off

`X ext rm attention` removes the two hooks, `X/attention/.sock` and the doors' sockets (their folders stay), and ends every waiting `listen`. From then on `X attention ...` exits 2 with `unknown call`, letters arrive in the mailbox as before attention existed, and spoken rounds park as before. Nothing in `X/attention/` is deleted; `ext add` brings the queue back as it was.

## A door per asker

A socket of the node for one asker, which takes only the asking calls: see "A door per asker" in [as-attention-reach.md](as-attention-reach.md), with "Finding the user node" and "Tools".

## Stop and start

Everything attention knows is in `X/attention/` and is written when it changes. After the node stops and starts, by itself or with the whole tree, the queue, the ids, what was shown and by which way, and the ledger are as they were; no item appears twice. A `listen` cut off by the stop is made again by its caller.

A node that lost its messages (`agent/save.json` removed, or put back from an older copy) numbers messages and letters from the start again. When attention starts, it forgets the numbers the node has not given out, so no old answer goes to a new question. An answer to an item whose letter is gone goes as a letter of its own to the sender; an open item whose round is gone ends as `dropped`.

While the node is stopped, `X attention ...` answers as any stopped proc does (aos-spec/base/req), and letters wait in the mail door as usual; they are passed on when it starts.
