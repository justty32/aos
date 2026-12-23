#!/usr/bin/env bash
# p-goal.sh: the goal extension on a running agent (fake llm): goal_done's description tells the goal from the first round on.
HERE=$(dirname "$(realpath "$0")")
. "$HERE/../decl/lib.sh"
init goal "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; echo "$NAME: $pass pass, $((fail+1)) fail"; exit 1; }
R=$(realpath "$R"); X=$R/kernel/procs/g
aos req "$R" kernel exec --name g --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
aos req "$X" agent llm set "$H/lib/llm/fake-llm" >/dev/null
goal() { aos req "$X" agent goal "$@" </dev/null; }
desc() { aos req "$X" agent tools ls | sed -n 's/^goal_done\t//p'; }
seen() { timeout 20 aos req "$X" agent ask -t 15 'show descs' | grep -c "$1"; }      # what the model is given
state() { goal | sed -n 's/^status: //p'; }

goal set 'make the file a.txt'
t desc-holds-goal 0 'Call this only when the current goal is reached. The goal: make the file a.txt' '' desc
t model-sees-goal 0 1 '' seen 'The goal: make the file a.txt'
goal set 'second goal'
t desc-new-goal 0 'Call this only when the current goal is reached. The goal: second goal' '' desc
goal clear
t clear-takes-it-off 0 '' '' desc

# a goal_done of someone else is left alone, its words too
cat >"$W/own" <<'SH'; chmod +x "$W/own"
#!/bin/sh
[ "$1" = tooldef ] && echo '{"name":"goal_done","description":"mine","inputSchema":{"type":"object"}}'
SH
aos req "$X" agent tools add "$W/own" >/dev/null
goal set 'third goal'
t someone-elses-tool-kept 0 mine '' desc
goal clear
t someone-elses-tool-stays 0 mine '' desc
aos req "$X" agent tools rm goal_done
finish
