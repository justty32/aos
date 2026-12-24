#!/usr/bin/env bash
# p-goal-check-time.sh: "agent goal set --check LINE -t SEC": the check's own time limit, kept over a restart; goal_done waits for it.
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init goal-check-time "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; X=$R/kernel/procs/g
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; finish; exit 1; }
aos req "$R" kernel exec --name g --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
up() { for i in $(seq 100); do A status >/dev/null 2>&1 && break; sleep 0.1; done; }
A() { timeout 100 aos req "$X" agent "$@" </dev/null; }
up
A llm set "$H/lib/llm/fake-llm" >/dev/null
A ext add goal >/dev/null
printf '#!/bin/sh\nsleep "$1"\n' >"$W/check"; chmod +x "$W/check"
A ctl pause >/dev/null      # no reminders in between

A goal set --check "$W/check 3" -t 1 x >/dev/null
t shown 0 'check timeout: 1' '' eval 'A goal | grep "^check timeout"'
t too-short 1 'error: the goal is not done: its check did not pass (exit 124): timed out after 1 s' '' A goal done
A goal set --check "$W/check 0" x >/dev/null
t default-not-shown 1 0 '' eval 'A goal | grep -c "^check timeout"'
t too-long 0 1 '' eval 'A goal set --check /bin/true -t 281 y | grep -c "at most 280"'
t no-check 0 1 '' eval 'A goal set -t 5 y | grep -c "needs --check"'

# longer than the old 20 s, asked by the tool goal_done (which waited 30 s): kept over a restart
A goal set --check "$W/check 32" -t 40 x >/dev/null
aos req "$X" ctl stop </dev/null >/dev/null 2>&1
for i in $(seq 100); do [ -e "$X/agent/status" ] || break; sleep 0.1; done
aos req "$R" kernel start g >"$W/again" 2>&1; up
t kept 0 'check timeout: 40' '' eval 'A goal | grep "^check timeout"'
t tool-waits 0 'goal marked done' '' eval 'A goal | grep -q "^check timeout: 40" && AOS_AGENT_SELF=$X timeout 90 "$H/lib/agent/goal/goal_done"'
finish
