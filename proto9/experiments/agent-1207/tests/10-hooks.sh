# tests/10-hooks.sh: run.sh section 10 (running agent v0.1.5: hooks); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, the agents and variables). Not a script of its own.
echo; echo "# 10. running agent v0.1.5: hooks"
newagent; PH=$P; : > "$W/hooklog"
xt "10.1 hook received add <target> -> name from the file name" 0 '^log-ev$' "$C" "$PH" agent hook received add "$W/h/log-ev"
xt "10.1 same name on the same event -> 1" E 'already' "$C" "$PH" agent hook received add "$W/h/log-ev"
xt "10.1 --name" 0 '^log2$' "$C" "$PH" agent hook received add --name log2 "$W/h/log-ev"
xt "10.1 -b on a non-before_ event -> 1" E 'only before_' "$C" "$PH" agent hook received add -b "$W/h/deny-word"
xt "10.1 target not callable -> 1" E 'cannot call' "$C" "$PH" agent hook received add "$W/h/none"
xt "10.1 bad event id -> 2" E 'bad event id' "$C" "$PH" agent hook 'a.b' add "$W/h/log-ev"
x sh -c "cd \"$W\" && \"$C\" \"$PH\" agent hook received add h/log-ev"
t "10.1 a relative target -> error, says use an absolute path" E '"h/log-ev" is a relative path; only absolute paths.*realpath h/log-ev'
xt "10.1 a target with :// -> error: not a unix path" E '^error: agent hook received add: "tcp://h:1" is not a unix path' "$C" "$PH" agent hook received add tcp://h:1
xt "10.2 notify: fires with the event JSON on stdin" 0 '^m1$' "$C" "$PH" agent say hello hooks
c "10.2 ... logged twice (log-ev and log2)" waitfor '[ "$(grep -c "\"event\": \"received\".*hello hooks" "$W/hooklog")" = 2 ]'
"$C" "$PH" agent hook received add "$W/h/slow-notify" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent say not waiting; s1=$(date +%s%N)
c "10.2 notify does not wait for the hook ($(( (s1-s0)/1000000 )) ms, the hook takes 3 s)" [ $(( (s1-s0)/1000000 )) -lt 1500 ]
"$C" "$PH" agent hook received rm slow-notify
newagent; PO=$P; : > "$W/seqlog"; "$C" "$PO" agent timer ls >/dev/null     # (since round 12: let its timer proc come up first, not during the timing below)
for h in seq-a seq-b; do "$C" "$PO" agent hook received add "$W/h/$h" >/dev/null; done
"$C" "$PO" agent hook done add "$W/h/seq-a" >/dev/null
s0=$(date +%s%N); xt "10.9 notify hooks in one line (v0.1.5): ask with 2 hooks on received, 1 on done (0.4 s each)" 0 '^echo: in order$' "$C" "$PO" agent ask -t 5 in order; MS=$(ms $s0)
c "10.9 ... the agent does not wait for them ($MS ms)" [ "$MS" -lt 800 ]
c "10.9 ... one at a time, in event order, on one event in ls order; each knows its event by AOS_HOOK_EVENT" waitfor '[ "$(tr "\n" "|" < "$W/seqlog")" = "received seq-a start|received seq-a end|received seq-b start|received seq-b end|done seq-a start|done seq-a end|" ]' 100
: > "$W/seqlog"
"$C" "$PO" agent hook my_ord add -t 1 "$W/h/stuck" >/dev/null; "$C" "$PO" agent hook my_ord add "$W/h/seq-b" >/dev/null
s0=$(date +%s%N); IN='{}' x "$C" "$PO" agent emit my_ord; MS=$(ms $s0)
t "10.9 emit: its hooks go in the line too; emit does not wait ($MS ms)" 0 ''
c "10.9 ... the stuck one (-t 1) is killed after 1 s and the next runs; AOS_HOOK_EVENT is the emitted name" waitfor '[ "$(tr "\n" "|" < "$W/seqlog")" = "my_ord stuck start|my_ord seq-b start|my_ord seq-b end|" ]' 100
c "10.9 ... (the stuck one's sleep is gone)" [ -z "$(pgrep -f "sleep 31")" ]
"$C" "$PO" ctl stop >/dev/null
xt "10.3 -b on before_received" 0 '^deny-word$' "$C" "$PH" agent hook before_received add -b "$W/h/deny-word"
xt "10.3 ... blocks: say -> error, the hook's reason on stdout" E '^error: not taken: the before_received hook "deny-word" blocked it: deny-word: the word is forbidden$' "$C" "$PH" agent say a forbidden thing
xt "10.3 ... ask too" E 'forbidden' "$C" "$PH" agent ask a forbidden thing
xt "10.3 ... lets others through" 0 '^echo: allowed thing$' "$C" "$PH" agent ask allowed thing
"$C" "$PH" agent hook before_tool add --blockable "$W/h/deny-echo" >/dev/null
xt "10.3 --blockable on before_tool: the reason goes to the model as the result" 0 '^tool results: blocked: deny-echo: no echo$' "$C" "$PH" agent ask 'use echo {"text": "t"}'
xt "10.3 ... other tools pass" 0 '^tool results: 3$' "$C" "$PH" agent ask 'use add {"a": 1, "b": 2}'
"$C" "$PH" agent hook before_llm add -b "$W/h/always-no" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent ask any; MS=$(ms $s0); IA=$(idof)
t "10.3 before_llm blocked: the round stops; ask (no -k) ends at once with 3: 'llm blocked: <the hook's stdout>' (v0.1.3)" T '^llm blocked: the before_llm hook "always-no" blocked it: always-no: not now$'
c "10.3 ... at once ($MS ms); the English after it: the id ($IA) stays, goes with the next round, listen <id>" bash -c '[ -n "$1" -a "$2" -lt 1500 ] && printf "%s\n" "$0" | sed 1d | grep -q "(id $1) stopped without an answer: a before_llm hook blocked the model call\. The message is not lost: it stays in the history.*agent listen $1\""' "$OUT" "$IA" "$MS"
c "10.3 ... back to idle" waitfor '[ "$(first "$PH/agent/status")" = idle ]'
xt "10.3 ... waiting (status line 2)" 0 "^waiting: $IA \(their round stopped: llm blocked: the before_llm hook \"always-no\" blocked it: always-no: not now;" "$C" "$PH" agent status
( "$C" "$PH" agent ask -k -t 15 kept too > "$W/kb.out" 2>&1; echo "rc=$?" >> "$W/kb.out" ) & KB=$!; BG+=("$KB")
c "10.3 ask -k: blocked too, but it keeps waiting" waitfor '"$C" "$PH" agent status | grep -qE "^waiting: $IA m[0-9]+ \(their round stopped: llm blocked"'
sleep 1
c "10.3 ... (nothing back 1 s later)" [ ! -s "$W/kb.out" ]
"$C" "$PH" agent hook before_llm rm always-no
xt "10.3 ... after the hook is gone, the next sentence takes them along" 0 '^echo: any \| kept too \| later$' "$C" "$PH" agent ask -t 5 later
c "10.3 ... the ask -k gets that answer" waitfor 'grep -q "^rc=0$" "$W/kb.out" && [ "$(head -1 "$W/kb.out")" = "echo: any | kept too | later" ]'
xt "10.3 ... listen on the blocked one answers the same" 0 '^echo: any \| kept too \| later$' "$C" "$PH" agent listen "$IA"
"$C" "$PH" agent hook before_received add -b -t 1 "$W/h/slowhook" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent say slow gate; s1=$(date +%s%N)
t "10.3 -t 1: a hook that times out blocks" E 'timed out after 1 s'
c "10.3 ... after about 1 s ($(( (s1-s0)/1000000 )) ms)" [ $(( (s1-s0)/1000000 )) -lt 2500 ]
"$C" "$PH" agent hook before_received rm slowhook
"$C" "$PH" agent hook before_received add --blockable --timeout 5 "$W/h/crash" >/dev/null
xt "10.3 a hook that dies blocks (no output -> a made-up reason)" E 'blocked by hook crash \(exit 3\)' "$C" "$PH" agent say crash gate
xt "10.4 hook <event> ls: name TAB kind TAB target" 0 "^crash${TAB}blockable${TAB}$W/h/crash\$" "$C" "$PH" agent hook before_received ls
xt "10.4 hook ls: events and counts only" 0 "^before_tool${TAB}2\$" "$C" "$PH" agent hook ls
c "10.4 ... one line per event (received, before_received, before_tool, new_mail: alice brings mail_notify since round 12)" [ "$(lines)" = 4 ]
xt "10.4 hook ls -a" 0 "^received${TAB}log2${TAB}notify${TAB}$W/h/log-ev\$" "$C" "$PH" agent hook ls -a
xt "10.4 hook ls --all" 0 "^before_tool${TAB}deny-echo${TAB}blockable${TAB}" "$C" "$PH" agent hook ls --all
c "10.4 ... 7 lines (alice brings deny-danger and, since round 12, mail_notify)" [ "$(lines)" = 7 ]
xt "10.5 hook <event> rm" 0 '' "$C" "$PH" agent hook before_received rm crash
xt "10.5 rm unknown -> 1" E 'no hook' "$C" "$PH" agent hook before_received rm crash
"$C" "$PH" agent hook before_received add -b --name slow-pass "$W/h/slow-pass" >/dev/null
s0=$(date +%s%N); x "$C" "$PH" agent say passed gate; MS=$(ms $s0)
t "10.3 say 'taken' = past the blockable before_received hooks: it waits for them (user-advice 12-07)" 0 '^m[0-9]+$'
c "10.3 ... about 2 s, the hook's time ($MS ms)" [ "$MS" -ge 1800 -a "$MS" -lt 4000 ]
s0=$(date +%s%N); x "$C" "$PH" agent ask -t 0.5 gated words; MS=$(ms $s0)
t "10.8 (v0.1.0) ask -t 0.5 while the before_received hooks still run -> error, withdrawn with no id (user-advice 12-07)" E 'still waiting on the before_received hooks, so it never got an id\), so it was withdrawn'
c "10.8 ... after about 0.5 s ($MS ms; the hook takes 2 s)" [ "$MS" -lt 1500 ]
sleep 2.2; x "$C" "$PH" agent history ls -a
c "10.8 ... the hook let it through later, but it was not taken in" [ -z "$(printf '%s\n' "$OUT" | grep 'gated words')" ]
"$C" "$PH" agent hook before_received rm slow-pass
newagent; PE=$P; : > "$W/hooklog"
for e in received done tool llm_failed status before_received before_tool before_llm; do "$C" "$PE" agent hook "$e" add "$W/h/log-ev" >/dev/null; done
x "$C" "$PE" agent ask 'use echo {"text": "e"}'
x "$C" "$PE" agent ask -t 5 plain
x "$C" "$PE" agent ask llmfail
t "10.6 (an ask whose llm call fails: 3 at once)" T '^llm failed: fake-llm: asked to fail \(llmfail\)$'
for e in received done tool llm_failed status before_received before_tool before_llm; do
  c "10.6 event $e fires" waitfor "grep -q '\"event\": \"$e\"' '$W/hooklog'"
done
c "10.6 done carries \"tools\": how many tool calls ran this round (v0.1.5), and pending (ours)" grep -q '"event": "done".*"tools": 1, "pending": 0' "$W/hooklog"
c "10.6 ... a round with no tool call: \"tools\": 0" waitfor "grep -q '\"event\": \"done\".*\"answer\": \"echo: [^\"]*plain\".*\"tools\": 0' '$W/hooklog'"
AB=$PE
c "10.7 every event JSON carries \"agent\": the absolute root ($AB)" jl 'len(L) > 10 and all(e.get("agent") == "'"$AB"'" for e in L)'
xt "10.7 ... usable as a root (status through it)" 0 '^(idle|busy)$' "$C" "$AB" agent status
"$C" "$PE" agent tools add "$W/t/dump" >/dev/null; "$C" "$PE" agent history rm 1-     # drop the unanswered llmfail line (its id still waits)
xt "10.7 a tool is called with its args only (no \"agent\")" 0 '^tool results: dumped$' "$C" "$PE" agent ask 'use dump {"k": 1}'
c "10.7 ... its stdin was exactly the args" [ "$(cat "$W/t/dump.out")" = '{"k": 1}' ]
SH=$W/src-h; mkdir -p "$SH/agent/hooks/received/notify"; ln -s "$ME/agent-src" "$SH/.exec"; echo "$ME/fake-llm" > "$SH/agent/llm"
ln -s "$W/h/log-ev" "$SH/agent/hooks/received/notify/log-ev"; : > "$W/hooklog"
xt "10.7 a one-shot S agent ask fires hooks too" 0 '^echo: once$' "$CX" "$SH" agent ask once
c "10.7 ... with \"agent\": null (a one-shot has no root; our choice)" waitfor 'jl "[e[\"agent\"] for e in L if e.get(\"event\") == \"received\" and e.get(\"text\") == \"once\"] == [None]"'
newagent; PS=$P
"$C" "$PS" agent hook before_received add -b "$(sockprog "$W/sk/hook-deny.sock")" >/dev/null
xt "10.10 a blockable hook over .sock: trailer 1 blocks, its reply is the reason (v0.1.5 over .sock)" E1 '^error: not taken: the before_received hook "hook-deny\.sock" blocked it: deny from sock$' "$C" "$PS" agent say anything
"$C" "$PS" agent hook before_received rm hook-deny.sock; "$C" "$PS" agent hook before_received add -b "$(sockprog "$W/sk/hook-pass.sock")" >/dev/null
xt "10.10 ... trailer 0 lets it through" 0 '^m[0-9]+$' "$C" "$PS" agent say anything
"$C" "$PS" agent hook before_received rm hook-pass.sock; "$C" "$PS" agent hook before_received add -b "$(sockprog "$W/sk/hook-crash.sock")" >/dev/null
xt "10.10 ... a .sock hook that closes with nothing (no trailer: 125) blocks too, the note is the reason" E1 '^error: not taken: the before_received hook "hook-crash\.sock" blocked it: aos: the reply from .*hook-crash\.sock ended without its closing' "$C" "$PS" agent say anything
"$C" "$PS" agent hook before_received rm hook-crash.sock
"$C" "$PS" agent llm set "$(sockprog "$W/sk/llm-fail.sock")"; x "$C" "$PS" agent ask hi; IS=$(idof)
t "10.10 an llm over .sock with trailer 1: not asked (v0.1.3 over .sock) -> ask 3, the reason as it is (two lines)" T '^llm failed: sock llm down$'
c "10.10 ... line 2 is the reason's second line; the last line is the id ($IS)" [ "$(printf '%s\n' "$OUT" | sed -n 2p)" = 'second line' ] && lastis "$IS"
xt "10.10 ... the status waiting: line puts the reason on one line" 0 "^waiting: $IS \(their round stopped: llm failed: sock llm down second line;" "$C" "$PS" agent status
"$C" "$PS" agent llm set "$(sockprog "$W/sk/llm-ok.sock")"
xt "10.10 ... an llm over .sock with trailer 0 answers (and takes the stopped one along)" 0 '^from the sock llm$' "$C" "$PS" agent ask -t 5 again
xt "10.10 ... listen on the stopped one gets it too" 0 '^from the sock llm$' "$C" "$PS" agent listen "$IS"
"$C" "$PS" ctl stop >/dev/null
SO=$W/src-sockllm; mkdir -p "$SO/agent"; ln -s "$ME/agent-src" "$SO/.exec"; echo "$(sockprog "$W/sk/llm-fail.sock")" > "$SO/agent/llm"
xt "10.10 a one-shot S agent ask whose llm fails: 1 (never 3), the reason on one line" E1 '^error: llm failed: sock llm down second line$' "$CX" "$SO" agent ask hi
c "10.10 ... (one line)" [ "$(lines)" = 1 ]
