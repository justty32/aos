This file is the "stopping the turn" branch of the eca-a2a extension: the CLI's turn in the screen when the round that put messages in is cancelled or times out, and when a person stops it; what a round finds of an earlier try, and when a round that stopped waiting goes on; a turn the CLI's own error ends; and a round that came before the CLI had started.

# eca-a2a: stopping the turn

← [eca-a2a](readme.md)

"ctl cancel", "Cancelled messages", `cancelled`, "When the limit is hit", and a failed llm call: see aos-spec/agent. The screen and the CLI adapter: see aos-spec/agent/eca. Putting into the screen, "Delivered", and "Getting the answer": see main. The event file: see the branch [events.md](events.md). `eca_stop`: see aos-spec/agent/eca/claude/hook. Below, X is the endpoint of an eca carrying eca-a2a.

## Not put in twice

What is in the CLI's inbox cannot be taken back. So when a round stops waiting (delivery failed per "Delivered", the time limit, or the agent was killed) while the screen stays open, its messages count as put in until the agent has their answer. A later round with the same messages, also after the agent starts again, does not put them in again. It puts in only its others, and for these:

- Not taken in yet: it waits for them as in "Delivered", with T counted anew.
- Taken in, their turn still running: it waits for the answer.
- Answered meanwhile: that answer is theirs; with nothing else to wait for, the round is answered at once.
- Their turn was stopped by a person meanwhile: they give no answer. When none of the round's messages has one, the round is dropped per "A person stops the turn".
- Their turn ended without an answer (the CLI's own error), or the agent stopped it at the time limit: they are put in again.

Once the screen is gone, only what is answered still counts: the next CLI has its own inbox, but the work of an answered message is done.

- A message whose turn ended with an answer keeps it, also after the screen is closed or opened again. The round takes that answer and does not send the message to any CLI again.
- If only some of the round's messages have their answer, only the others go to the model. The round's answer is the earlier ones and the new one, in order.
- A message whose turn a person stopped counts as above: it is not sent again.
- The others are sent again.

## The round goes on when the CLI takes its words in

A round that stopped waiting goes on by itself, as with `X agent ctl retry`, once the CLI has taken in all of its messages that were put in: it waits for their answer, or takes the one already there.

- This holds whatever made it stop waiting: delivery failed, the time limit, or the agent was killed (then from its next start).
- It goes on once: if it stops again without anything new from the CLI, it waits as any stopped round does.
- If the CLI's own error ended the turn of one of the messages, the round does not go on by itself (see "The CLI ends the turn with an error").
- While a round waits for this, its reason (status, `ask`) says that it goes on by itself, also when the time limit stopped it.
- A paused agent takes the answer after `ctl resume`. A round dropped by `ctl cancel` does not come back.
- A round that gave way to a person and could not be put in goes on the same way, if all of its messages were put in: its hold ends (see "When the hold ends" in aos-spec/agent/eca).
- If the screen is gone by then, "When the screen is gone" in aos-spec/agent/eca holds, also for a round that stopped for the time limit or because the agent was killed, when all that was put in is answered.

How soon the agent sees it is up to the implementation.

## The CLI ends the turn with an error

When the CLI's own error (the API failed, a usage limit) ends the very turn that took in a message of the round, the round ends at once as a failed llm call, without waiting for its other messages.

- The reason (status, `ask`) gives the CLI's own reason on one line. A usage limit is called a usage limit, with the time it resets when the CLI says it.
- Nothing is put in again by itself, also not when the screen is gone: the CLI may have done part of the work. The next message or `ctl retry` sends the messages again.
- A round that had already stopped waiting does not go on; its reason becomes this one.

## The CLI has not started yet

A round may stop only because the CLI has told no inbox yet: it stands on a question of its start, such as whether to trust the folder. Nothing of it was put in then. Once the CLI has started and told its inbox, the round runs again by itself, once, as with `X agent ctl retry`. The reason of that round (status, `ask`) says so. A round stopped for any other reason does not run again for this.

## A cancelled round stops its turn

When a round whose messages were put into the screen is cancelled (`X agent ctl cancel`, also one that had stopped waiting) or hits its time limit, the agent stops the CLI's turn that took them in, so the CLI does not go on with work the agent has dropped:

- Only when the CLI took the messages in (their receipt was seen), no turn end and no other message's receipt came after that, the screen is open, and the CLI is running a turn that a person did not start. When a message that is not dropped was taken into the same turn, let it run. Else send the CLI one stop key (Claude Code: one Escape). Never two (a second one may clear what a person typed or open another menu), and never end the CLI.
- When the messages were taken into a turn a person started, send nothing: a person's turn goes on. One English line in X's log says that the words may still be acted on. A cancelled round gets no answer that comes later; one that hit its time limit goes on by itself when that turn has ended. A turn the round's messages started is stopped, also when a person looks on.
- If the CLI has not taken the messages in yet (they are queued behind another turn, a person's, or not yet picked up), send nothing: the key would not stop their turn, only another one if any. The CLI may still answer them later; one English line in X's log says so.
- When the agent is stopping, send nothing: the screen closes with it (see "When eca is stopped" in aos-spec/agent/eca).
- Either way the round no longer waits. The rest follows "ctl cancel" and "When the limit is hit" as for any round: a timed-out round goes again with the reminder; what of it is put in then: see "Not put in twice".

## A person stops the turn

If a person stops, in the screen, the turn that took a waiting round's messages in (for example with Escape) before the round was answered, the round ends at once and is dropped exactly as `ctl cancel` drops the round in progress: everything it wrote to history goes, its messages included, as if it never happened; its messages are cancelled (see "Cancelled messages"), `cancelled` is sent, and nothing of it is sent again. Stopped rounds waiting for the next one are left as they are. The agent sends no stop key for it. One English line in X's log says the round was dropped because its turn was stopped in the screen.

A round that gave way to the person and was put in again is the exception: it is not dropped but held again (see "Giving way to a person" in aos-spec/agent/eca).

A stopped turn counts as the round's only when it is the turn that took the round's messages in (the CLI's id of that turn). A person's turn stopped while the round's messages wait queued behind it is not, even when theirs start right before; the round goes on and is answered. If the round's messages were already answered and a later turn (a person's) is stopped, the round keeps its answer.

If a round put several messages in and only the turn of the first is stopped, the others, still queued in the CLI, start a new turn there and the CLI may still answer them.

## The turn's end

A turn stopped this way has no turn end of its own: the CLI's stop is seen as the `interrupt` line (see the branch [events.md](events.md)). The busy mark is taken off at it, and `eca_stop` sent, only when the mark is that turn's: a message queued in the CLI may start the next turn, and mark it, just before.
