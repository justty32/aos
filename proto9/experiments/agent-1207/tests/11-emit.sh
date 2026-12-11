# tests/11-emit.sh: run.sh section 11 (running agent v0.1.6: emit); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 11. running agent v0.1.6: emit"
newagent; PM=$P; : > "$W/hooklog"
xt "11.1 a hook on any valid id (not only the eight)" 0 '^log-ev$' "$C" "$PM" agent hook my_event add "$W/h/log-ev"
xt "11.1 ... so a typo (recieved) is taken too" 0 '^log-ev$' "$C" "$PM" agent hook recieved add "$W/h/log-ev"
IN='{"x": 1}' xt "11.2 emit my_event (content on stdin) -> 0" 0 '' "$C" "$PM" agent emit my_event
c "11.2 ... the hook got the content as is (no \"agent\" added)" waitfor 'grep -qx "{\"x\": 1}" "$W/hooklog"'
IN='plain words, not JSON' xt "11.2 non-JSON content goes as is too" 0 '' "$C" "$PM" agent emit my_event
c "11.2 ... (logged)" waitfor 'grep -qx "plain words, not JSON" "$W/hooklog"'
xt "11.3 emit a built-in name -> 1, the reason on stdout" E 'cannot emit "received": the 12 built-in' "$C" "$PM" agent emit received
N=0; for e in received done tool llm_failed status cancelled started parked llm before_received before_tool before_llm; do "$C" "$PM" agent emit "$e" </dev/null 2>&1 | head -1 | grep -q '^error: ' || N=$((N+1)); done
c "11.3 ... none of the 12 can be emitted (agent rule 19: cancelled, started, parked, llm too)" [ "$N" = 0 ]
xt "11.3 emit before_anything -> 1" E 'before_ events cannot be emitted' "$C" "$PM" agent emit before_custom
xt "11.3 a bad event id -> 2" E 'bad event id' "$C" "$PM" agent emit 'a.b'
xt "11.3 emit ls -> 2" E 'cannot be called "ls"' "$C" "$PM" agent emit ls
xt "11.4 nobody hooked -> still 0" 0 '' "$C" "$PM" agent emit nobody_here
"$C" "$PM" agent hook slow_ev add "$W/h/slow-notify" >/dev/null
s0=$(date +%s%N); x "$C" "$PM" agent emit slow_ev; MS=$(ms $s0)
c "11.4 emit does not wait for the hooks ($MS ms, the hook takes 3 s)" [ "$RC" = 0 -a "$MS" -lt 1500 ]
xt "11.5 -b on a new non-before_ event -> 1" E 'only before_' "$C" "$PM" agent hook my_event add -b "$W/h/deny-word"
xt "11.5 before_ names are kept for the built-in: -b on before_custom -> error listing the ones there (v0.1.5)" E '^error: "before_custom" is not a built-in before_ event.*: before_received before_tool before_llm$' "$C" "$PM" agent hook before_custom add -b "$W/h/always-no"
xt "11.5 ... without -b too" E 'not a built-in before_ event' "$C" "$PM" agent hook before_custom add "$W/h/log-ev"
x "$C" "$PM" agent hook ls; c "11.5 ... nothing hung there" [ -z "$(printf '%s\n' "$OUT" | grep before_custom)" ]
"$C" "$PM" agent tools add "$W/t/emitter" >/dev/null; "$C" "$PM" agent hook from_tool add "$W/h/log-ev" >/dev/null
xt "11.6 the agent's own tool can emit (through AOS_AGENT_SELF)" 0 '^tool results: emitted$' "$C" "$PM" agent ask 'use emitter {}'
c "11.6 ... the hook got it" waitfor 'grep -qx "{\"from\": \"tool\"}" "$W/hooklog"'
mkdir -p "$F/agent/hooks/my_ev/notify"; ln -s "$W/h/log-ev" "$F/agent/hooks/my_ev/notify/log-ev"
xt "11.7 a source folder can hook a new event too" 0 "^my_ev${TAB}log-ev${TAB}notify" "$CX" "$F" agent hook ls -a
