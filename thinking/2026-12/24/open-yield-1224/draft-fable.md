Stage 1 of the design line open-yield-1224: the independent draft of fable (written without seeing the others).

# open-yield-1224, stage 1, fable

Basis: the two fact sheets only; no source opened, nothing run. "(nv)" = not verified there.

## Bins
Bin 1, parts must agree:
- 1a. The rerun mark is a piece of the reason text; a later failure overwrites it. Yield gets its own field in the group record (`where: yielded`, beside `cut`), kept when a new message joins the group.
- 1b. A person's Escape on a put-in turn drops the round for good. For a round with the yield field, Escape puts it back to held.
- 1c. The watchdog calls every `waiting:` round stalled. A yielded round is reported only when its screen is gone and it still waits.
- 1d. mail_gate counts an idle open screen as free. A held screen is not free.
- 1e. Plain `ask` on a cut round ends with exit 3 and the id, as for every stopped round.

Bin 2, mechanism:
- 2a. Who cuts. Default: `open -a` from a terminal cuts; a bare `eca open` does not. Chooser: `--yield` or `--wait [S]` on the request. Seen in: help of `eca open`, its reply, the event `yielded`. Test: a bare `eca open --yield` cuts; `open -a --wait` does not.
- 2b. A call that only waits for a slot. Default: nothing is cut; the open takes the round's place in K's line. Chooser: K's existing limit by `how` (an allowance for `screen`). Seen in: the open reply, which names the holders. Test: with such an allowance the open is immediate.

Bin 3, named constants: YIELD_GRACE = 5 s; ATTACH_GRACE = 30 s. No per-agent off switch.

## Q1
(e), with the stop of (b), plus what (e) lacks: a hold while he is attached. (a) loses the round. (c) replaces the reply, usage, failure and background paths and leaves codex, pi and agy out. (d) fails at noon: the wait returns whenever a lead is busy.
Strongest argument against: a cut turn is not atomic. A shell command may be half done or a letter already sent, and the rerun's only guard is one line of text and the model's judgement. The work of CLI subagents is thrown away.

## Q2
Rule: after an open with `--yield`, the agent puts nothing into the screen while a person is attached. "Attached" means the tmux session has a client; the relay's client counts (nv).
(i) The cut round is held: kept in save.json with the yield field and `cut`.
(ii), (iii) Queued and new messages take today's "blocked" path of codex and pi and join the held group. `ask -k` and `listen` wait. Plain `ask`: 1e.
The hold ends when he detaches (the group goes into the idle screen by eca-a2a as today; without eca-a2a it waits for the screen to go), when the screen is gone (rerun off screen at once), or when nobody attaches within ATTACH_GRACE.
He sees the resumed conversation, ending in the half turn. The tmux status line and the reply of `eca open` say: "gave way: round from A, B cut after N s; 7 messages wait; they run when you leave".
He types plain words to the CLI, such as "go on with what was cut". The CLI holds the half turn and continues. That is his own turn; the round stays held.
Not twice: the rerun starts with "(a person opened the screen N s into this and may have gone on with it there; check what is already done before doing it again)". The conversation then holds the finished work, so the rerun only answers the askers. This guard is soft. The hard form is a request `eca go`: it puts the held group into the screen as the round itself, so the answer there is the askers' answer and nothing reruns. It needs 1b first.

## Q3
1. Every check of open that can fail runs before the cut. The `screen_opening` claim is taken before the cut, so no next round starts in the gap.
2. Claude: the interrupt request on stdin, then stdin closed. Codex, pi: SIGTERM. After YIELD_GRACE: today's kill of the whole tree. The screen starts only when no process of the old CLI is left.
- CLI subagents die with the CLI. Their unfinished work is lost; this is the largest loss.
- A shell command stops where it is; partial effects stay.
- A compact is cut the same way and counts as a failed compact, which today's path handles. Whether a killed summary call leaves the transcript whole must be tried before building.
- A staying CLI has no round. It is ended as `eca close` ends it; the reply lists the jobs that ended.
- A call waiting for a slot: 2b. Nothing ran, so no `cut` line.
- No saved conversation id yet (first turn of codex, first round of a fork): no cut. The open waits for that call and says why.

Lost: the model's unfinished output, the tool call in flight, subagent work, that turn's usage record. Finished tool results stay in the transcript.

## Q4
See 2a. A bare `eca open` from an agent leaves a screen nobody watches, so it does not cut by default. Allowing `--yield` to every sender adds no power: any agent may already cancel, which is worse. Sent without a terminal it costs one cut: ATTACH_GRACE ends the hold.
`--wait [S]` keeps its meaning and is the way to open without cutting. With neither word a bare `eca open` is refused as today.

## Q5
The slot is taken over before the cut. eca-run gives number and key to its agent over a private descriptor when it takes the slot. On yield the agent sends `adopt` on its own connection first, then stops the CLI. So the slot is never free. The pane adopts it from the agent as today. If adopt fails, nothing is cut and the open is refused.

## Q6
`ask -k`, `listen`, `chat` go on and get the rerun's answer. Plain `ask`: 1e. Letter senders: nothing, as today. A letter the cut round had read is gone from the box but stays in the conversation, and the round's entries stay in history (unlike cancel). Goals, timers, attention items: the round is not dropped, so none ends. Status: `waiting: ids (a person has the screen since T)`. Watchdog: 1c.

## Q7
After `/exit` the round reruns within about 1 s. Cost: at most YIELD_GRACE, two CLI starts, the unfinished output and subagent work, the context read again, exit 3 for plain askers. After a detach: the same, but the rerun goes into the screen.

## Q8
First build, Claude only: 2a; the cut with adopt first; 1a; the hold while attached; the `cut` line; 1c, 1d, 1e; the status line.
Waits: `eca go` with 1b; codex and pi (today's refusal stays); 2b's place in line (until then: refused, nothing cut).

## Q9
- "If the open fails after the cut, rerun at once" starts at the wrong end. Check and adopt first.
- Without a hold, eca-a2a pours 20 messages into the screen he opened to talk in. He has the screen but not the agent.
- The hold must follow attachment, not the session. Otherwise a forgotten screen stops a lead for hours.
- All held messages rerun as one group in one turn; with 20 messages that size is new.

## For him (bin 4)
The hold turns around a shipped default he uses every day: today messages flow into an open Claude screen at once. Bins 1 to 3 fail because only he knows which he wants.
- A (my choice): while you are attached, messages wait, in every screen you open with `-a`, cut or not.
- B: as today, messages, and the cut round with them, flow into the screen at once.