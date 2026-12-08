# tests/06-ctl-status.sh: run.sh section 6 (running agent v0.1.1: ctl, status); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 6. running agent v0.1.1: ctl, status"
xt "6.2 agent status: idle" 0 '^idle$' "$C" "$P5" agent status
x "$C" "$P5" agent say 'slow 1.5 busy one'; IB=$(printf '%s\n' "$OUT" | tail -1)
c "6.2 state first line: busy" waitfor '[ "$(first "$P5/agent/status")" = busy ]'
x "$C" "$P5" agent listen "$IB"
c "6.2 ... back to idle" waitfor '[ "$(first "$P5/agent/status")" = idle ]'
x "$C" "$P5" agent say 'use sleep {"seconds": 1.5}'; IP=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P5" agent history ls -n 1 | grep -q "call sleep"'
s0=$(date +%s%N); x "$C" "$P5" agent ctl pause; MS=$(ms $s0)
t "6.1 agent ctl pause during a tool call -> 0" 0 ''
c "6.1 ... it answered only once it really stopped between two steps (the tool runs 1.5 s; $MS ms; user-advice 12-07)" [ "$MS" -gt 700 ]
c "6.1 ... so the status is paused already when it answers" [ "$(first "$P5/agent/status")" = paused ]
x "$C" "$P5" agent history ls -n 1; c "6.1 ... the tool finished, the model not asked yet" [ "$(printf '%s' "$OUT" | cut -f2)" = tool ]
IN='edited while paused' xt "6.1 edit history while paused" 0 '' "$C" "$P5" agent history append
xt "6.1 agent ctl resume -> 0" 0 '' "$C" "$P5" agent ctl resume
xt "6.1 ... it goes on; the edit is seen at the next model call" 0 '^echo: edited while paused$' "$C" "$P5" agent listen "$IP"
x "$C" "$P5" agent say 'slow 5 to cancel'; IC=$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ "$(first "$P5/agent/status")" = busy ]'
xt "6.1 ctl cancel -> 0" 0 '' "$C" "$P5" agent ctl cancel
xt "6.1 ... the round is dropped: listen -> error: cancelled" E '^error: cancelled$' "$C" "$P5" agent listen "$IC"
c "6.1 ... idle again" waitfor '[ "$(first "$P5/agent/status")" = idle ]' 20
x "$C" "$P5" agent history ls -a; NH=$(lines)
c "6.1 ... the cancelled sentence is not in the history" [ -z "$(printf '%s\n' "$OUT" | grep 'slow 5 to cancel')" ]
x "$C" "$P5" agent say 'use sleep {"seconds": 1}'; IC1=$(printf '%s\n' "$OUT" | tail -1); sleep 0.3
x "$C" "$P5" agent say 'slow 5 joins then cancelled'; IC2=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P5" agent history ls -a | grep -q "slow 5 joins"' 100
xt "6.1 cancel a round with a tool call and a sentence that joined it" 0 '' "$C" "$P5" agent ctl cancel
xt "6.1 ... both sentences get cancelled" E '^error: cancelled$' "$C" "$P5" agent listen "$IC1"
xt "6.1 ... (the one that joined too)" E '^error: cancelled$' "$C" "$P5" agent listen "$IC2"
x "$C" "$P5" agent history ls -a
c "6.1 ... all the round wrote is gone: both sentences, the call, the tool result (back to $NH lines)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = "$1" ] && ! printf "%s\n" "$0" | grep -q "slow 5 joins"' "$OUT" "$NH"
waitfor '[ "$(first "$P5/agent/status")" = idle ]' 100
xt "6.1 cancel when idle -> 1" E1 '^error: nothing to cancel' "$C" "$P5" agent ctl cancel
xt "6.1 pause when idle: answers at once" 0 '' "$C" "$P5" agent ctl pause
c "6.2 ... state paused" [ "$(first "$P5/agent/status")" = paused ]
x "$C" "$P5" agent say held; IH=$(printf '%s\n' "$OUT" | tail -1); sleep 0.3
c "6.1 ... a new sentence waits while paused" [ "$(first "$P5/agent/status")" = paused ]
x "$C" "$P5" agent ctl resume
xt "6.1 ... and is answered after resume" 0 '^echo: held$' "$C" "$P5" agent listen "$IH"
xt "6.1 bad ctl word -> 2" E2 '^error: usage' "$C" "$P5" agent ctl dance
x "$C" "$P5" agent say 'use sleep {"seconds": 2}'; IQ=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P5" agent history ls -n 1 | grep -q "call sleep"'
s0=$(date +%s%N); x "$C" "$P5" agent ctl pause -t 0.5; MS=$(ms $s0)
t "6.3 agent ctl pause -t 0.5 while a 2 s tool runs -> 3 (v0.1.1: the request stays), English" T '^pause timed out after 0\.5s: the agent is still inside a step .*The pause request stays'
c "6.3 ... after about 0.5 s ($MS ms), not paused yet" [ "$MS" -lt 1500 -a "$(first "$P5/agent/status")" = busy ]
c "6.3 ... the request stays: it stops between two steps later" waitfor '[ "$(first "$P5/agent/status")" = paused ]' 100
x "$C" "$P5" agent history ls -n 1; c "6.3 ... (the tool finished, the model not asked yet)" [ "$(printf '%s' "$OUT" | cut -f2)" = tool ]
"$C" "$P5" agent ctl resume
xt "6.3 ... resume: it goes on" 0 '^tool results: slept 2$' "$C" "$P5" agent listen "$IQ"
xt "6.3 pause -t 5 that can stop in time (idle) -> 0" 0 '' "$C" "$P5" agent ctl pause -t 5
c "6.3 ... paused" [ "$(first "$P5/agent/status")" = paused ]
"$C" "$P5" agent ctl resume
xt "6.3 pause -t 0 -> 2" E2 'more than 0' "$C" "$P5" agent ctl pause -t 0
xt "6.3 -t is pause's only: resume -t 1 -> 2" E2 '^error: usage: agent ctl pause \[-t S\]' "$C" "$P5" agent ctl resume -t 1
