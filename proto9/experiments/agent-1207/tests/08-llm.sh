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
