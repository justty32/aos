The stdin `interrupt` control request stops an off-screen turn in under 0.2 s (process gone about 0.6 s after closing stdin) and every stopped conversation here `--resume`d in a second CLI, but what that CLI is told about the cut work depends on how it was stopped.

Trial: `claude` 2.1.357, model haiku, the off-screen flags, 25 CLI calls, one run per cell (timings are single samples). Driver and raw logs: `soft/drive.py`, `soft/<case>-<stop>.log`, `soft/resume-*.log`, `soft/s4.log`.

| stop, case | result event / seconds to process end | children after | transcript tail; half text | resumed model says |
|---|---|---|---|---|
| interrupt, tool | response 0.03 s, result 0.10 s (`error_during_execution`, is_error, `aborted_tools`, usage present); end 0.55 s after stdin close, rc 1 | sleep gone | tool_result "tool use was rejected", then `[Request interrupted by user for tool use]` | right: cut, `b` probably not written |
| interrupt, text | result 0.06 s (`aborted_streaming`, usage all 0, total_cost_usd set); end 0.53 s | none | half text saved (3528 chars), `[Request interrupted by user]` | right: story partly written |
| interrupt, subagent | result 0.19 s; end 0.52 s | sleep gone | Agent call gets "rejected" result + marker | cut at launch; `a` "may" be there |
| interrupt, bg job + tool | result 0.07 s; end 0.64 s | **bg sleep still alive after interrupt; killed by stdin close** | as tool; at resume a `<task-notification>` status stopped | bg status unconfirmed |
| SIGTERM, tool | **no result**; 0.85 s, rc 143 | gone | tool_result "Exit code 137 … cut off … may be half done"; no marker | right |
| SIGTERM, text | no result; 0.52 s | none | **half text lost**, no marker (only the prompt) | "I never started" |
| SIGTERM, subagent | no result; 0.62 s | gone | Agent tool_use with **no result** | cut, outcome unknown |
| SIGTERM, bg + tool | no result; 0.63 s | both gone | exit-137 result; bg notification at resume | neither confirmed |
| SIGINT, tool | result 0.02 s as for interrupt; exits by itself 0.87 s, rc 0 | gone | same "rejected" + marker | **wrong: "nothing ran"** (`f` had `a`) |
| SIGINT, text (not resumed) | result 0.03 s (`aborted_streaming`); 0.53 s, rc 0 | none | half text saved (392 chars) + marker | not verified |
| SIGKILL tree, tool | no result; 0.01 s | gone | tool_use with no result | right: outcome unknown |
| SIGKILL tree, text | no result; 0.02 s | none | **half text lost** | "never started" |

## Resume
- `--resume` worked in all 12 tries (11 cuts and S4): rc 0, same session id, 1.8 to 6.4 s for the whole one-line answer.
- On resume the CLI adds a synthetic assistant line `No response requested.` after a cut tail. For a tool_use with no result it first adds "[Tool call interrupted: the session ended before this call's result was recorded, so its outcome is unknown. Check whether it took effect …]".
- The soft-stop (and SIGINT) tool_result is misleading for a running command: it says the user rejected the tool use and "STOP what you are doing and wait for the user to tell you how to proceed", although the command had started and written `a`. A following prompt probably has to say that it was cut and to go on (not tested).

## S4: races (one CLI, `s4.log`)
- Interrupt written with the prompt, before the turn began: control_response `success` with `still_queued: [that message]`, yet the turn then started and ended at once as `aborted_streaming`; the prompt stays in the conversation. So `still_queued` did not mean the message would still be answered.
- Interrupt written when the assistant text line arrived (4 ms before the result): result `success`, then control_response `success`. No harm; the next turn was normal.
- Interrupt with no turn running: control_response `success`, no result event; the next turn was normal.
- Not verified: an interrupt that lands between the model's end and the result at other offsets.

## Not verified
Models other than haiku; a turn that is thinking only or compacting; SIGTERM/SIGINT sent to the whole process group; SIGKILL of the CLI alone; SIGINT or SIGKILL with a subagent or bg job; a subagent's own transcript after the cut; a screen (tmux) CLI as the second CLI (only `-p --resume`).

All processes the driver recorded were gone after each case.
