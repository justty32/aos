This file is the entry of the peer spec: a port, a folder that stands for another machine, through which letters go between the trees of two machines.

# peer: the peer spec

← [other](../readme.md)

Each machine runs its own tree under its own root. A port is a folder on one machine that stands for one other machine. Under the port, every agent the other machine shows has a stub: a folder that takes letters for it. An agent here sends a letter to a stub with the usual `mail send`. The port's program then carries it: it loads the waiting letters into a bundle, puts the bundle in a hub both machines reach, and the port on the other machine unloads it into the mailboxes there. Answers come back the same way.

Only letters cross. Requests, say and ask, and files do not. The two machines need not be on at the same time: a bundle waits in the hub.

The port is an agent, so it has a mailbox, timers, and a model. Loading and unloading are done by a program attached to the port, never by the model. The model is told before a ship sails and may hold the ship; it sees envelopes only.

Read this if you send letters to another machine, set up a port, or build one.

## Why

Trees on different machines cannot reach each other: a request needs the other side's socket, and a letter needs the receiver's folder. A port gives every agent another machine shows a folder on this machine, so `mail send` works unchanged, and moves what lands there through a store that needs no open connection between the machines.

## Contents

| Group | Name | What it is |
|---|---|---|
| Main | [main.md](main.md) | Port, addresses, stubs, sending; the attached program (`sync`, `ls`, `status`, `hold`, `go`, `expose`); what the port does as an agent and what its model may do; authority |
| Details | [main-detail.md](main-detail.md) | Edge cases of rules in main: addresses that cannot be rewritten, what `sync` does on each failure, the notice, the limit of a hold, exit codes |
| Branch | [wire.md](wire.md) | The hub: its layout, a bundle, a machine's list, the version, who writes and deletes what |
| Implementation | [impl.md](impl.md) | Not required by the spec: git as the hub, the schedule, where the program and its files are, the settings and their numbers |
| Declaration | [decl.json](decl.json) | Read-only requires for the attached program `N/peer` with no hub: `help`, unknown word, `ls`, `status`, `hold` with a bad time, `go` with nothing held |

Runnable files: none. The program that follows this spec is `proto9/tool/peer`.
