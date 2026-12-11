# tests/12-goal.sh: run.sh section 12 (running agent v0.1.7: goal); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 12. running agent v0.1.7: goal"
newagent; PG=$P; AG=$P; : > "$W/hooklog"
for e in goal_set goal_done goal_paused; do "$C" "$PG" agent hook "$e" add "$W/h/log-ev" >/dev/null; done
x "$C" "$PG" agent goal; c "12.1 goal with none: prints nothing" [ "$RC" = 0 -a -z "$OUT" ]
xt "12.2 goal set (argv)" 0 '' "$C" "$PG" agent goal set 'finish: use goal_done {}'
xt "12.2 ... goal prints status, reminders, text" 0 '^status: active$' "$C" "$PG" agent goal
c "12.2 ... reminders: 0" bash -c "printf '%s\n' \"\$0\" | grep -qx 'reminders: 0'" "$OUT"
c "12.2 ... nudges: 3 (the default; this line is our own)" bash -c "printf '%s\n' \"\$0\" | grep -qx 'nudges: 3'" "$OUT"
c "12.2 ... total: 0, max: none (no -m: no cap; these lines are our own)" bash -c "printf '%s\n' \"\$0\" | grep -qx 'total: 0' && printf '%s\n' \"\$0\" | grep -qx 'max: none'" "$OUT"
c "12.2 ... goal_set emitted: agent, status, goal, reminders" waitfor 'jl "[(e[\"agent\"], e[\"status\"], e[\"goal\"], e[\"reminders\"], e[\"nudges\"]) for e in L] == [(\"$AG\", \"active\", \"finish: use goal_done {}\", 0, 3)]"'
xt "12.2 ... hook ls -a: done -> goal_remind (notify)" 0 "^done${TAB}goal_remind${TAB}notify${TAB}$ME/builtin/goal_remind\$" "$C" "$PG" agent hook ls -a
c "12.2 ... that one hook only (no hook on tool any more)" [ "$(printf '%s\n' "$OUT" | grep -c "$ME/builtin/")" = 1 -a -z "$(printf '%s\n' "$OUT" | grep "^tool")" ]
xt "12.2 ... goal_done shows in tools ls" 0 "^goal_done${TAB}" "$C" "$PG" agent tools ls
x "$C" "$PG" agent ask hello
c "12.3 nudged after the round; the model calls goal_done (it finds the agent by AOS_AGENT_SELF); status done" waitfor '"$C" "$PG" agent goal | grep -qx "status: done"' 200
xt "12.3 ... the reminder is in the history" 0 'goal: finish: use goal_done \{\} \(reminder 1\)' "$C" "$PG" agent history ls -a
c "12.3 ... the goal_done call succeeded (history: goal_done: ok)" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal_done: ok'" "$OUT"
c "12.3 ... that round ran a tool: done "tools": 1 -> goal remind --tools 1 put the count back to 0" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 0"'
c "12.3 ... goal_done emitted (status done)" waitfor 'jl "any(e.get(\"status\") == \"done\" and e[\"agent\"] == \"$AG\" for e in L)"'
waitfor '[ "$(first "$PG/agent/status")" = idle ]'
xt "12.4 goal clear" 0 '' "$C" "$PG" agent goal clear
x "$C" "$PG" agent hook ls; c "12.4 ... the hook is gone" [ -z "$(printf '%s\n' "$OUT" | grep -e '^done')" ]
x "$C" "$PG" agent tools ls; c "12.4 ... the tool is gone" [ -z "$(printf '%s\n' "$OUT" | grep goal_done)" ]
x "$C" "$PG" agent goal; c "12.4 ... no goal" [ -z "$OUT" ]
IN='keep going' xt "12.5 goal set (stdin), no tool use" 0 '' "$C" "$PG" agent goal set
x "$C" "$PG" agent say go
c "12.5 after 3 reminders (the default) with no progress the goal pauses" waitfor '"$C" "$PG" agent goal | grep -qx "status: paused"' 300
waitfor '[ "$(first "$PG/agent/status")" = idle ] && "$C" "$PG" agent history ls -n 1 | grep -q "goal paused"' 100
x "$C" "$PG" agent history ls -a
c "12.5 ... reminder 3 was said" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal: keep going (reminder 3)'" "$OUT"
c "12.5 ... no reminder 4" bash -c "! printf '%s\n' \"\$0\" | grep -q '(reminder 4)'" "$OUT"
c "12.5 ... one more sentence says it paused" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal paused after 3 reminders without progress: keep going'" "$OUT"
xt "12.5 ... goal shows reminders: 3" 0 '^reminders: 3$' "$C" "$PG" agent goal
c "12.5 ... goal_paused emitted (status paused, reminders 3)" waitfor 'jl "any(e.get(\"status\") == \"paused\" and e[\"reminders\"] == 3 and e[\"goal\"] == \"keep going\" for e in L)"'
"$C" "$PG" agent goal clear; x "$C" "$PG" agent history rm 1-
xt "12.6 goal set -m 3: at most 3 reminders in all (v0.1.7, part 82: 5th question b)" 0 '' "$C" "$PG" agent goal set -m 3 'step: use echo {"text": "x"}'
xt "12.6 ... goal shows max: 3" 0 '^max: 3$' "$C" "$PG" agent goal
x "$C" "$PG" agent say go
c "12.6 using a tool counts as progress (the count in a row back to 0), but it reminds all the same; at -m 3 in all it pauses" waitfor '"$C" "$PG" agent goal | grep -qx "status: paused"' 300
waitfor '[ "$(first "$PG/agent/status")" = idle ]' 100; sleep 1.5
x "$C" "$PG" agent history ls -a; N1=$(lines)
c "12.6 ... three reminders, (reminder 1), (reminder 2), (reminder 3): N counts them all (user-advice 12-07), though every round in between ran echo" [ "$(printf '%s\n' "$OUT" | grep -o '(reminder [0-9]*)' | tr '\n' ' ')" = "(reminder 1) (reminder 2) (reminder 3) " ]
c "12.6 ... the tool ran after each reminder" [ "$(printf '%s\n' "$OUT" | grep -c "${TAB}tool${TAB}echo: ok")" -ge 3 ]
c "12.6 ... one more sentence says it paused (in all)" bash -c "printf '%s\n' \"\$0\" | grep -q 'goal paused after 3 reminders in all (the most set): step:'" "$OUT"
x "$C" "$PG" agent goal
c "12.6 ... goal: total 3, reminders (in a row) 0" bash -c "printf '%s\n' \"\$0\" | grep -qx 'total: 3' && printf '%s\n' \"\$0\" | grep -qx 'reminders: 0'" "$OUT"
c "12.6 ... goal_paused emitted with total 3, max 3" waitfor 'jl "any(e.get(\"status\") == \"paused\" and e.get(\"total\") == 3 and e.get(\"max\") == 3 for e in L)"'
sleep 1; x "$C" "$PG" agent history ls -a
c "12.6 ... then the history stops growing" [ "$(lines)" = "$N1" ]
xt "12.6 goal clear" 0 '' "$C" "$PG" agent goal clear
x "$C" "$PG" agent history rm 1-
xt "12.7 goal done by hand" 0 '' "$C" "$PG" agent goal set another
xt "12.7 ... " 0 '' "$C" "$PG" agent goal done
xt "12.7 ... status done" 0 '^status: done$' "$C" "$PG" agent goal
"$C" "$PG" agent hook done rm goal_remind
xt "12.8 goal clear after someone took a hook away: still 0" 0 '' "$C" "$PG" agent goal clear
x "$C" "$PG" agent tools ls; c "12.8 ... the tool is gone" [ -z "$(printf '%s\n' "$OUT" | grep goal_done)" ]
x "$C" "$PG" agent history rm 1-
xt "12.9 goal set -n 1" 0 '' "$C" "$PG" agent goal set -n 1 just once
x "$C" "$PG" agent say go
c "12.9 ... pauses after 1 reminder" waitfor '"$C" "$PG" agent goal | grep -qx "status: paused"' 200
waitfor '[ "$(first "$PG/agent/status")" = idle ] && "$C" "$PG" agent history ls -n 1 | grep -q "goal paused"' 100
x "$C" "$PG" agent history ls -a
c "12.9 ... reminder 1, no reminder 2, then the pause sentence" bash -c "printf '%s\n' \"\$0\" | grep -q '(reminder 1)' && ! printf '%s\n' \"\$0\" | grep -q '(reminder 2)' && printf '%s\n' \"\$0\" | grep -q 'goal paused after 1 reminders'" "$OUT"
xt "12.9 goal set --nudges 5" 0 '' "$C" "$PG" agent goal set --nudges 5 later
xt "12.9 ... goal shows nudges: 5" 0 '^nudges: 5$' "$C" "$PG" agent goal
xt "12.9 -n 0 -> 2" E2 '1 or more' "$C" "$PG" agent goal set -n 0 x
xt "12.9 -m 0 -> 2" E2 '^error: agent goal set: -m must be 1 or more' "$C" "$PG" agent goal set -m 0 x
"$C" "$PG" agent goal clear
x "$C" "$PG" agent history rm 1-
xt "12.10 goal remind with no goal -> error" E '^error: no goal$' "$C" "$PG" agent goal remind
xt "12.10 goal progress is gone (v0.1.7: --tools K instead)" E '^error: agent goal: unknown command "progress"' "$C" "$PG" agent goal progress
xt "12.10 goal remind takes no other arguments" E '^error: agent goal remind: unrecognized arguments: now' "$C" "$PG" agent goal remind now
xt "12.10 ... --tools must be a number" E '^error: agent goal remind: argument --tools' "$C" "$PG" agent goal remind --tools x
"$C" "$PG" agent goal set -n 2 by hand; "$C" "$PG" agent hook done rm goal_remind     # no hook: only people remind here
rem() { waitfor '[ "$(first "$PG/agent/status")" = idle ]'; x "$C" "$PG" agent goal remind; }
rem; t "12.10 a person calls goal remind: it says the reminder (prints its id)" 0 '^m[0-9]+$'
c "12.10 ... reminders: 1" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 1"'
c "12.10 ... the reminder is in the history" waitfor '"$C" "$PG" agent history ls -a | grep -q "goal: by hand (reminder 1)"'
waitfor '[ "$(first "$PG/agent/status")" = idle ]'; x "$C" "$PG" agent goal remind --tools 2
t "12.10 goal remind --tools 2 (K > 0: progress): the count in a row back to 0, and it reminds all the same (part 82)" 0 '^m[0-9]+$'
c "12.10 ... reminders: 1 again (0, then this one), total: 2" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 1" && "$C" "$PG" agent goal | grep -qx "total: 2"'
c "12.10 ... the second says (reminder 2): N counts them all, not the ones in a row (user-advice 12-07)" waitfor '"$C" "$PG" agent history ls -a | grep -q "${TAB}user${TAB}goal: by hand (reminder 2)"'
waitfor '[ "$(first "$PG/agent/status")" = idle ]'; x "$C" "$PG" agent goal remind --tools 0; t "12.10 --tools 0 is the same as none: it reminds" 0 '^m[0-9]+$'
c "12.10 ... reminders: 2" waitfor '"$C" "$PG" agent goal | grep -qx "reminders: 2"'
rem; t "12.10 a third in a row without progress (-n 2): pauses and says so" 0 '^m[0-9]+$'
xt "12.10 ... status paused" 0 '^status: paused$' "$C" "$PG" agent goal
c "12.10 ... the pause sentence" waitfor '"$C" "$PG" agent history ls -a | grep -q "goal paused after 2 reminders without progress: by hand"'
rem; t "12.10 remind on a paused goal: nothing said, 0" 0 '^not reminded: the goal is paused$'
xt "12.10 remind --tools 1 on a paused goal: count back to 0, still paused, nothing said" 0 '^not reminded: the goal is paused$' "$C" "$PG" agent goal remind --tools 1
"$C" "$PG" agent goal set -n 5 -m 2 in all; "$C" "$PG" agent hook done rm goal_remind
rem; rem; t "12.10 goal set -n 5 -m 2: two reminders by hand" 0 '^m[0-9]+$'
rem; t "12.10 ... a third: the most in all is reached, it pauses and says so" 0 '^m[0-9]+$'
xt "12.10 ... status paused" 0 '^status: paused$' "$C" "$PG" agent goal
c "12.10 ... the pause sentence (in all)" waitfor '"$C" "$PG" agent history ls -a | grep -q "goal paused after 2 reminders in all (the most set): in all"'
waitfor '[ "$(first "$PG/agent/status")" = idle ]' 200      # the round of the pause sentence ends first (the aos command starts slower than the old caller)
IN='again' xt "12.10 goal set starts it again" 0 '' "$C" "$PG" agent goal set
xt "12.10 ... and hangs the done hook again" 0 "^goal_remind${TAB}notify" "$C" "$PG" agent hook done ls
"$C" "$PG" agent hook done rm goal_remind
x "$C" "$PG" agent ask slow 2 & SP=$!; sleep 0.3
x "$C" "$PG" agent goal remind; t "12.10 a person calls remind mid-round: not reminded, says why in English, not a failure (user-advice 12-07)" 0 '^not reminded: the agent is in a round$'
x "$C" "$PG" agent say --queue later; x "$C" "$PG" agent goal remind
t "12.10 remind with a message queued: nothing said" 0 'not reminded: 1 message\(s\) waiting'
wait "$SP"; waitfor '[ "$(first "$PG/agent/status")" = idle ]' 200
xt "12.10 ... reminders still 0" 0 '^reminders: 0$' "$C" "$PG" agent goal
"$C" "$PG" agent goal clear
IN='{}' xt "12.11 goal_done run by itself (no AOS_AGENT_SELF) -> 1" 1 'no AOS_AGENT_SELF' "$CX" "$ME/builtin/goal_done"
