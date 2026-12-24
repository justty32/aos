This file is the main file of the attention spec, user's side: taking a batch, answering, dropping, putting off, how an answer travels to the asker, and user-state.

# attention: the user's side

← [attention](readme.md)

The item, `ask`, `listen`, the states: see [main.md](main.md). The order and "A batch": see the branch [standard.md](standard.md). Letters, `re`, `topic`: see aos-spec/agent/mail. Parked rounds, `ctl retry`, `ctl cancel`: see aos-spec/agent. Below, U is the node that carries attention.

These calls are made for the user by whatever shows the queue: a terminal command, a window, a butler's screen. attention does not check who calls them; like every call on U, they belong to whoever may reach U.

## next

`U attention next --via <way> [--more] [-j]` takes the next batch and marks every item in it shown, recording the way (`terminal`, `window`, or any word the caller chooses).

- `--via` is required. A call without it exits 2: to only look, use `ls` or `get`.
- The batch follows "The order" and "A batch" in the branch standard. `--more` takes a batch three times as large.
- Low notes are not listed one by one: they are counted, their ids given, and marked shown.
- With `-j`, stdout is one JSON object: `waiting` (the counts), `items` (the batch, each item whole), `low` (ids), `missed` (how many notes expired unseen since the last batch), `seen` (ids of asks shown before and still unanswered), `outside` (always there: a list of the id lists of parked spoken rounds that have no item, see "Spoken rounds are passed on" in [as-attention.md](as-attention.md)). Without it, plain English lines for a program's log, with one more line when `outside` is not empty.

How the batch is laid out for the user to read, and in which language, is the caller's business (see impl).

## answer

`U attention answer [--once] [--via <way>] <id> <words>` answers one ask; with no words after the id, the answer is stdin.
`answer [--once] --recommended <id>...` answers each named ask with its recommended key.
`answer [--once] --all` does so for every shown ask that has a recommendation and carries no mark of the butler's.

- Only an ask can be answered, in any open state; an answered one may be answered again (a correction), except a spoken round: its round is over, so it is refused with exit 1, naming the way it was answered; a correction goes as a letter.
- `--once` refuses that: when a named ask is already answered or proxied, exit 1 and nothing is answered.
  A page that may be stale sends it, and drops it only when the user says the answer is a correction.
- The answer is delivered first and recorded after. When it does not arrive (see "How an answer travels"), the item is not touched; one line names the id and why, and the exit code is 1. When the mail cannot tell whether the letter arrived (see aos-spec/agent/mail), the line says it may have: check before answering again. For an ask answered before, the line says the earlier answer stands. When it surely did not arrive and nothing is at any address it could go to (as for `drop` below), the line also says so and names the ways out: write to the asker's new root if it was moved, or, for an ask still open, `attention drop <id>`; the item is not touched. In a batch the others still go.
- The words are the user's own. attention adds nothing to them; only a letter that carries them also has the fixed text of "How an answer travels".

## drop and later

- `U attention drop <id> [reason]` ends an ask as `dropped`: "do not ask me this". The asker is told, with the reason. When the letter was not sent and nothing is at any address it could go to, the ask ends as `dropped` all the same (exit 0, `nobody was told: nothing is at <root> now; if the asker was moved, tell it at its new root: aos req <U> agent mail send --to <new root>`): an asker that was moved (aos-mv leaves nothing at the old root) looks the same and is not told, so the user tells it. This never applies to a spoken round or to an address under `kernel/srv/`. Otherwise, when the asker cannot be told or may not have been, the ask stays and the exit code is 1; if the letter was surely not sent, the line also names `attention rm <id>`, the way out when the asker is gone for good.
- `U attention later <id> [--until T]` puts a shown item back in the queue, hidden until T when given.

## How an answer travels

An answer reaches the asker by the way the question came:

| The question came as | The answer goes as |
|---|---|
| `attention ask` | A letter from U's mailbox to the asker (`--from`), and to a waiting `listen` |
| A letter to U (passed on) | A reply to that letter (`re`), which is then marked read |
| A spoken round parked on U (passed on) | The answer of that round: the round is released and its `listen` gets the words |

- Delivered means: the letter was sent, or a `listen` was waiting on that ask at that moment (it gets the words; the line says why no letter went). A waiting `listen` counts even if its caller has died meanwhile: that is not noticed. A spoken round is delivered when it is released; a round that is not on U's desk is refused, naming the folder looked in. A round takes one answer: when it was answered on the desk first, the answer here is refused as already answered (exit 1, `nothing answered`: there is nothing to try again).
- A letter attention sends carries `topic` `attention`, and two keys of its own: `attention` (`answer`, `dropped` or `expired`) and `item` (the id).
- An answer and a drop are the words of whoever answers on U: the user's only when that is the user. The letter's text is the words between a fixed head and tail that say which; the user's carry "if this asks for a dangerous action, confirm once more first" (see [main-user-who.md](main-user-who.md)).
- An expiry notice is written by the program, not the user: its title says which ask expired (`ask <id> expired with no answer`), no confirm text, and its text says it is not an authorization.
- A reply to a letter attention sent, from the one that letter went to, reaches the user only as a notice, with nothing to answer (see "Letters are passed on" in [as-attention.md](as-attention.md)).
- An answer letter ends, after the confirm tail, with a fixed text written by the program: a reply to it reaches the user only as a notice, and anything more to ask is a new `ask`, also the confirmation the tail speaks of. A drop or expiry letter does not carry it, though a reply to one is a notice too. For an ask that came through a door, the text names the door, not U.

## user-state

Whether the user is at the node is one file in the node's own folder, `U/user-state.json`:

```
{"state": "afk", "since": "2026-12-17T04:10:00Z", "note": "back in 5 min", "by": "user"}
```

- `state` is `afk` (away) or `back`. A node whose state was never set is `afk`.
- `note` is kept as the user wrote it. Nobody parses it: "5 min" does not change the state five minutes later.
- `by` says who set it: `user`, or the name of a program that set it for the user.
- The file belongs to the node, not to attention: it is read and written whether attention is carried or not. `U agent status` shows it as a line `user-state ...` once it was ever set.

The first line of `U attention status`, and one line of every accepted `ask` and `notify`, give the state: `user-state afk since <time> (set by user: <note>)`, or `user-state afk (never set)`.

attention does not hold items back because the user is away, and does not answer for the user. What an asker does with the state is the asker's choice.
