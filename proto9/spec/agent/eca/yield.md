This file is the "giving way to a person" branch of the eca spec: a person who opens the screen on the terminal does not wait for the running round; it is stopped, kept, and run again later.

# eca: giving way to a person

← [eca](readme.md)

`open`, `--wait`, "The screen's slot", and "When the screen is gone": see [main-screen.md](main-screen.md). A CLI that stays: see [background.md](background.md). Putting into the screen: see [eca-a2a](eca-a2a/readme.md). ask, listen, `ctl retry`, `ctl cancel`, and "Reminder when sent again": see aos-spec/agent. Below, X is the endpoint of an eca. A yielded round is a round that gave way; the hold is the time during which X starts no round.

## When open gives way

A person's `aos call X eca open -a` on a terminal, without `--wait`, does not refuse because a round is running, a model call runs outside the screen, or a CLI stays: what runs gives way, and the screen opens.

- `X eca open` asked as a request refuses as in "No open while running outside the screen": an agent does not cut another's round. `--wait` cuts nothing.
- With the screen open already, `open -a` only attaches.
- Which CLIs can give way is up to the implementation. With any other, open refuses.

## Nothing is cut unless the screen can open

Before anything is stopped, open has made every check it refuses by and has the screen's slot: a free one, or the one the stopped call's CLI holds, judged anew as a screen's. A refusal changes nothing. From then no new model call starts.

- A call that does not end in time: open refuses, and the round is kept all the same.
- The screen then does not open: the yielded round runs again at once.

## The yielded round is kept

A running round, also one between two model calls, is stopped and kept: neither cancelled nor failed. Its messages stay, no `llm_failed` is sent, and `listen` keeps waiting.

- `ask` without `-k` ends with exit code 3; stdout says why and that the round runs again by itself, and the last line is the message's id. `ask -k` waits on.
- A complete answer that came first counts: the round is answered.
- A compact's call for a summary is stopped too, and the compact fails.
- A CLI that stays is ended with its background work, and open's reply names that work.
- `ctl cancel` drops a yielded round as any stopped round.
- It is kept over a restart, and runs at once when no screen is open. The messages that waited behind it run by themselves after it.

## The hold

While the hold lasts X starts no round: the yielded round, the messages that were waiting, and those that come later all wait. There is a hold only when something waits: an idle agent's screen opens with none.

## When the hold ends

- The screen is gone (see "When the screen is gone").
- It was quiet: no turn ran in the screen and nothing was typed there, for the quiet time. The implementation sets its default; each eca may set its own, or never. A change counts at once, also for a hold that is on. A setting that cannot be read leaves the default.
- The CLI in the screen took in the yielded round's words, all put in by an earlier try (see "The round goes on when the CLI takes its words in" in aos-spec/agent/eca/eca-a2a/interrupt).
- `X agent ctl retry` asked for the yielded round, or, with no id, for whatever waits: the hold ends once no turn runs in the screen. If nothing can be put into this screen, retry fails (1), says why, and the hold stays.

## The yielded round goes first

When the hold ends, the yielded round runs first and alone, taking no other message with it; then what waited.

- With the screen still open it is put into the screen, if X carries eca-a2a. Otherwise, or if it cannot be put in, it is held until the screen is gone or the CLI takes the words in after all.
- If a person stops its turn there (for example with Escape), it is not dropped: it is held again, and only leaving the screen or `ctl retry` starts it.
- When a call was cut, one line of English reminder goes before the round's first message: what was asked may have been partly or wholly done. It is added only to what is sent, not to history, until the round is answered or cancelled. A first message that starts with `/` gets none, so that it stays a command.

## What giving way loses

The stopped CLI's half-written words, a command it had half run, and its subagents and background work are gone. The conversation is kept up to where the CLI had written it.

## What is shown

- `X agent status` has a line starting `yielded:` while the hold lasts.
- open's reply and the screen's status line say in one line how many rounds were cut, after how long, how many messages wait, and what lets them in.
