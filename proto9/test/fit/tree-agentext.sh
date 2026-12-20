#!/usr/bin/env bash
# tree-agentext.sh: the shared negative of the agentext line: agent-bare, an fsm-text agent on the fake llm with compact, tools-call and llm-self taken off (goal kept); no say is ever sent.
AX_B=$(aos req "$R" kernel exec "$H/src/fsm-text") && AX_B=$R/kernel/procs/$AX_B && obj agent-bare "$AX_B"
waitfor 10 aos req "$AX_B" agent status
aos req "$AX_B" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
for ax_e in compact tools-call llm-self; do aos req "$AX_B" agent ext rm "$ax_e" >/dev/null 2>&1; done
need agent-bare sh -c '[ "$(aos req "$1" agent ext ls)" = goal ]' x "$AX_B"
need agent-bare aos req "$AX_B" agent status
