This file contains the details of the peer spec; each section uses the corresponding rule's heading from main.

# peer: details

← [peer](readme.md)

## Addresses

- On its own machine an agent's endpoint is its machine's root followed by `kernel/procs/<name>` for each name of the address.
- An endpoint that is not written so (a proc taken in from outside the root, a path in another tree) has no address: letters from it are not carried.
- A name is at most 64 characters and does not start with `.` or `-`. An address has at most 16 names.

## Stubs

- A stub holds what both ways of sending need: the delivery program, the storage that program uses for a stopped receiver, and the storage `mail send` uses.
- Each of the two storages has the limits of a stopped agent's mailbox. When one is full, sending to the stub fails at once.
- Removing a stub removes only the empty folders the port made. Anything else found there stays.
- A file in a stub that is not a letter is deleted when the port loads; the port's log gets one line with the reason only.

## Letters through a port

What the port on the receiving machine does with one letter of a bundle:

| Case | What the port does | The port's agent |
|---|---|---|
| The receiver is an agent the port does not show (judged before its folder is looked at) | Settled; answered with a failure letter whose reason is `this port takes no letters for that address` | Told only of a letter with `"peer_note"`, which is not answered |
| The receiver took it, or stored it while stopped | Settled | Not told |
| Nobody at that address, not an agent, a letter that fails the checks of `put` | Settled; answered with a failure letter (its title says what was not delivered or carried, and why) to its `"from"`, sent as the port, `"re"` set to its id | Not told |
| The receiver is busy or its mailbox is full | Not settled: tried again by the next `sync`; the bundle stays in the hub | Told once after a set time |
| Not sure whether it went in | Settled and never put again | Told: ask the receiver to look |
| `"from"` is not an address of another machine | Settled and dropped: there is nobody to answer | Not told |

- The failure letter goes into the stub of the sender and sails with the next bundle. It names the letter by its envelope only.
- A letter the program itself wrote carries the key `"peer_note"`. Such a letter is never answered with a failure letter, so two ports do not answer each other without end.
- A `sync` that dies part way starts again after the last letter it recorded. The one letter in between may arrive twice; both copies have the same `"id"` and `"from"`.
- A letter from the other machine is not judged by its `"reply_to"`. A letter loaded here is: a `"reply_to"` naming an agent the port does not show stops it, as such a `"from"` does. The settings file is named only to a sender on this machine.
- `"reply_to"` of a third machine is rewritten to the stub of the port for that machine. With no such port on the receiving machine, only the reply fails.

## sync

The result line is `sync <M>: received <n>, sent <n>`, followed in parentheses by what else happened. When sending is held it ends `sending held by <who> until <time>` in place of `sent <n>`.

| Case | What `sync` does | Exit code |
|---|---|---|
| The hub cannot be reached | Nothing is unloaded or loaded. Counted as a failure in a row | 1 |
| The push is refused because the hub changed | Fetch, put its commit after the hub's, push again; a set number of times | 1 when all are refused |
| Failures in a row reach a set number | The port's agent is told once, with the reason | 1 |
| A bundle cannot be read | Left in the hub; the rest is unloaded | 0 |
| An entry of the port's list has no agent, or no mailbox | Not published; the result line names it with the reason after `; not published:`, the log only when that changed | 0 |
| The settings of another port that may share the hub cannot be read | This machine's list stays as it is; the port's agent is told once | 0 |
| A `sync` died after its push and before emptying the stubs | The next `sync` finds its bundle in the hub's history and empties them | 0 |
| A `sync` died before its push | Its bundle is thrown away; the letters are still in the stubs and are loaded again | 0 |
| More letters wait than one bundle holds | The oldest are loaded; the rest sail with the next `sync` | 0 |

## sync run by a timer

The message names M, the number of letters, the time until loading, at most twenty envelopes, and these three lines, with the port's address filled in:

```
aos exec <N>/peer hold 30m [why]
aos exec <N>/peer hold [why]
aos exec <N>/peer go
```

It says that `go` sails nothing. If the say fails (the port's agent is stopped), the message is kept for a later `sync` and the ship still loads after the wait.

## hold

- `<time>` is a positive whole number with an optional unit `s`, `m`, `h`, `d`. A first word that starts with a digit and is not such a time is refused with exit code 2; it is not taken as a reason.
- The limit: a hold ends no later than the limit's length after the first hold placed since a ship last sailed with sending free. Holds placed again after a `go`, with no ship sailed in between, count from that same first hold.
- When a `sync` finds that a hold reached the limit, it releases it, mails the window as the port, and sends.
- A delay that ran out is taken away by the next `sync` without a letter.
- `AOS_AGENT_SELF` is not checked. The rule on who may replace or release a hold therefore binds only a caller that cannot change its own environment, such as a model whose shell runs nothing but this program.
- A hold on one port holds only ships to that port's machine.

## expose

- `add` refuses an endpoint that has no address (exit code 2). One with nobody there yet is taken; it is published once an agent is there.
- `ls` prints the endpoint, TAB, and `shown` or why it is not published. `rm` of an entry that is not there returns exit code 1.

## go

`go` with no hold in place prints that nothing is held and returns exit code 0. A successful `go` is mailed to the window as the port: who released, and whose hold it was.

## What the program does as the port

When the window's delivery refuses it, it is dropped and the log says so. With no window set, nothing is mailed.
