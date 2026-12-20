#!/usr/bin/env bash
# tree-agent-main.sh: fixture builder of agent main: agent-hist (an fsm-text agent with 25 history entries) and positive controls on the core agent.
# agent-hist: history appended by hand (history append, no round, the fake llm never called), so history ls has something to number, cut and page
S1_ID=$(aos req "$R" kernel exec "$H/src/fsm-text") && obj agent-hist "$R/kernel/procs/$S1_ID"
S1_X=$R/kernel/procs/$S1_ID
waitfor 10 aos req "$S1_X" agent status
aos req "$S1_X" agent llm set "$H/lib/llm/fake-llm" fake >/dev/null 2>&1
for S1_I in $(seq 1 24); do printf 'entry %s\n' "$S1_I" | aos req "$S1_X" agent history append >/dev/null; done
python3 -c 'print("y" * 300)' | aos req "$S1_X" agent history append --role assistant >/dev/null
need agent-hist sh -c '[ "$(aos req "$1" agent history ls -a | grep -c .)" -eq 25 ]' x "$S1_X"
need agent-hist sh -c '[ "$(aos req "$1" agent history ls | grep -c .)" -eq 20 ]' x "$S1_X"
need agent-hist sh -c 'aos req "$1" agent history ls -n 1 | cut -f3 | grep -qx "y*\.\.\."' x "$S1_X"
# the core agent carries default tools (llm.json requires 3, 4 skip when there are none)
need agent sh -c 'aos req "$1" agent tools ls | grep -q .' x "${OBJ[agent]}"
need agent sh -c 'aos req "$1" agent tools get "$(aos req "$1" agent tools ls | head -n 1 | cut -f1)" | grep -q name' x "${OBJ[agent]}"
