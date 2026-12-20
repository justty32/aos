#!/usr/bin/env bash
# tree-agent-goal.sh: the goal fixture builder: agent-goal (carries goal, a goal set) and agent-nogoal (fsm-text agent with goal taken off); the fake llm only, goal set starts no round.
S4_FAKE=$H/lib/llm/fake-llm
s4_agent() {   # s4_agent NAME: a new fsm-text agent on the fake llm; sets S4_X to its endpoint
  local id; id=$(aos req "$R" kernel exec "$H/src/fsm-text") && S4_X=$R/kernel/procs/$id && obj "$1" "$S4_X"
  waitfor 10 aos req "$S4_X" agent status
  aos req "$S4_X" agent llm set "$S4_FAKE" fake >/dev/null 2>&1
}
s4_has() { aos req "$1" agent ext ls | grep -qx goal; }
s4_idle() { [ "$(aos req "$1" agent status)" = idle ]; }
s4_text() { aos req "$1" agent goal | grep -qF "$2"; }

s4_agent agent-goal; S4_G=$S4_X
need agent-goal s4_has "$S4_G"
need agent-goal sh -c '[ -z "$(aos req "$1" agent goal)" ]' x "$S4_G"
# taken off and added back: still no goal ("Adding and removing goal")
aos req "$S4_G" agent ext rm goal >/dev/null 2>&1
need agent-goal sh -c '! aos req "$1" agent ext ls | grep -qx goal' x "$S4_G"
aos req "$S4_G" agent ext add goal >/dev/null 2>&1
need agent-goal s4_has "$S4_G"
need agent-goal sh -c '[ -z "$(aos req "$1" agent goal)" ]' x "$S4_G"
aos req "$S4_G" agent goal set -n 2 -m 5 finish the decl report </dev/null >/dev/null 2>&1
waitfor 10 s4_idle "$S4_G"
need agent-goal s4_text "$S4_G" "finish the decl report"
need agent-goal sh -c 'aos req "$1" agent tools ls | grep -q "^goal_done	"' x "$S4_G"
need agent-goal sh -c 'aos req "$1" agent hook ls -a | grep -q "^done	.*	notify	"' x "$S4_G"

# agent-nogoal: an agent that does not carry goal (the guard of the spec)
s4_agent agent-nogoal
aos req "$S4_X" agent ext rm goal >/dev/null 2>&1
need agent-nogoal sh -c '! aos req "$1" agent ext ls | grep -qx goal' x "$S4_X"
need agent-nogoal aos req "$S4_X" agent status
