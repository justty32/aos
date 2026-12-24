Trial of a throw-away `eca open --yield` in a scratch install: open, then `/exit`, works; `eca go` works when the call was stopped by SIGTERM or kill, and is refused by the model after the soft interrupt.

Haiku, claude 2.1.357, one run per row. Logs: `proto/<V>.log`, `proto/*.transcript`. Task: 3 Bash calls `echo sN >> marker; sleep 20`, one `ask -k` plus two `ask --queue`; the cut came in call 2.

| trial | open took | while screen up | after | marker | askers | 
|---|---|---|---|---|---|
| V1 open, wait 30 s, `/exit` | 1.0 s (stop 0.89 s, soft) | nothing flowed in; `waiting: m35 … yielded` | rerun off screen: reads marker, runs step 3 only | s1 s2 s3 | DONE123 (94 s), QONE, QTWO |
| V2 person types "finish what you were doing" | 0.9 s | screen turn reads marker, runs step 3, DONE123 | `/exit`: round **runs again**; it reads the marker and only says DONE123 | not doubled | main gets the rerun's answer, not the screen's; 78 s |
| V3 `eca go`, note as briefed | 0.9 s; go 0.15 s | yielded round went in first, then the two queued | model: "came from another session … I'm not doing that" | s1 s2 (step 3 never ran) | **main gets the refusal as its answer**; QONE, QTWO fine |
| V3 again, note saying aos sends your own pending work | — | same | same refusal | s1 s2 | same |
| V4 `/exit` after 5 s | 1.0 s | - | rerun as V1 | s1 s2 s3 | DONE123, 69 s (about 66 s uncut, estimate) |
| V5 as V1, today's kill | 0.12 s | nothing flowed in | rerun as V1 | s1 s2 s3 (not doubled either) | all real, main 92 s |

V6, eca kernel, limit 1 claude, round holding the slot, an `aos-eca-run … sleep 25` waiting (log `proto/V6.log`):

| case | who got the freed slot |
|---|---|
| A: `ctl cancel`, then `eca open` | the waiter; open refused ("no eca slot for the screen") |
| B: `take claude --how screen` waiting, `move_to 6 0`, then cancel | the screen take, printed `slot 6` within 0.1 s of the cancel |
| C: `eca open --yield` (prototype) | the waiter; open refused after 1.25 s, round rerun at once, queued behind the waiter, then redid its work (answer 2 min later) |

So the slot must be asked for and moved to the head **before** the cut (an open adopting it was not built).

Second round (logs `proto/V7*`, `V8-*`, `V9-*`; two runs each):

| trial | result | marker | askers |
|---|---|---|---|
| V7term: `go`, nothing typed, CLI stopped by SIGTERM (0.7-0.8 s; result "Exit code 137", no "rejected") | 2/2 the put-in round is done: reads marker, step 3 only | s1 s2 s3 | all real, main DONE123 (64 s) |
| V7kill: same, today's kill (0.1 s; "outcome is unknown") | 2/2 done the same | s1 s2 s3 | all real, main DONE123 (63-65 s) |
| V8: soft, person types "finish what you were doing", turn ends, then `go` | 2/2 put-in round accepted, answers DONE123, runs nothing again | not doubled | main DONE123 (72-73 s) |
| V9: soft, `go --queue` (queue flows into screen, yielded round stays kept), `/exit` | 2/2 queued answered in screen; after `/exit` the kept round reruns off screen, step 3 only | s1 s2 s3 | main DONE123 (73-76 s) |

V9 trap: a queued asker can get the yielded task's state in its answer (both runs, one of q1/q2): "QTWO … The earlier sequence stopped partway. … `s2` was interrupted … I can resume from step 2 if you want". They resumed nothing.

V7 reading: the refusal is tied to the soft stop's transcript ("[Request interrupted by user for tool use]", "tool use was rejected"), not to eca-a2a alone. V3's words: "The cross-session message asks me to rerun all three steps. I'm not doing that because it came from another session, not from you, and you had just stopped the run." The price of SIGTERM (soft.md, not rechecked): no result event, so no usage line, and a text-only turn loses its half text.

Cost of an accidental open (V4): the 1 s stop, the time the screen is up, and after `/exit` one more model turn that re-reads; here about 9 s beyond the remaining step, $0.0034 (cut call) + $0.0047 (rerun) on haiku. Finished steps are not redone, an unfinished tool call is left half done (the sleep of step 2 never finished).

## What the patch taught
Places (diff `proto.diff`, 8 files against 626a9bb21, only in env's install):
- `ecallmkeep.py` serve loop: a file `X/eca/interject/stop` makes the keeper write the `interrupt` control request and close stdin; the loop then ends the normal way. 0.7-1.1 s to the end of the call.
- `agentecacall.py` `yield_claim`: set `screen_opening` in the same lock hold that sees the call; then skip `kept_claim` (with the claim already ours, it would wait forever on itself).
- `agentround.py`: the yield test must come before the `cancel` test (the 2 s fallback is a cancel); `finish` must not take it as cancelled; `yield_held()` in the loop's wait.
- `agentscreen.py` `screen_watch`: return while opening, else it reruns before the screen exists; `eca_open` calls watch or retry after `screen_release`.
- `agent_state.merge_stalled`, `agentsave.group_out/in`: carry `yielded`.
- `agenteca.py`: `go` must also be in `HELP_ROWS`, else refused.

Traps:
- "Held" derived from the group (`stalled.yielded` and SCREEN_MARK in reason) rather than a flag: `ctl cancel` or a retry ends the hold by itself.
- No `stall_notes` for a yielded round, so a plain `ask` keeps waiting (not tried).
- `/exit` cannot tell whether the person finished the work in the screen; the round always reruns (V2). Safe here only because the model checked.
- A killed call writes no usage line (no result event); the soft stop does (`usage.jsonl`, `stop_reason` tool_use). This touches the ledger: left open.
- Soft stop's one gain seen is the usage line; its cost is `eca go` (V3 vs V7).
- V7/V9 hacks: `X/proto-term`, `X/proto-kill` pick the stop; `go --queue` sets `apart` on the kept group (not saved across a restart): no hold, no ride-along.

Not tried or handled: CLI staying for background jobs, subagents, compacting, `open -a --yield` via `aos call`, open while waiting for a slot, plain `ask` or restart during the hold, other models.

State left: the scratch tree was taken down and removed afterwards; logs stay in the line's scratch folder.
