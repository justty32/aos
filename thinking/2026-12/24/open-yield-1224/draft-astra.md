Stage 1 of the design line open-yield-1224: the independent draft of astra (written without seeing the others).

# Open yields the conversation, not the inbox

**Q1. Bin 1.** Choose (e), with a separate saved state for yielded work. The promise is that the person gets the conversation next and the agent still owes the same answers. Cancel breaks the second promise. Waiting for a safe point can take hours. Running everything in a screen replaces the adapters and still leaves no reliable answer path for two CLIs. A boot hold solves only one occasion.

The strongest objection is that stopping a program is not undoing its work. A message may have been sent just before the kill. Even a perfect transcript cannot make repeating the instruction safe. Promise to keep unfinished requests, not to resume instructions exactly once.

**Q2. Bin 1.** A personal screen owns the conversation until it closes. Hold the cut group separately, then the existing queue and new arrivals. Accept mail, asks and timers as usual. Do not start rounds, join messages, or feed the screen through a2a. Keep the gate even when the CLI is idle or the terminal detaches. Do not let `ctl retry` slip through it.

Show a persistent screen line: "Interrupted 3 requests; 17 queued. /exit resumes work. Ctrl-] r resumes it here." Show ids, elapsed time, known jobs and the interruption warning on opening and in status. Do not type the cut prompt into the CLI on opening.

`Ctrl-] r` is a relay command, not a CLI prompt. It offers to end the interactive session and follow the interrupted round. On confirmation, close the screen, run the ordinary adapter, and show progress and its answer through the relay. This is watching, not conducting another conversation. Use the same operation as `/exit`, with a follower registered before release. The follower leaving does not cancel it. This works without a2a. A person merely telling the CLI "finish that" does not settle an ask; say so. Do not infer completion from a person's conversation.

On screen loss, move the saved group once into the front of the retry queue, alone. Preserve pause. Then drain the ordinary queue. On retry prepend: "Opening the screen interrupted this work. Check the conversation, files and external effects before continuing. Do not repeat completed actions." Include what was interrupted. Do not add this note to work that never started.

**Q3. Bins 1 and 3.** First reserve the screen and save the work. Ask a stream Claude turn to interrupt. Give it `YIELD_GRACE_S = 1` second (bin 3). For a CLI without a known interrupt, stop its tree immediately. At the deadline stop and kill the remaining tree, including the keeper, CLI subagents and linked shell children. Verify the old CLI is dead before starting its successor. Never treat an interrupt acknowledgement alone as death.

A staying CLI loses its jobs, not its already delivered answer. A slot waiter has no CLI to stop. Interrupt compact separately, discard an uncommitted summary, keep the old history, report interruption to its caller and requeue background compact after release. Respect a summary already committed.

An unfinished answer, unsaved reasoning, subagents and job progress can disappear. Writes survive; detached children and external operations may continue. Show whether the stop was forced, known jobs ended, and what could still be running. Keep a round-local copy of letters consumed destructively until settlement. Saving just the mail notice cannot recover a deleted letter.

**Q4. Bin 2.** The caller chooses per open. Default both ordinary spellings to personal, yielding open. The request carries intent, not proof of a human. A terminal check is useful for attachment, not authority. Document that existing automation can now interrupt work. `--wait [S]` chooses no cut, with today's single deadline and default; `--wait 0` tries without waiting. `--shared` chooses ordinary a2a delivery and never cuts. An existing screen keeps its mode; report a mismatch rather than silently changing it.

Print mode and cut policy in help, the open reply before the final name, and status. Test both spellings against a busy turn, then check that zero wait leaves it running, timed wait opens after it, and a shared screen receives a new Claude ask while a personal one holds it.

**Q5. Bin 1.** Secure admission before signalling anything. Have the wrapper give the agent a private handover channel. K authorizes changing this particular held turn into a screen against its screen rules, retaining the place throughout. The agent takes custody before killing the wrapper, then the pane adopts. Keep the old scope accounted for until death. Ordinary `adopt` alone does not change `how` or check admission.

For a waiter, change the pending request in place if K can grant the screen now; otherwise leave the turn waiting and refuse before cutting. Likewise for incompatible limits, an old wrapper or unreachable K. No slot exists to inherit in those cases. Instant opening under absolute exhaustion would require a different admission promise. Never kill first and race for a fresh slot.

**Q6. Bin 1.** Show `yielded: <ids> since ...; personal screen`, not `waiting:`. Plain ask returns 3 with id, reason and how to listen. `-k` and listeners keep waiting. Give newly held asks the same treatment. Mail senders get no false delivery or completion event. Watch should not report an intentional hold as stalled or background work. A failed retry is a real failure again.

**Q7. Bin 1.** Five seconds later `/exit` starts recovery without another message. The cost is two CLI starts, lost in-flight work and perhaps lost jobs, plus another slot wait after closing. Already completed effects remain. No automatic undo. The non-cutting spelling is worth showing before people learn this by accident.

**Q8. Bin 1.** First build the personal gate, durable yield and retry, interruption and death check, slot handover, consumed-letter retention, status and honest failure recovery. Keep the old shared path. Ship `/exit` first; the relay shortcut and richer progress display can follow. No new screen for agy. No boot policy or replacement adapter.

**Q9. Bin 1.** A reason containing "the eca screen" is not ownership. Today another message can absorb the group and another failure can erase the reason. Save a screen generation and group identity. Serialize open, answer commitment, joins, cancel and close. A committed answer wins; otherwise yield owns the unanswered ids. Check the gate again after hooks. Never hold the agent lock while waiting for a subprocess.

Preflight tmux, settings, recap and session identity before the cut. Record the first Codex thread id as soon as available. If continuation cannot be established, say so; never silently substitute a fresh conversation. On launch failure release the gate and retry immediately once the old CLI is gone. On restart reconcile the saved claim with the actual screen before boot mail runs. Two opens share one result; a late close from an older screen cannot release a newer one.

No bin 4.
