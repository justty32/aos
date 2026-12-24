Stage 2 of the design line open-yield-1224: the answers of astra to the open points D1 to D8, after reading the other drafts.

**D1. Change.** Accept the host's mix. I withdraw the hold on every personal screen. The all-day assistant is a good reason to preserve ordinary delivery. Hold after an actual interruption, not merely because the caller asked for yield. Detach does not release it. `eca go` schedules delivery; if the CLI itself requests it during a person's turn, wait for that turn to finish. Send the yielded group alone first, then resume ordinary delivery. Without a working inbox, keep the hold until close and say why.

Bin 2: the owner sets `HOLD_QUIET`, default 600 s, zero disables automatic release. Show the countdown, held count and `eca go` in screen status. Test zero against a screen idle for eleven minutes, and 600 against one receiving input at minute nine. A missing inbox is not an idle screen ready for delivery.

**D2. Change.** Accept the host's defaults. An unattended script opening a screen should not unexpectedly kill work. The terminal wrapper supplies `--yield`; it proves intent, not identity. Bin 2: the caller chooses per invocation. Show the policy in help and the open reply. Test bare `--yield` and attached `--wait 0` against a busy turn. Reject conflicting flags.

**D3. Disagree.** `move_to` establishes order, not admission. Two yielding agents can each move to the front before either kills. The second can take the first one's released slot. A screen-specific limit can also become binding after the check. Ten seconds detects the broken promise; it does not prevent it.

Use an immediately granted screen take when available. Otherwise extend `adopt` to reserve conversion of this held turn to a screen. K checks both sets of limits atomically, reserving screen capacity while the old CLI still counts as running. The agent obtains the wrapper's key privately and takes custody before signalling. Confirm conversion after death, then let the pane adopt. Refuse before cutting if K cannot reserve it. Bin 1.

**D4. Change slightly.** Never remove the waiting turn first. Try immediate screen admission while preventing the wrapper from starting a newly granted turn. On success withdraw the waiter; on refusal release that prevention and preserve its place. If the turn won the race, use D3. With every applicable slot occupied there is no instant answer without displacing somebody. Name the holders. Do not promise priority as capacity.

**D5. Keep one second.** Bin 3: `YIELD_GRACE_S = 1`, including closing stdin and waiting for death. F3 fits that budget; five seconds can exceed the entire idle opening time. Then kill remaining descendants. Warn that even a transcript saying a tool was rejected can describe a command that actually started.

**D6. Disagree.** Keep the consumed letter until settlement. The mailbox deletion and the CLI recording the tool result are not one operation. A kill between them leaves neither copy. F5 tests resumption, not this gap. Retain the body against the round before deletion; do not redeliver it as new mail. Bin 1.

**D7. Bin 2.** No question for him. D1 preserves ordinary screens and gives the owner a visible, reversible choice for interrupted ones.

**D8.** Qualify A3: a normal completed answer wins, not merely a result event produced by interrupt. Otherwise the soft stop itself can settle an unanswered ask.

`go`, quiet expiry and screen loss must contend for one saved group. Keep it until its answer commits. Escape returns it to held, not cancelled. A failed or uncertain delivery must not trigger another injection while the first could still run. F7 also means today's answer collector can disclose a person's answer. Isolate the yielded turn by receipt and prompt identity before enabling automatic delivery.

Finally, F6 makes disappearance of the pane insufficient evidence of death. Establish whether work moved into the background still owns the conversation before starting an off-screen CLI. Never start a second writer on uncertainty.
