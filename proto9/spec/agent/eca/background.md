This file is the "background work after the answer" branch of the eca spec: a CLI off screen may stay for its background work after the round is answered, how the next round reaches it, and what ends it.

# eca: background work after the answer

← [eca](readme.md)

The CLI adapter, "Same conversation", "Joining a running turn", and "Three things left alone": see [main.md](main.md). open, close, and `--wait`: see [main-screen.md](main-screen.md). "When eca is stopped": see [as-eca.md](as-eca.md). The llm time limit: see [timeout.md](timeout.md). status, history, a round, `ctl cancel`, `ctl retry`, and a failed llm call: see aos-spec/agent. Below, X is the endpoint of an eca.

## A CLI that stays

A round off screen is answered when the CLI has answered every message passed to it and runs no turn. Background work the CLI started (a command, a subagent, a watch) does not hold the answer back. While such work runs, the CLI stays, and its work goes on.

- The round is over: the agent is `idle`, and the next message starts a round.
- `X agent status` says after its first line that a CLI stays, since when, and what runs.
- A slot of the eca kernel is held until that CLI ends, as by any CLI (see "How long a slot is held" in aos-spec/agent/eca/kernel).
- When no background work is left, the CLI ends.
- Which CLIs can stay is up to the implementation. Any other CLI replies when it is done.

## The next round goes into it

While a CLI stays, a round's call starts no other CLI. The adapter passes the round's messages to the one that stays, and its answer to them is the reply. "Joining a running turn" holds in that call as in any.

## What cannot go in ends it

Some calls need a CLI started anew. Then the CLI that stays is ended first, with all its background work, one line in `X/log` says so and why, and the call runs as if none had stayed. These are:

- a round whose prompt starts with `/`, and a round with images;
- every round of an agent that starts a new conversation every round (see [restart.md](restart.md));
- a round after a change that holds from the next model call on: the llm line, the system text, the guard, the working folder, or the settings the adapter gives the CLI;
- a call that finds the CLI ending already: it waits a short while for that end first.

Two CLIs never work on one conversation at once. This holds for a screen too: when it went some other way than `X eca close` and its CLI is still ending, the next CLI (of a round, or of `X eca open`) starts only after it has ended. It gets a bounded time, then it is ended; one line in `X/log` says how long it took.

## Its own turns

When background work ends or reports, the CLI may take a turn with no call running. That turn belongs to the CLI, not the agent, like a person's turn in the screen: it is not a round, and it changes neither the first line of status nor who is answered.

- What it says is kept: one entry at the end of history (role `assistant`), one line in `X/log` cut to a bounded length, and the event `background_done`. The event JSON has `"text"`, the words, and `"at"`, when they came. It only notifies (see "Emitted events only notify" in aos-spec/agent).
- Nobody is told by itself, not even who asked for the work: hook the event, or have the model send a letter.
- A turn that fails or says nothing adds no entry and no event.
- Words said while the agent was stopping are added when it starts again.
- Its usage goes to the usage record with `kind` `own` (see [ledger.md](ledger.md)), not into `X agent tokens`.
- A round that starts during such a turn goes in as above and gets its own answer.

## What ends it

Ending a CLI that stays ends everything running in it. The conversation is kept.

- `X eca close` ends it, also with no screen open.
- `ctl cancel` or the llm time limit on a round that went into it ends it with that round. With no round running, `ctl cancel` leaves it alone.
- It ends with the agent, as an open screen does. One left behind by an agent that was killed is ended too, at the latest when the agent starts again.
- One llm time limit after its last reply, it is ended. Its own turns do not extend that. One line in `X/log` says so.

## Refused while it stays

`X eca open`, `X agent clear`, and `X agent compact` refuse: a non-zero exit code, with one English sentence on stdout saying since when a CLI stays, what runs in it, and to run `X eca close` first. Nothing changes; for compact this is not "compact fails" (see aos-spec/agent/compact). `X eca open --wait` waits for it too, within the same deadline. A person's `open -a` that gives way ends it instead (see [yield.md](yield.md)).
