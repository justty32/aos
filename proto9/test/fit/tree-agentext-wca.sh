#!/usr/bin/env bash
# tree-agentext-wca.sh: the wca fixture builder: agent-wca, an fsm-text agent on the fake llm that carries wca (ext add at run time); no webchat proc W, no page, no say is ever sent.
WC_F=$H/lib/llm/fake-llm
wc_id=$(aos req "$R" kernel exec "$H/src/fsm-text") && WC_X=$R/kernel/procs/$wc_id && obj agent-wca "$WC_X"
waitfor 10 aos req "$WC_X" agent status
aos req "$WC_X" agent llm set "$WC_F" fake >/dev/null 2>&1
aos req "$WC_X" ext add wca >/dev/null 2>&1
need agent-wca sh -c 'aos req "$1" ext ls | grep -qx wca' x "$WC_X"
need agent-wca aos req "$WC_X" wca session
need agent-wca sh -c '[ -z "$(aos req "$1" wca ext ls)" ]' x "$WC_X"
need agent-wca sh -c '[ -d "$1/wca" ] && [ ! -e "$1/wca/.exec" ] && [ ! -e "$1/wca/.sock" ]' x "$WC_X"
# the guard: the core agent has not declared wca, so a wca word is refused with exit 2
need agent sh -c 'aos req "$1" wca ext ls >/dev/null 2>&1; [ $? -eq 2 ]' x "${OBJ[agent]}"
need agent-wca sh -c '! aos req "$1" agent ext ls | grep -qx wca' x "$WC_X"
