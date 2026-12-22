28:## What eca declares a call costs
29-
30-X's `.cost` (see "The cost table" and "One cost" in aos-spec/base/cost) gives a cost to the calls that may start a CLI. The kind `slot` is how many slots of the eca kernel the call holds (see aos-spec/agent/eca/kernel). It is declared with or without `AOS_ECA_KERNEL`.
31-
32-- `req eca open`: `{"slot": 1, "mem": null}`: the screen's CLI holds one slot while it runs; its memory is not said. Its `"exit"` gives 1 as `not opened: no screen for this llm, a model call running without it, or no slot free`.
33-- On an eca, `req agent say` and `req agent ask`: `{"slot": [0, 1], "sec": [0, <the llm time limit>]}`: a round may start the CLI, which then holds one slot, or be answered without it, within the llm time limit in seconds (see the branch [timeout.md](timeout.md)).
34-
35-## When eca is stopped
36-
37-When eca stops (the cases in "Callers still waiting at stop" in aos-spec/agent: `ctl stop`, or the kernel letting it stop itself before killing it), close any open screen as with close in main. Keep the conversation.
38-
39-- Stop and close even while answering; close's refusal does not apply. Keep the round per "Messages unanswered at stop" in aos-spec/agent and send it with the next message after restart.
40-- Its CLIs end with it, so the slots of the eca kernel they hold come back by themselves; nothing is told to the eca kernel (see "How long a slot is held" in aos-spec/agent/eca/kernel).
41-- Do not automatically open the screen on restart; use open yourself.
42-- For rounds stopped by "Blocked while the screen is open", rerun automatically at restart if the screen is gone, per "When the screen is gone". If it remains (for example eca was killed by SIGKILL before closing it), wait until it is gone, then rerun per that rule.
43-
