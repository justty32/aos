# tests/26-revive.sh: run.sh section 26 (12-09, user paragraph 295): a kernel started again after a cut-off (kill -9, no ctl stop) starts what it was running -- an agent and, inside it (as its kernel), its subagent -- with the sleeping ones; a stopped one stays stopped; never a second proc on a root whose old one is still alive (only the kernel killed): that one is left alone and stays sleeping in the registry. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 26. a kernel started again after a cut-off starts what it was running (user 12-09 paragraph 295)"

K26=$W/K26
k26() { "$ME/kernel" "$K26" > "$W/kernel26.log" 2>&1 & K26P=$!; BG+=("$K26P"); waitfor '[ -S "$K26/.sock" ]' 200; }
k26
# the agent on root $1 (procof also finds its timer proc: same AOS_PROC_SELF)
ap26() { local p; for p in $(procof "$1"); do tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null | grep -q timerproc || echo "$p"; done; }
x "$C" "$K26" kernel exec "$S"; IA=$(printf '%s\n' "$OUT" | tail -1); XA=$K26/kernel/procs/$IA
x "$C" "$K26" kernel exec "$S"; IS=$(printf '%s\n' "$OUT" | tail -1); XS=$K26/kernel/procs/$IS
x "$C" "$K26" kernel exec "$S"; IT=$(printf '%s\n' "$OUT" | tail -1); XT=$K26/kernel/procs/$IT
waitfor '[ -S "$XA/.sock" ] && [ -S "$XS/.sock" ] && [ -S "$XT/.sock" ]' 200
x "$C" "$XA" kernel exec "$S"; IB=$(printf '%s\n' "$OUT" | tail -1); XB=$XA/kernel/procs/$IB
waitfor '[ -S "$XB/.sock" ]' 200
"$C" "$K26" kernel kill "$IS" > /dev/null; "$C" "$K26" kernel sleep "$IT" > /dev/null
c "26.1 (K26: $IA running with its subagent $IB, $IS stopped, $IT sleeping)" eval 'lsl "$K26" "$IA${TAB}running${TAB}$S" && lsl "$K26" "$IS${TAB}stopped${TAB}$S" && lsl "$K26" "$IT${TAB}sleeping${TAB}$S"'
PA=$(ap26 "$XA"); PB=$(ap26 "$XB")
kill -9 "$K26P" $PA $PB 2>/dev/null
waitfor "gone $K26P && gone $PA && gone $PB" 200
c "26.1 kill -9 the kernel, the agent and its subagent (a cut-off; the agent's .sock left)" eval '[ -n "$PA" ] && [ -n "$PB" ] && [ -S "$XA/.sock" ]'
k26
c "26.2 the kernel started again: the agent it was running is running again (a new process)" waitfor '[ "$("$C" "$XA" state 2>/dev/null)" = running ] && [ -n "$(ap26 "$XA")" ] && [ "$(ap26 "$XA")" != "$PA" ]' 200
c "26.2 ... and inside it, the subagent it was running (one level down: the agent is its kernel)" waitfor '[ "$("$C" "$XB" state 2>/dev/null)" = running ]' 200
c "26.2 ... kernel ls -l: $IA running, $IS still stopped (someone stopped it), $IT woken (running)" waitfor 'lsl "$K26" "$IA${TAB}running${TAB}$S" && lsl "$K26" "$IS${TAB}stopped${TAB}$S" && lsl "$K26" "$IT${TAB}running${TAB}$S"' 100
c "26.2 ... the kernel's log says $IA was cut off and starts again" grep -q "$IA was running when this kernel was cut off: it starts again" "$K26/log"
c "26.2 ... one process each on $XA and $XB" eval '[ "$(ap26 "$XA" | wc -l)" = 1 ] && [ "$(ap26 "$XB" | wc -l)" = 1 ]'
xt "26.2 ... the agent answers" 0 '' "$C" "$XA" agent ask hello again

# only the kernel killed (the machine not turned off): its procs live on; the kernel started again starts no second one
PA=$(ap26 "$XA"); PT=$(ap26 "$XT")
kill -9 "$K26P"; waitfor "gone $K26P" 200
k26
sleep 1
c "26.3 only the kernel killed, started again: no second process on $XA or $XT (the old ones are alive)" eval '[ -n "$PA" ] && [ "$(ap26 "$XA")" = "$PA" ] && [ "$(ap26 "$XT")" = "$PT" ]'
c "26.3 ... not killed either: the old agent still answers" eval '[ "$("$C" "$XA" state)" = running ]'
c "26.3 ... the kernel's log says why; ls -l keeps $IA sleeping" eval 'grep -q "$IA did not wake: $IA is still running from before this kernel started" "$K26/log" && lsl "$K26" "$IA${TAB}sleeping${TAB}$S"'
x "$C" "$K26" kernel start "$IA"
t "26.3 ... kernel start $IA while the old one lives -> 1, says so, nothing started" E1 'still running from before this kernel started'
c "26.3 ... (still one process on $XA)" [ "$(ap26 "$XA" | wc -l)" = 1 ]
PB=$(ap26 "$XB")
kill "$PA" "$PT" 2>/dev/null; waitfor "gone $PA && gone $PT && gone $PB" 200      # the old ones end (ours); their subagent goes to sleep with its agent
"$C" "$K26" ctl stop > /dev/null 2>&1; waitfor "gone $K26P" 200
