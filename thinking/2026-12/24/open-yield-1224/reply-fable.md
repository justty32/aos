Stage 2 of the design line open-yield-1224: the answers of fable to the open points D1 to D8, after reading the other drafts.

# open-yield-1224, stage 2, fable

Basis: the stage-2 sheet only; nothing opened or run. I object to A3; see D8.

**D1. Change, three points.** I give up "detach ends the hold"; rule (3) covers it.
- The hold must not depend on "really cut". An open that falls between two calls cuts nothing, and then 20 messages pour in (against A4). Hold when the agent had unanswered work at the open: a live call, a round between calls, or a queued message. An idle agent's screen never holds, so the main assistant's day is untouched.
- `eca go` returns at once and puts the round in only when no turn runs in the screen. If the CLI itself runs `eca go`, that turn is still running; by F7 the cut round would join it and the askers would get "done" as their answer.
- F2 must be fixed with it (bin 1): "no inbox yet" waits for the inbox. Else a `go` or a report in the first second waits until the screen is gone, which for him is all day.

(3) is right as bin 2: default 10 min, set per agent, shown in the status line with the time left.

**D2. Agree with the host.** A bare open leaves a screen nobody watches.

**D3. Change: take the host's way; I withdraw the key hand-over for the first build.** It needs no new protocol and counts the slot as `screen`; adopt would keep it counted as a turn. It is safe: a miss costs time, not work. Holes:
- A job that outlives the kill may keep the old slot as `orphan`, so nothing returns. Then the 10 s refusal comes after a cut.
- K's state can change between the check and the cut (a second yielding open takes the last `screen` allowance).
- After such a refusal the round has lost its slot to the line. Its rerun must be moved to the front too.

The strict promise needs K to change a held turn into a screen (astra). That waits.

**D4. Change.** Try `take --how screen --nowait` first; stop the waiting round only after K gave the slot. On refusal, `open -a` should wait, not fail: its take goes to the front, it shows the holders and its place, and Ctrl-C leaves and frees take and claim. The next returned slot is his. If the round's own take is served first, the normal cut follows. A bare request is refused as the host says. This moves order only, no limit.

**D5. 3 s in all** (result at most 2 s, exit at most 1 s, then the tree kill). The trial ran on an idle machine; a morning with 10 CLIs is slower. The grace is paid only when the CLI hangs.
The larger point is F3: after a soft stop the transcript says the command was rejected, though it had started. Change: if a tool call is in flight (the adapter sees a tool use without its result), use SIGTERM, whose transcript tells the truth. Soft stop only while the model writes.

**D6. Agree: bin 3.** The round's entries stay and the rerun is in the same conversation. The one gap is a conversation that cannot be resumed; there the letter is gone. That is rare.

**D7. No bin 4; I withdraw my question.** His all-day screen rules out my option A. With D1 it is bin 2: default hold, chooser `eca go` and the quiet time, seen in the status line, test with a quiet time of 0.

**D8.**
- Lost answer: A3 as written. By F3 a stopped turn also ends with a result, in under 0.2 s, and the half text is kept. If that result counts as the answer, the askers get half a sentence and the round is closed. After the interrupt is sent, a result counts only if it can be told from a stopped one. If it cannot, treat it as cut; by F5 the rerun then only reports.
- Lost answer: `eca go` from inside a turn, and flow while he types (F7): an asker gets his turn's answer. Put in only when no turn runs.
- Two CLIs: F6. If he picks "move to background" at `/exit`, the screen may go while its CLI lives, and the rerun starts a second CLI. "Screen gone" must mean: no process of the screen's CLI is left. To try before building.
- Twice: F3's false "rejected" line; and the F5 guard is the model's reading, tried in three runs on a small model. Try "continue" after a soft stop with a command in flight.