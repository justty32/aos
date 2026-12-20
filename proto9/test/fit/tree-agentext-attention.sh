#!/usr/bin/env bash
# tree-agentext-attention.sh: the attention fixture: agent-att (fsm-text, fake llm, ext add attention, empty queue) and agent-att-q;
# agent-att-q: the same plus user-state back, one ask and one note queued, a node standard.json; no say is ever sent.
AT_FAKE=$H/lib/llm/fake-llm
at_agent() {   # at_agent NAME: a new fsm-text agent on the fake llm carrying attention; sets AT_X to its endpoint
  local id; id=$(aos req "$R" kernel exec "$H/src/fsm-text") && AT_X=$R/kernel/procs/$id && obj "$1" "$AT_X"
  waitfor 10 aos req "$AT_X" agent status
  aos req "$AT_X" agent llm set "$AT_FAKE" fake >/dev/null 2>&1
  aos req "$AT_X" ext add attention >/dev/null 2>&1
}
at_has() { aos req "$1" ext ls | grep -qx attention && aos req "$1" attention status >/dev/null; }

at_agent agent-att; AT_A=$AT_X
need agent-att at_has "$AT_A"
need agent-att sh -c '[ ! -e "$1/user-state.json" ] && [ "$(aos req "$1" attention ls -j | wc -l)" -eq 0 ]' x "$AT_A"

at_agent agent-att-q; AT_Q=$AT_X
python3 "$H/lib/llm/userstate.py" "$AT_Q" back "back in 5 min" >/dev/null 2>&1
printf '%s' '{"lang": null}' >"$AT_Q/attention/standard.json"
printf '%s' '{"title":"decl fixture ask","text":"queued by the builder"}' | aos req "$AT_Q" attention ask --from "$AT_Q" >/dev/null 2>&1
printf '%s' '{"title":"decl fixture note"}' | aos req "$AT_Q" attention notify --from "$AT_Q" >/dev/null 2>&1
need agent-att-q at_has "$AT_Q"
need agent-att-q sh -c '[ "$(aos req "$1" agent status | grep -c "^user-state back")" -eq 1 ]' x "$AT_Q"
need agent-att-q sh -c '[ "$(aos req "$1" attention ls -j | grep -c "\"type\": \"ask\"")" -eq 1 ] && [ "$(aos req "$1" attention ls -j | grep -c "\"type\": \"notify\"")" -eq 1 ]' x "$AT_Q"
need agent-att-q sh -c 'printf "%s" "{\"title\":\"x\"}" | aos req "$1" attention check notify --from "$1" >/dev/null' x "$AT_Q"
