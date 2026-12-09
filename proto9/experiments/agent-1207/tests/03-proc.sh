# tests/03-proc.sh: run.sh section 3 (proc v0.1.0); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 3. proc v0.1.0"
newagent; PID_=$(procof "$K/kernel/procs/$ID")
c "3.2 X/state is a readable file: the proc's state, running" [ "$(cat "$P/state")" = running ]
c "3.2 there is no X/status file any more (base spec 0.2.0 call rule 9: the recommended top level holds proc entries, state log src)" [ ! -e "$P/status" -a ! -L "$P/status" ]
xt "3.2 'X state' as a call: the proc's" 0 '^running$' "$C" "$P" state
xt "3.2 'X status' as a call" 0 '^running$' "$C" "$P" status
xt "3.2 the agent's own status is apart (agent v0.1.1): X agent status" 0 '^idle$' "$C" "$P" agent status
xt "3.2 ... X agent state is the same" 0 '^idle$' "$C" "$P" agent state
xt "3.2 ... X/agent status (BODY/agent/.sock: argv after \"agent\")" 0 '^idle$' "$C" "$P/agent" status
xt "3.2 ... X/agent/status is a readable file (printed by rule 4)" 0 '^idle$' "$C" "$P/agent/status"
xt "3.1 agent rule 12: X ctl pause (proc rule 7, optional) is not done by this agent -> 2" E2 'ctl pause is not supported by this agent' "$C" "$P" ctl pause
xt "3.1 ... the agent's status is not touched" 0 '^idle$' "$C" "$P" agent status
xt "3.1 ... X ctl resume -> 2" E2 'ctl resume is not supported by this agent' "$C" "$P" ctl resume
xt "3.1 ... X ctl cancel -> 2 (cancel is the agent's: agent ctl cancel)" E2 'cancel, retry are "agent ctl' "$C" "$P" ctl cancel
xt "3.1 the agent's ctl has no stop: X agent ctl stop -> error" E2 '^error: usage: agent ctl pause \[-t S\] \| resume \| cancel' "$C" "$P" agent ctl stop
c "3.1 ... it is still running" [ "$(cat "$P/state")" = running ]
xt "3.3 src: last line is the source" 0 "^$S\$" "$C" "$P" src
xt "3.4 proc rule 9 (optional) X/log: a readable file, the proc's log (printed by call rule 4)" 0 "^$TS agent: up: $K/kernel/procs/$ID " "$C" "$P/log"
x "$C" "$P/log"; L1=$OUT
xt "3.4 ... X log as a call prints its last lines (proc rule 16)" 0 "^$TS agent: up: " "$C" "$P" log
c "3.4 ... (the end of the same text)" bash -c 'case "$1" in *"$0") exit 0;; esac; exit 1' "$OUT" "$L1"
xt "3.4 the kernel's own log: K/log, a readable file (kernel rule 29)" 0 "^$TS kernel: up: $K\$" "$C" "$K/log"
xt "3.4 ... and the call K log (the top kernel answers the proc calls, proc rule 4; its last lines, proc rule 16)" 0 "^$TS kernel: " "$C" "$K" log
xt "3.4 ... K kernel log -> 2 (no such kernel call, kernel rule 10)" E2 'unknown command "log"' "$C" "$K" kernel log
xt "3.1 ctl stop -> 0 (its reply, trailer and all, is out before the process ends)" 0 '' "$C" "$P" ctl stop
c "3.1 ... the process ends" waitfor '! kill -0 $PID_ 2>/dev/null'
c "3.1 ... its state file is gone with it (user 12-09 paragraph 297; it said stopping before)" [ ! -e "$P/state" ]
c "3.1 ... the kernel keeps it, stopped (kernel v0.1.4)" waitfor '"$C" "$K" kernel ls -l | grep -q "^$ID${TAB}stopped${TAB}"'
