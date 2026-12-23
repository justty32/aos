#!/usr/bin/env bash
# p-goal.sh: the goal extension on a running agent (fake llm): goal_done's description tells the goal from the first round on;
# goal set --check decides goal done; goal_done before any work is sent back once.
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

# goal set --check: goal done runs it; only exit 0 marks the goal done, else what it printed goes back
done_says() { local o rc; o=$(goal done "$@"); rc=$?; printf 'exit %s %s\n' "$rc" "$o"; state; }
cat >"$W/check" <<'SH'; chmod +x "$W/check"
#!/bin/sh
grep -q '"goal": "write a.txt"' || { echo "stdin is not the goal"; exit 5; }
[ -s "$1" ] || { echo "$1 is not there in $(basename "$PWD")"; exit 1; }
[ -n "$AOS_AGENT_SELF" ] || { echo no agent; exit 1; }
SH
goal set --check "$W/check a.txt" write a.txt
t check-shown 0 "check: $W/check a.txt" '' eval 'goal | grep ^check'
t check-refuses 0 $'exit 1 error: the goal is not done: its check did not pass (exit 1): a.txt is not there in work\nactive' '' done_says
# the model that calls goal_done reads it
timeout 20 aos req "$X" agent ask -t 15 $'use now {}\nuse goal_done {}' >"$W/ask"
t model-told 0 1 '' grep -c 'goal_done failed: .*a.txt is not there in work' "$W/ask"
t still-active 0 active '' state
echo hi >"$W/work/a.txt"
t check-passes 0 $'exit 0 \ndone' '' done_says
rm "$W/work/a.txt"; goal set --check "$W/check a.txt" write a.txt
t force-skips 0 $'exit 0 \ndone' '' done_says --force
goal set --check "$W/not-there" write a.txt
t check-missing 0 $'exit 1 error: the goal is not done: its check could not be called\nactive' '' eval 'done_says | sed "s/called (.*/called/"'
goal set kept
t bad-check-sets-nothing 0 '2 2 2 goal: kept' '' eval 'r=; for c in "" "rel/check" "\"open"; do goal set --check "$c" new >/dev/null; r="$r$? "; done; echo "$r$(goal | tail -1)"'
goal set --check "\$AOS_HOME/bin/aos stat ." 'saved'
aos req "$R" kernel kill g >/dev/null; aos req "$R" kernel start g >/dev/null
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
t check-kept-over-restart 0 'check: $AOS_HOME/bin/aos stat .' '' eval 'goal | grep ^check'
goal clear

# goal_done before any work: the model is sent back once; after a tool that worked, or when it calls again, it goes through
twice() { timeout 20 aos req "$X" agent ask -t 15 "$1" >/dev/null; state; }
tell='no tool has worked since it was set'
goal set 'say hello'
timeout 20 aos req "$X" agent ask -t 15 'use goal_done {}' >"$W/ask"
t no-work-sent-back 0 1 '' grep -c "$tell" "$W/ask"
t no-work-still-active 0 active '' state
t second-call-goes 0 done '' twice 'use goal_done {}'
goal set 'look at the time'
t failed-tool-is-no-work 0 active '' twice $'use read_file {"path": "not-there"}\nuse goal_done {}'
goal set 'look at the time'
t work-first-goes 0 done '' twice $'use now {}\nuse goal_done {}'
goal set 'by hand'
t by-hand-goes 0 $'exit 0 \ndone' '' done_says
goal clear
finish
