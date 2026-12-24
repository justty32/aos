This file is the spec for attention, an extension at an agent's top level: one queue in front of the user for everything agents want the user to read or answer.

# attention: attention spec

← [agent](../readme.md)

A user reads slowly and answers one thing at a time; agents ask whenever they like. attention is the layer between them, carried at level X by the agent the user sits behind (the user node, U below). Agents call `U attention ask` and `U attention notify` with an item in a fixed format. attention rejects an item that does not meet the user's standard, counts what it costs to read, queues the rest in a fixed order, and hands them to the user in small batches. The answer goes back to the asker as a letter and through `listen`.

attention never asks a model, never rewrites anybody's words, and never answers for the user. Letters and spoken rounds that reach the user node the old ways are passed on to the same queue, so nothing gets around it and nothing is lost when it is taken off.

Main covers the calls of the asking side and of the user's side. The branches cover as-attention (carrying it, what is passed on, doors, tools), the standard and the limits, and the butler.

Read this to ask the user something from an agent, or to build what shows the queue to the user.

## Why

Before attention, every agent wrote to the user in its own way and at its own time. The user's attention is the scarcest thing in the tree, and nothing measured it. One queue makes it a cost like tokens: every item has a size, every asker an account, and the user sees a short batch in an order that does not depend on who shouted last.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | The asking side: the item, `ask`, `notify`, `check`, `record`, `listen`, `rm`, `get`, `ls`, `status`, exit codes, the states of an item |
| Main | [main-user.md](main-user.md) | The user's side: `next`, `answer`, `drop`, `later`, how an answer travels, user-state |
| Branch | [as-attention.md](as-attention.md) | as-attention: which node carries it, where its things are, letters and spoken rounds are passed on, stop and start |
| Details | [main-user-who.md](main-user-who.md) | Who answers on the node, the confirm text of each case, `confirm` |
| Details | [as-attention-reach.md](as-attention-reach.md) | Finding the user node, a door per asker, the two tools |
| Branch | [standard.md](standard.md) | The standard: what is rejected, what is noted as costly, the language rule, the order, a batch, the limits |
| Branch | [butler.md](butler.md) | With a butler: letters wait for its note, asks are copied to it, an answer it gives for the user |
| Declaration | [decl/](decl/main.json) | Read-only requires of a node that carries attention, one file a page (main, main-user, standard, as-attention): the extension is listed and `status` answers, the first line of `status` and the user-state file, what `check` answers (exit codes, first line, the `bad format` lines and one `fix:`) with nothing queued or counted, wrong calls exit 2, `ls`/`get`/`status` agree, the two sockets, the two hooks; `_note`, or the header comment of a check, names the heading of each |
| Test | [test/](test/main.json) | Checks run with `--test` on a node that carries attention, one file per page (`main`, `main-user`, `as-attention`, `standard`) plus the shared `check.sh` |
| Implementation | [impl.md](impl.md) | Not required by the spec: the files in `X/attention/`, the shipped standard and limits, what the user sees, the sweep, `me` |

Runnable files: the scripts of `test/` (run only with `--test`). The implementation is outside this folder: `proto9/lib/agent/attention`.
