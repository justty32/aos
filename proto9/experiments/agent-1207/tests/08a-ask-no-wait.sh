# tests/08a-ask-no-wait.sh: run.sh section 8a (running agent v0.1.3: ask does not just wait (-k, --keep-waiting)); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 8a. running agent v0.1.3: ask does not just wait (-k, --keep-waiting)"
"$C" "$P7" agent llm set "$ME/fake-llm" --fail; "$C" "$P7" agent history rm 1- >/dev/null 2>&1
s0=$(date +%s%N); x "$C" "$P7" agent ask first fails; MS=$(ms $s0); I1=$(idof)
t "8.8 llm fails -> ask (no -k, default -t 600) ends at once with 3: 'llm failed: <its stdout>'" T '^llm failed: fake-llm: told to fail \(--fail\)$'
c "8.8 ... at once ($MS ms), with the id ($I1), the last line" [ -n "$I1" -a "$MS" -lt 1500 ] && lastis "$I1"
c "8.8 ... line 2 on (English): the id stays, goes with the next round, listen <id>, or -k" bash -c 'printf "%s\n" "$0" | sed 1d | grep -q "(id $1) stopped without an answer.*it stays in the history and goes to the model again with the next message said to the agent.*agent listen $1\".*-k (--keep-waiting)"' "$OUT" "$I1"
xt "8.8 ... the sentence is in the history" 0 "^[0-9]+${TAB}user${TAB}first fails\$" "$C" "$P7" agent history ls -a
xt "8.8 ... and waits (status line 2)" 0 "^waiting: $I1 \(their round stopped: llm failed: fake-llm: told to fail" "$C" "$P7" agent status
CAP=1.5 x "$C" "$P7" agent listen "$I1"
c "8.8 ... listen on it keeps waiting (cut by our 1.5 s cap: 124, no output)" [ "$RC" = 124 -a -z "$OUT" ]
( "$C" "$P7" agent ask -k -t 15 kept one > "$W/k.out" 2>&1; echo "rc=$?" >> "$W/k.out" ) & KA=$!; BG+=("$KA")
c "8.9 ask -k: its round stops too (both ids wait)" waitfor '"$C" "$P7" agent status | grep -qE "^waiting: $I1 m[0-9]+ \(their round stopped: llm failed"'
sleep 1
c "8.9 ... but ask -k does not fail: still waiting 1 s later" [ ! -s "$W/k.out" ]
"$C" "$P7" agent llm set "$ME/fake-llm"
xt "8.9 llm fixed; the next sentence takes both along: one answer" 0 '^echo: first fails \| kept one \| wake up$' "$C" "$P7" agent ask -t 5 wake up
c "8.9 ... and the ask -k gets that answer (aoscall 0)" waitfor 'grep -q "^rc=0$" "$W/k.out" && [ "$(head -1 "$W/k.out")" = "echo: first fails | kept one | wake up" ]'
xt "8.9 ... listen <id> of the ask that failed at once answers it too" 0 '^echo: first fails \| kept one \| wake up$' "$C" "$P7" agent listen "$I1"
x "$C" "$P7" agent history ls -a
c "8.9 ... the history: the three user lines, then the one answer" [ "$(printf '%s\n' "$OUT" | cut -f2- | tr '\n\t' '| ')" = "user first fails|user kept one|user wake up|assistant echo: first fails | kept one | wake up|" ]
"$C" "$P7" agent llm set "$ME/fake-llm" --fail
s0=$(date +%s%N); x "$C" "$P7" agent ask --keep-waiting -t 1.5 long wait; MS=$(ms $s0); I2=$(idof)
t "8.10 ask --keep-waiting -t 1.5: waits to the -t, then 3 and the timeout text (taken in, its round stopped, stays)" T '^ask timed out after 1\.5s\. The message \(id m[0-9]+\) was taken in, but its round stopped without an answer \(llm failed: fake-llm: told to fail'
c "8.10 ... after about 1.5 s ($MS ms)" [ "$MS" -ge 1400 -a "$MS" -lt 3000 ]
xt "8.10 ... still in the history" 0 "^[0-9]+${TAB}user${TAB}long wait\$" "$C" "$P7" agent history ls -a
"$C" "$P7" agent llm set "$ME/fake-llm"
xt "8.10 ... answered with the next sentence" 0 '^echo: long wait \| after it$' "$C" "$P7" agent ask -t 5 after it
xt "8.10 ... listen <id> gets it" 0 '^echo: long wait \| after it$' "$C" "$P7" agent listen "$I2"
"$C" "$P7" agent llm set "$ME/fake-llm" --fail
x "$C" "$P7" agent history ls -a; NC=$(lines)
x "$C" "$P7" agent ask drop me; I3=$(idof)
t "8.11 a stopped round: ask (no -k) ends at once (3); the English also says ctl cancel drops it" T 'agent ctl cancel" before the next message \(it drops every message waiting from that round\)' 
( "$C" "$P7" agent ask -k -t 15 drop me too > "$W/kc.out" 2>&1; echo "rc=$?" >> "$W/kc.out" ) & KC=$!; BG+=("$KC")
c "8.11 ... an ask -k joins (its round stops too; both wait, idle)" waitfor '"$C" "$P7" agent status | grep -qE "^waiting: $I3 m[0-9]+ \(their round stopped: .*; agent ctl cancel drops them\)$" && [ "$(first "$P7/agent/status")" = idle ]'
xt "8.11 idle, with a stopped round's messages waiting: agent ctl cancel -> 0, drops them (user-advice 12-07, 4th round)" 0 '' "$C" "$P7" agent ctl cancel
xt "8.11 ... listen on the one that failed at once: error: cancelled" E '^error: cancelled$' "$C" "$P7" agent listen "$I3"
c "8.11 ... the waiting ask -k gets error: cancelled too (exit 1)" waitfor 'grep -q "^rc=1$" "$W/kc.out" && [ "$(head -1 "$W/kc.out")" = "error: cancelled" ]'
x "$C" "$P7" agent history ls -a
c "8.11 ... their lines left the history (back to $NC lines)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = "$1" ] && ! printf "%s\n" "$0" | grep -q "drop me"' "$OUT" "$NC"
xt "8.11 ... status: idle, no waiting line" 0 '^idle$' "$C" "$P7" agent status
c "8.11 ... (just the one line)" [ "$(lines)" = 1 ]
xt "8.11 ... cancel again: nothing left -> 1" E1 '^error: nothing to cancel: the agent is not in a round, and no stopped round' "$C" "$P7" agent ctl cancel
"$C" "$P7" agent llm set "$ME/fake-llm"
xt "8.11 ... the next sentence is answered alone (nothing rides along)" 0 '^echo: fresh start$' "$C" "$P7" agent ask -t 5 fresh start
