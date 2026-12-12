# tests/08-llm.sh: run.sh section 8 (running agent v0.1.3: llm); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 8. running agent v0.1.3: llm"
xt "8.1 agent llm: path and its argv" 0 "^$ME/fake-llm --model alice-1\$" "$C" "$P7" agent llm
xt "8.1 the argv goes with every call" 0 '^args=--model alice-1$' "$C" "$P7" agent ask show args
xt "8.1 llm set <path> [args...] (flags kept as the llm's own)" 0 '' "$C" "$P7" agent llm set "$ME/fake-llm" --model bob-2 --effort high
xt "8.1 ... printed" 0 "^$ME/fake-llm --model bob-2 --effort high\$" "$C" "$P7" agent llm
xt "8.1 ... used" 0 '^args=--model bob-2 --effort high$' "$C" "$P7" agent ask show args
xt "8.1 llm set to nothing callable -> 1" E 'cannot call' "$C" "$P7" agent llm set "$W/no-llm"
x sh -c "cd \"$ME\" && \"$C\" \"$P7\" agent llm set ./fake-llm --model rel"
t "8.1 llm set a relative path -> error, says use an absolute path" E '"\./fake-llm" is a relative path; only absolute paths are taken.*realpath \./fake-llm'
xt "8.1 llm set a path with :// -> error: not a unix path (user-advice 12-07)" E '^error: agent llm set: "http://localhost:4000/v1" is not a unix path \(it does not start with "/" and has "://"\)' "$C" "$P7" agent llm set http://localhost:4000/v1
xt "8.1 ... the llm did not change" 0 'fake-llm --model bob-2 --effort high$' "$C" "$P7" agent llm
xt "8.1 llm set -- <path> ... (a -- before the path is dropped)" 0 '' "$C" "$P7" agent llm set -- "$ME/fake-llm" --model bob-2 --effort high
xt "8.1 ... printed without it" 0 "^$ME/fake-llm --model bob-2 --effort high\$" "$C" "$P7" agent llm
xt "8.2 stdin carries the tooldefs" 0 '^tools=add,echo,fail$' "$C" "$P7" agent ask show tools
"$C" "$P7" agent hook llm_failed add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
s0=$(date +%s%N); x "$C" "$P7" agent ask badjson; MS=$(ms $s0); IB=$(idof)
t "8.3 llm prints junk -> the round stops; ask (no -k) ends at once with 3 (taken; v0.1.3): 'llm failed: <reason>'" T '^llm failed: llm reply is not \{"text", "calls"\} JSON: this is not json$'
c "8.3 ... the last line is its id ($IB)" lastis "$IB"
c "8.3 ... line 1 is just that; the English after it says the id ($IB) stays, goes with the next round, listen <id>" bash -c '[ "$(printf "%s\n" "$0" | head -1)" = "llm failed: llm reply is not {\"text\", \"calls\"} JSON: this is not json" ] && printf "%s\n" "$0" | sed 1d | grep -q "(id $1) stopped without an answer: the model call did not go through\. The message is not lost: it stays in the history and goes to the model again with the next message.*agent listen $1\" to get that answer later"' "$OUT" "$IB"
c "8.3 ... at once ($MS ms)" [ -n "$IB" -a "$MS" -lt 1500 ]
c "8.3 ... llm_failed fired" waitfor 'grep -q "\"llm_failed\"" "$W/hooklog"'
c "8.3 ... back to idle" waitfor '[ "$(first "$P7/agent/status")" = idle ]'
xt "8.3 ... status line 2 says who waits and why (ours)" 0 "^waiting: $IB \(their round stopped: llm failed: llm reply is not" "$C" "$P7" agent status
x "$C" "$P7" agent say llmfail; IF=$(printf '%s\n' "$OUT" | tail -1)
c "8.3 llm exits non-0 -> stops too (llm_failed again, reason from its stdout)" waitfor '[ "$(grep -c "\"llm_failed\".*fake-llm: asked to fail" "$W/hooklog")" = 1 ]'
CAP=2 x "$C" "$P7" agent listen "$IB"
c "8.3 ... listen keeps waiting (cut by our 2 s cap: 124, no output)" [ "$RC" = 124 -a -z "$OUT" ]
x "$C" "$P7" agent history ls -n 2
c "8.3 ... the unanswered user lines stay in the history" [ "$(printf '%s\n' "$OUT" | cut -f2- | tr '\n\t' '| ')" = "user badjson|user llmfail|" ]
NB=$(printf '%s\n' "$OUT" | head -1 | cut -f1)
IN='was junk' x "$C" "$P7" agent history set "$NB"; IN='was fail' x "$C" "$P7" agent history set $((NB+1))
xt "8.3 the next sentence takes them along: one answer for all three" 0 '^echo: was junk \| was fail \| next one$' "$C" "$P7" agent ask -t 5 next one
xt "8.3 ... listen on the first now answers" 0 '^echo: was junk \| was fail \| next one$' "$C" "$P7" agent listen "$IB"
xt "8.3 ... and the second" 0 '^echo: was junk \| was fail \| next one$' "$C" "$P7" agent listen "$IF"
xt "8.3 ... status has no waiting line now" 0 '^idle$' "$C" "$P7" agent status
c "8.3 ... (just the one line)" [ "$(lines)" = 1 ]
"$C" "$P7" agent llm set "$ME/fake-llm" --fail
s0=$(date +%s%N); x "$C" "$P7" agent ask -k -t 1 anything; MS=$(ms $s0)
t "8.3 llm set with --fail; ask -k -t 1 does not end at once: it times out -> 3, the third text (stays, goes with the next one)" T '^ask timed out after 1s\. .*round stopped without an answer \(llm failed: fake-llm: told to fail'
c "8.3 ... after the -t, about 1 s ($MS ms)" [ "$MS" -ge 900 -a "$MS" -lt 2500 ]
x "$C" "$P7" agent say then cancelled; IX=$(printf '%s\n' "$OUT" | tail -1)
waitfor '"$C" "$P7" agent status | grep -q "^waiting: .*$IX"'
x "$C" "$P7" agent history ls -a; NX=$(lines)
"$C" "$P7" agent llm set "$ME/fake-llm"
x "$C" "$P7" agent say 'slow 5 rides along'; IY=$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ "$(first "$P7/agent/status")" = busy ]'
xt "8.3 cancel the round that took the waiting ones along" 0 '' "$C" "$P7" agent ctl cancel
xt "8.3 ... the waiting ones are cancelled with it" E '^error: cancelled$' "$C" "$P7" agent listen "$IX"
x "$C" "$P7" agent history ls -a
c "8.3 ... and their lines leave the history too ($((NX - 2)) lines)" bash -c '[ "$(printf "%s\n" "$0" | grep -c .)" = "$1" ] && ! printf "%s\n" "$0" | grep -qE "anything|then cancelled|rides along"' "$OUT" "$((NX - 2))"
SF=$W/src-fail; mkdir -p "$SF/agent"; ln -s "$ME/agent-src" "$SF/.exec"; echo "$ME/fake-llm --fail" > "$SF/agent/llm"
s0=$(date +%s%N); x "$CX" "$SF" agent ask hi; MS=$(ms $s0)
t "8.3 a one-shot S agent ask whose llm fails -> exit 1 at once, 'error: ' (no next sentence can come; ours)" E1 '^error: llm failed: fake-llm: told to fail'
c "8.3 ... ($MS ms)" [ "$MS" -lt 3000 ]
x "$CX" "$SF" agent ask -k hi
t "8.3 ... -k too: a one-shot has no next round, so it still fails at once (ours)" E1 '^error: llm failed: fake-llm: told to fail'

# 8.13 agent rule 67 (user 12-12 paragraphs 461, 462): the time limit of one llm call -- 300 s by default (an eca's is
# 10800 s: section 25), agent llm timeout sets it, kept across a restart; a call over it is killed and said in X/log, the
# round stops as rule 14 says, and its words go again once with a reminder line in front (not kept in the history)
x "$C" "$K" kernel exec "$S"; I84=$(printf '%s\n' "$OUT" | tail -1); P84=$K/kernel/procs/$I84
waitfor '[ -S "$P84/.sock" ]' 200
CUT84='(the last try at this was cut off after 2 s; check what is already done before doing it again)'
xt "8.13 agent llm timeout: 300 s by default (not an eca)" 0 '^300 s \(the default\)$' "$C" "$P84" agent llm timeout
xt "8.13 llm timeout 0 -> 2, usage" E2 'usage: agent llm timeout \[<seconds> \| default\]' "$C" "$P84" agent llm timeout 0
xt "8.13 llm timeout abc -> 2" E2 'usage: agent llm timeout' "$C" "$P84" agent llm timeout abc
xt "8.13 llm timeout 2 -> 0" 0 '' "$C" "$P84" agent llm timeout 2
xt "8.13 ... printed: 2 s (set)" 0 '^2 s \(set; "agent llm timeout default" goes back to 300 s\)$' "$C" "$P84" agent llm timeout
"$C" "$P84" agent hook llm_failed add "$W/h/log-ev" > /dev/null
s0=$(date +%s%N); x "$C" "$P84" agent ask "slowonce $W/slow84 6 cut here"; MS=$(ms $s0); IC84=$(printf '%s\n' "$OUT" | tail -1)
t "8.13 a call over the limit is killed at 2 s: the round stops, ask -> 3 'llm failed: timed out after 2 s (killed ...)'" T '^llm failed: timed out after 2 s \(killed, with all it started\)$'
c "8.13 ... after about 2 s ($MS ms), not the 6 s the llm wanted" [ "$MS" -ge 1900 -a "$MS" -lt 5000 ]
c "8.13 ... X/log says it: 'llm timed out after 2 s (round $IC84): killed'" waitfor "grep -qE '^$TS agent: llm timed out after 2 s \\(round $IC84\\): killed\$' '$P84/log'" 100
c "8.13 ... llm_failed: exit 124, \"timeout\": 2 (the limit it was killed at)" waitfor "jl 'any(l.get(\"event\") == \"llm_failed\" and l.get(\"agent\") == \"$P84\" and l.get(\"exit\") == 124 and l.get(\"timeout\") == 2 for l in L)'" 100
xt "8.13 ... status: its words wait for the next message (agent rule 14)" 0 "^waiting: $IC84 \\(their round stopped: llm failed: timed out after 2 s" "$C" "$P84" agent status
x "$C" "$P84" agent ask -t 10 next after the cut
t "8.13 the next message: the cut words go again with the reminder line in front" 0 "^echo: \\(the last try at this was cut off after 2 s; check what is already done before doing it again\\)\$"
c "8.13 ... once, then the cut words and the new one" bash -c '[ "$(printf "%s\n" "$0" | grep -cF "cut off after")" = 1 ] && printf "%s\n" "$0" | sed -n 2p | grep -qx "slowonce $1/slow84 6 cut here | next after the cut"' "$OUT" "$W"
x "$C" "$P84" agent history ls -a
c "8.13 ... the reminder is only in what was sent: the history keeps the words as they were said (no user line has it)" bash -c '! printf "%s\n" "$0" | grep "${1}user${1}" | grep -qF "cut off after" && printf "%s\n" "$0" | grep -q "${1}user${1}slowonce .* 6 cut here$"' "$OUT" "$TAB"
xt "8.13 ... the round after that has no reminder" 0 '^echo: plain one$' "$C" "$P84" agent ask -t 10 plain one
xt "8.13 a round that stopped for another reason goes again without it (llmfail)" T '^llm failed: fake-llm: asked to fail' "$C" "$P84" agent ask llmfail once
"$C" "$P84" agent history set "$("$C" "$P84" agent history ls -a | grep "${TAB}llmfail once$" | cut -f1)" <<< 'was a failure'
x "$C" "$P84" agent ask -t 10 after a failure
c "8.13 ... (echo: was a failure | after a failure, no reminder)" bash -c '[ "$0" = "echo: was a failure | after a failure" ]' "$OUT"
x "$C" "$P84" agent ask "slowonce $W/slow84b 6 cut before a restart"; IR84=$(printf '%s\n' "$OUT" | tail -1)
t "8.13 cut again (-> 3), then the agent is stopped and started again" T '^llm failed: timed out after 2 s'
xt "8.13 (kernel kill)" 0 '' "$C" "$K" kernel kill "$I84"
waitfor 'lsl "$K" "$I84${TAB}stopped${TAB}$S"' 200; "$C" "$K" kernel start "$I84" > /dev/null; waitfor '[ -S "$P84/.sock" ]' 200
xt "8.13 ... the limit is kept across the restart (save.json): 2 s (set)" 0 '^2 s \(set;' "$C" "$P84" agent llm timeout
x "$C" "$P84" agent ask -t 10 after the restart
t "8.13 ... and the cut mark too: the next message still carries the reminder, once" 0 "^echo: \\(the last try at this was cut off after 2 s;"
c "8.13 ... (once)" [ "$(printf '%s\n' "$OUT" | grep -cF 'cut off after')" = 1 ]
xt "8.13 ... listen on the cut one gets that answer" 0 '^echo: \(the last try' "$C" "$P84" agent listen "$IR84"
xt "8.13 llm timeout default -> 0; 300 s again" 0 '' "$C" "$P84" agent llm timeout default
xt "8.13 ... (printed)" 0 '^300 s \(the default\)$' "$C" "$P84" agent llm timeout
"$C" "$K" kernel rm --kill "$I84" > /dev/null
S84=$W/src84; mkdir -p "$S84/agent"; ln -s "$ME/agent-src" "$S84/.exec"; echo "$ME/fake-llm" > "$S84/agent/llm"; echo 42 > "$S84/agent/llm-timeout"
x "$C" "$K" kernel exec "$S84"; I84=$(printf '%s\n' "$OUT" | tail -1); P84=$K/kernel/procs/$I84
waitfor '[ -S "$P84/.sock" ]' 200
xt "8.13 a source can give it: S/agent/llm-timeout (one line, seconds) -> 42 s" 0 '^42 s \(set;' "$C" "$P84" agent llm timeout
"$C" "$K" kernel rm --kill "$I84" > /dev/null
