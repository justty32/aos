#!/usr/bin/env bash
# tree-proc-portable.sh: fixture of proc/portable (line portable-1220): agent-port, llm-port, and the three that must not fit: port-bad, port-bad-up, port-badkept.
# agent-port: fsm-text whose llm is the fake (a path in $H), a timer and a hook (new_mail) with targets in $H; kernel sleep then wake, so save.json and timer/list.json hold what it kept.
PT_FAKE=$H/lib/llm/fake-llm
pt_agent() {   # pt_agent NAME: an fsm-text agent with the fake llm, a timer and a hook in $H, slept and woken; sets PT_X
  local id
  id=$(aos req "$R" kernel exec "$H/src/fsm-text") || return 1
  PT_X=$R/kernel/procs/$id
  waitfor 10 aos req "$PT_X" agent status
  aos req "$PT_X" agent llm set "$PT_FAKE" fake >/dev/null 2>&1
  aos req "$PT_X" agent timer add --name pt-t --after 1h -- "$H/tool/base/now/.exec" >/dev/null 2>&1
  aos req "$PT_X" agent hook new_mail add --name pt-h -- "$H/tool/base/now/.exec" >/dev/null 2>&1
  aos req "$R" kernel sleep "$id" >/dev/null 2>&1
  waitfor 10 test ! -S "$PT_X/.sock"
  aos req "$R" kernel wake "$id" >/dev/null 2>&1
  waitfor 10 aos req "$PT_X" agent status
  waitfor 10 aos req "$PT_X" agent timer ls   # the timer proc rewrites list.json when it loads: wait for it
  obj "$1" "$PT_X"
}
pt_agent agent-port
PT_A=$PT_X
need agent-port aos req "$PT_A" agent status
need agent-port test -f "$PT_A/agent/save.json"
need agent-port test -f "$PT_A/agent/timer/list.json"
need agent-port grep -qF '$AOS_HOME/lib/llm/fake-llm' "$PT_A/agent/save.json"
need agent-port grep -qF '$AOS_HOME/tool/base/now/.exec' "$PT_A/agent/timer/list.json"
need agent-port sh -c 'aos req "$1" agent timer ls | grep -q "^pt-t"' x "$PT_A"
need agent-port sh -c 'aos req "$1" agent hook new_mail ls | grep -q "^pt-h"' x "$PT_A"

# llm-port: an llm kernel (src/llm) with a proc hook, so X/llm/hooks.json holds a target in $H
PT_L=$(aos req "$R" kernel exec "$H/src/llm") && obj llm-port "$R/kernel/procs/$PT_L"
waitfor 10 aos req "$R/kernel/procs/$PT_L" llm status
aos req "$R/kernel/procs/$PT_L" llm hook before_call add --name pt-lh -- "$H/tool/base/now/.exec" >/dev/null 2>&1
need llm-port grep -qF '$AOS_HOME/tool/base/now/.exec' "$R/kernel/procs/$PT_L/llm/hooks.json"

# the negatives: a running bare proc with an absolute link into $H (port-bad), one with a relative link out of itself (port-bad-up),
# and an agent like agent-port whose timer list was then given its target written absolute by hand (a file the agent writes only when a timer changes) (port-badkept)
pt_bare() {   # pt_bare NAME: a bare proc of core's source; sets PT_X
  local id; id=$(aos req "$R" kernel exec "$W/procsrc") || return 1
  PT_X=$R/kernel/procs/$id; waitfor 10 aos req "$PT_X" state; obj "$1" "$PT_X"
}
pt_bare port-bad
ln -s "$H/lib" "$PT_X/home-lib"
need port-bad aos req "$PT_X" state
need port-bad test -L "$PT_X/home-lib"
pt_bare port-bad-up
ln -s ../../../outside "$PT_X/up"
need port-bad-up aos req "$PT_X" state
pt_agent port-badkept
sed -i "s|\"\$AOS_HOME/tool/base/now/.exec\"|\"$H/tool/base/now/.exec\"|" "$PT_X/agent/timer/list.json"
need port-badkept grep -qF "\"$H/tool/base/now/.exec\"" "$PT_X/agent/timer/list.json"
need port-badkept aos req "$PT_X" agent status
