#!/usr/bin/env bash
# p-ctl-take-back.sh: "agent ctl cancel <id>" takes back a message still waiting in the queue (paused, or behind a running round).
. "$(dirname "$(realpath "$0")")/../decl/lib.sh"
init ctl-take-back "$1" "$2"
rm -rf "$W"; mkdir -p "$W/work"
R=$W/r; X=$R/kernel/procs/g
trap 'aos-shutdown "$R" >/dev/null 2>&1; true' EXIT
aos-boot "$R" >"$W/boot" 2>&1 || { echo "FAIL boot"; sed 's/^/  | /' "$W/boot"; finish; exit 1; }
aos req "$R" kernel exec --name g --cwd "$W/work" "$H/src/fsm-text" >/dev/null 2>&1
for i in $(seq 100); do aos req "$X" agent status >/dev/null 2>&1 && break; sleep 0.1; done
A() { timeout 20 aos req "$X" agent "$@" </dev/null; }      # a limit: a message not taken back would be waited for for ever
A llm set "$H/lib/llm/fake-llm" >/dev/null
printf '#!/bin/sh\ncat >>"%s/cancelled"; echo >>"%s/cancelled"\n' "$W" "$W" >"$W/log"; chmod +x "$W/log"
A hook cancelled add "$W/log" >/dev/null

A ctl pause >/dev/null
a=$(A say alpha); b=$(A say bravo); c=$(A say --queue charlie); d=$(A say delta)
t takes-back 0 '' '' A ctl cancel "$b"
t listener-told 1 'error: cancelled' '' A listen "$b"
t twice-refused 1 "error: $b is not waiting (already answered or dropped)" '' A ctl cancel "$b"
t unknown-id 1 'error: unknown id "m99"' '' A ctl cancel m99
A ctl resume >/dev/null
t others-answered 0 'echo: alpha | delta' '' A listen "$a"
t queued-kept 0 'echo: charlie' '' A listen "$c"
t never-in-history 1 0 '' eval 'A history ls | grep -c bravo'
for i in $(seq 50); do [ -s "$W/cancelled" ] && break; sleep 0.1; done
t event-fired 0 1 '' grep -c "\"$b\"" "$W/cancelled"

# behind a running round, with an ask waiting on it
r=$(A say 'slow 3')
for i in $(seq 50); do A status | head -1 | grep -q busy && break; sleep 0.1; done
( aos req "$X" agent ask -t 30 --queue echo-me </dev/null >"$W/ask"; echo "rc=$?" >>"$W/ask" ) &
ask=$!
sleep 0.8
q=m$(( ${r#m} + 1 ))
t takes-back-behind-round 0 '' '' A ctl cancel "$q"
wait "$ask"
t ask-told 0 $'error: cancelled\nrc=1' '' cat "$W/ask"
t round-running-as-before 1 "error: $r is in the round running now, not waiting: \"agent ctl cancel\" (no id) drops that whole round" '' A ctl cancel "$r"
A listen "$r" >/dev/null

# a taken-back message does not come back from the saved state
A ctl pause >/dev/null
g=$(A say golf); h=$(A say hotel)
A ctl cancel "$g" >/dev/null
aos req "$X" ctl stop >/dev/null 2>&1
for i in $(seq 100); do [ -e "$X/agent/status" ] || break; sleep 0.1; done
aos req "$R" kernel start g >"$W/again" 2>&1
for i in $(seq 100); do A status >/dev/null 2>&1 && break; sleep 0.1; done
t restart-still-cancelled 1 'error: cancelled' '' A listen "$g"
A say india >/dev/null
t restart-others-go 0 'echo: hotel | india' '' A listen "$h"
t restart-not-in-history 1 0 '' eval 'A history ls | grep -c golf'

# handed to an eca's CLI turn: it cannot be taken back, and nothing changes
cat >"$W/offered.py" <<'PY'
import sys, threading
sys.dont_write_bytecode = True
sys.path[:0] = [sys.argv[1] + '/lib/agent', sys.argv[1] + '/lib/base', sys.argv[1] + '/lib/proc']
from agentctl import CtlMixin


class A(CtlMixin):
    cv, round, known, stalled, parked, retryq = threading.Condition(), {'ids': ['m1']}, {'m1', 'm2'}, None, [], []
    inbox, interject_offered = [{'id': 'm2'}], {'m2'}

    def stopped_groups(self):
        return []


a = A()
rc, why = a.ctl('cancel', mid='m2')
print(rc, len(a.inbox), 'cannot be taken back' in why)
PY
t handed-to-cli 0 '1 1 True' '' python3 "$W/offered.py" "$H"
finish
