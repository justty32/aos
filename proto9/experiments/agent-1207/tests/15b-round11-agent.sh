# tests/15b-round11-agent.sh: run.sh section 15, second half (from 15.5; split off tests/15-round11.sh 12-09, the 300-line limit): agent 0.2.0 (rule 12, started, before_tool changing the args, rounds, parked, retry, ids, --from, stopped while callers wait), tools-call, agent source 0.2.0; sourced by run.sh right after 15-round11.sh, it goes on from the state that one left. Not a script of its own.
# --- agent 0.2.0 ---
xt "15.5 agent rule 12: X ctl pause -> 2, one line of English, nothing done" E2 '^error: ctl pause is not supported by this agent; "agent ctl pause" is a different thing$' "$C" "$PH" ctl pause
xt "15.5 ... X ctl resume -> 2" E2 'ctl resume is not supported by this agent' "$C" "$PH" ctl resume
c "15.5 ... X/state unchanged, the agent idle" [ "$(cat "$PH/state")" = running -a "$(ast "$PH")" = idle ]
xt "15.5 agent rule 15 / llm rule 7: keys of the reply the agent does not know are left alone (usage, mood)" 0 '^echo: extrakeys please$' "$C" "$PH" agent ask extrakeys please
"$C" "$PH" agent hook llm_failed add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
x "$C" "$PH" agent ask llmfail now; IF15=$(printf '%s\n' "$OUT" | tail -1)
c "15.5 agent rule 16: llm_failed carries the llm's exit: 1" waitfor "jl 'any(e.get(\"event\") == \"llm_failed\" and e.get(\"exit\") == 1 for e in L)'"
"$C" "$PH" agent ctl cancel >/dev/null
cp "$ME/fake-llm" "$W/llm-gone"; "$C" "$PH" agent llm set "$W/llm-gone" >/dev/null; rm "$W/llm-gone"
x "$C" "$PH" agent ask hi again
t "15.5 ... an llm that cannot be called (not there) -> the round stops (3)" T 'llm failed: .*llm-gone: no such file'
c "15.5 ... llm_failed with exit null" waitfor "jl 'any(e.get(\"event\") == \"llm_failed\" and \"exit\" in e and e[\"exit\"] is None and \"llm-gone\" in e.get(\"reason\", \"\") for e in L)'"
"$C" "$PH" agent ctl cancel >/dev/null; "$C" "$PH" agent llm set "$ME/fake-llm" >/dev/null
x "$C" "$PH" agent ask badjson; "$C" "$PH" agent ctl cancel >/dev/null
c "15.5 ... a reply that is not {text, calls}: exit 0" waitfor "jl 'any(e.get(\"event\") == \"llm_failed\" and e.get(\"exit\") == 0 for e in L)'"
"$C" "$PH" agent llm set "$ME/fake-llm" --fail >/dev/null; x "$C" "$PH" agent ask hi; "$C" "$PH" agent ctl cancel >/dev/null; "$C" "$PH" agent llm set "$ME/fake-llm" >/dev/null
c "15.5 ... no automatic retry: the llm was asked once for that round (one llm_failed)" bash -c '[ "$(grep -c "\"event\": \"llm_failed\"" "$0")" = 4 ]' "$W/hooklog"
"$C" "$PH" agent tools add --name echo2 --desc - "$ME/tools/echo" <<< 'An echo with my own words.' >/dev/null
xt "15.5 agent rule 18: tools ls -j: one tooldef JSON a line, as sent to the model" 0 '^\{"name": "echo2", "description": "An echo with my own words\.", "inputSchema": ' "$C" "$PH" agent tools ls -j
c "15.5 ... every line is a tooldef (name, description, inputSchema)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert L and all(set(t) == {"name","description","inputSchema"} for t in L), L; assert {t["name"] for t in L} == {"echo","add","echo2"}' "$OUT"
xt "15.5 ... S agent tools ls -j (agent rule 18)" 0 '^\{"name": "add", ' "$CX" "$S" agent tools ls -j
c "15.5 ... (two lines: add, echo)" [ "$(lines)" = 2 ]
for ev in started parked llm; do xt "15.5 agent rules 19-21, 30, 41: emit $ev -> 1 (a built-in name)" E1 "cannot emit \"$ev\": the 12 built-in events" "$C" "$PH" agent emit "$ev"; done
xt "15.5 ... hook on llm (rule 41; the usage section is round 12): it can be hung (the agent does not fire it yet)" 0 '' "$C" "$PH" agent hook llm add "$W/h/log-ev"

# started (agent rule 21)
SST=$W/src-started; mkdir -p "$SST/agent/hooks/started/notify"; ln -s "$ME/agent-src" "$SST/.exec"; echo "$ME/fake-llm" > "$SST/agent/llm"
cat > "$SST/agent/hooks/started/notify/note" <<EOF
#!/bin/sh
# note: started hook of a source: keeps the event JSON and AOS_HOOK_EVENT in $W/started.log
e=\$(cat); printf '%s %s\n' "\$AOS_HOOK_EVENT" "\$e" >> "$W/started.log"
EOF
chmod +x "$SST/agent/hooks/started/notify/note"
newagent "$SST"; PST=$P; IST=$ID
c "15.5 agent rule 21: started fires on the first start: {\"agent\", \"init\": true}, AOS_HOOK_EVENT=started (the source's hook gets it)" waitfor '[ "$(cat "$W/started.log" 2>/dev/null)" = "started {\"event\": \"started\", \"agent\": \"$PST\", \"init\": true}" ]'
"$C" "$K" kernel kill "$IST"; "$C" "$K" kernel start "$IST"
c "15.5 ... and on every start again (kernel start): init false" waitfor '[ "$(sed -n 2p "$W/started.log")" = "started {\"event\": \"started\", \"agent\": \"$PST\", \"init\": false}" ]'
"$C" "$K" kernel sleep "$IST"; echo 'not json' > "$PST/agent/save.json"; "$C" "$K" kernel wake "$IST"
c "15.5 ... wake with nothing readable kept: from the source again, init true" waitfor '[ "$(sed -n 3p "$W/started.log" | grep -c "\"init\": true")" = 1 ]'
c "15.5 ... (the hook can call back: the agent answers it)" bash -c '"$0" "$1" agent status | head -1 | grep -qx idle' "$C" "$PST"
: > "$W/started.log"; "$CX" "$SST" agent ask one-shot >/dev/null
c "15.5 ... a one-shot S agent ask fires no started (agent rule 21)" [ ! -s "$W/started.log" ]

# before_tool -b can change the args (agent rules 22-25)
newagent; PB=$P
cat > "$W/h/rw-args" <<EOF
#!/bin/sh
# rw-args: blockable before_tool hook: keeps its stdin in $W/rw.in, changes the args to {"name": "changed-by-hook"}
cat > "$W/rw.in"; echo '{"args": {"name": "changed-by-hook"}}'
EOF
cat > "$W/h/rw-second" <<EOF
#!/bin/sh
# rw-second: blockable before_tool hook after rw-args: keeps its stdin in $W/rw2.in, lets it through unchanged (prints nothing)
cat > "$W/rw2.in"
EOF
printf '#!/bin/sh\n# rw-junk: blockable before_tool hook that prints something else\ncat >/dev/null; echo "I looked at it"\n' > "$W/h/rw-junk"
chmod +x "$W/h/rw-args" "$W/h/rw-second" "$W/h/rw-junk"
"$C" "$PB" agent tools add "$W/t/dump" >/dev/null
"$C" "$PB" agent hook before_tool add -b "$W/h/rw-args" >/dev/null; "$C" "$PB" agent hook before_tool add -b "$W/h/rw-second" >/dev/null
"$C" "$PB" agent hook before_tool add "$W/h/log-ev" >/dev/null; "$C" "$PB" agent hook tool add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
xt "15.5 agent rule 22: a -b hook on before_tool prints {\"args\": {...}}: let through, the args changed" 0 '^tool results: dumped$' "$C" "$PB" agent ask 'use dump {"name": "orig"}'
c "15.5 ... the tool got the changed args" [ "$(cat "$W/t/dump.out")" = '{"name": "changed-by-hook"}' ]
c "15.5 ... the first -b hook got {agent, name, id, args} (no orig_args yet)" python3 -c 'import json,sys; e=json.load(open(sys.argv[1])); assert e["agent"]==sys.argv[2] and e["name"]=="dump" and e["args"]=={"name":"orig"} and "orig_args" not in e and e["id"], e' "$W/rw.in" "$PB"
c "15.5 ... the next one got the changed args and orig_args (rule 22)" python3 -c 'import json,sys; e=json.load(open(sys.argv[1])); assert e["args"]=={"name":"changed-by-hook"} and e["orig_args"]=={"name":"orig"}, e' "$W/rw2.in"
c "15.5 ... the notify hook on before_tool got the args before the change" waitfor "jl 'any(e.get(\"event\") == \"before_tool\" and e.get(\"args\") == {\"name\": \"orig\"} for e in L)'"
c "15.5 ... the event tool: args = the changed ones, orig_args = the model's, ok, exit, result (rule 24)" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"args\") == {\"name\": \"changed-by-hook\"} and e.get(\"orig_args\") == {\"name\": \"orig\"} and e.get(\"ok\") is True and e.get(\"exit\") == 0 and e.get(\"result\") == \"dumped\" and e.get(\"name\") == \"dump\" for e in L)'"
x "$C" "$PB" agent history ls -j -a
c "15.5 ... the history keeps the model's own args (the model does not know)" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; c=[x for x in L if x.get("calls")][0]["calls"][0]; assert c["args"]=={"name":"orig"}, c; assert [x for x in L if x["role"]=="tool"][0]["text"]=="dumped"' "$OUT"
"$C" "$PB" agent hook before_tool rm rw-args >/dev/null; "$C" "$PB" agent hook before_tool add -b "$W/h/rw-junk" >/dev/null
xt "15.5 ... a -b hook that prints something else: let through, unchanged (rule 22)" 0 '^tool results: dumped$' "$C" "$PB" agent ask 'use dump {"name": "again"}'
c "15.5 ... the tool got the model's args" [ "$(cat "$W/t/dump.out")" = '{"name": "again"}' ]
c "15.5 ... a warning line in X/log, not told to the model" grep -qE "^$TS agent: before_tool hook rw-junk printed something other than \\{\"args\": \\{\\.\\.\\.\\}\\}; ignored it\$" "$PB/log"
"$C" "$PB" agent hook before_tool rm rw-junk >/dev/null; cp "$W/h/rw-args" "$W/h/rw-gone"; "$C" "$PB" agent hook before_tool add -b "$W/h/rw-gone" >/dev/null; rm "$W/h/rw-gone"
xt "15.5 agent rule 25: a -b before_tool hook that cannot be started: no change, let through" 0 '^tool results: dumped$' "$C" "$PB" agent ask 'use dump {"name": "third"}'
c "15.5 ... (the model's args)" [ "$(cat "$W/t/dump.out")" = '{"name": "third"}' ]

# round, parked, retry, ids (agent rules 29-34)
newagent; PR=$P; IRR=$ID
xt "15.5 agent rule 29: the llm's stdin has \"round\": the sentences of this round" 0 '^round=\[\{"id": "m1", "text": "show round"\}\]$' "$C" "$PR" agent ask show round
x "$C" "$PR" agent history ls -j -n 1
c "15.5 agent rule 33: the round's last assistant entry carries \"ids\"" python3 -c 'import json,sys; e=json.loads(sys.argv[1]); assert e["role"]=="assistant" and e["ids"]==["m1"], e' "$OUT"
"$C" "$PR" agent hook parked add "$W/h/log-ev" >/dev/null; "$C" "$PR" agent hook llm_failed add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
x "$C" "$PR" agent ask parkuntil "$W/park.ok"; IP1=$(printf '%s\n' "$OUT" | tail -1)
t "15.5 agent rule 30: the llm exits 3 -> the round is parked; ask (no -k) ends at once with 3" T '^fake-llm: taken, no answer until .*park\.ok is there \(parkuntil\)$'
c "15.5 ... the reason as it is (the llm's stdout), says it is parked and will not go with the next one, listen <id>; the last line is the id" bash -c 'printf "%s\n" "$0" | grep -q "the round is parked: the message stays in the history, and it will not go along with the next message" && printf "%s\n" "$0" | grep -qF "agent listen $1" && [ "$(printf "%s\n" "$0" | tail -1)" = "$1" ]' "$OUT" "$IP1"
c "15.5 ... the event parked {agent, ids, reason}; no llm_failed" waitfor "jl 'any(e.get(\"event\") == \"parked\" and e.get(\"ids\") == [\"$IP1\"] and e.get(\"agent\") == \"$PR\" and \"parkuntil\" in e.get(\"reason\", \"\") for e in L) and not any(e.get(\"event\") == \"llm_failed\" for e in L)'"
xt "15.5 ... idle; status says parked (our line)" 0 "^idle\$" "$C" "$PR" agent status
c "15.5 ... (parked: $IP1 ...)" has "parked: $IP1 (the model took the round, no answer yet: fake-llm: taken, no answer until $W/park.ok is there (parkuntil); agent ctl retry reruns it)"
xt "15.5 ... the next message is a round of its own (not merged with the parked one)" 0 '^echo: ' "$C" "$PR" agent ask next one
x "$C" "$PR" agent ask -t 5 parkuntil "$W/park2.ok"; IP2=$(printf '%s\n' "$OUT" | tail -1)
t "15.5 ... a second parked round (any number at once)" T 'parkuntil'
x "$C" "$PR" agent status; c "15.5 ... two parked lines" [ "$(printf '%s\n' "$OUT" | grep -c '^parked: ')" = 2 ]
CAP=1 x "$C" "$PR" agent listen "$IP1"; c "15.5 ... listen waits (cut by our 1 s cap)" [ "$RC" = 124 ]
xt "15.5 agent rule 31: ctl retry <id> of one that is not stopped -> 1" E1 'nothing to retry: m1 is not in a stopped round' "$C" "$PR" agent ctl retry m1
xt "15.5 ... ctl retry <unknown id> -> 1" E1 'not in a stopped round \(no such id\)' "$C" "$PR" agent ctl retry m99
touch "$W/park.ok"
xt "15.5 ... ctl retry <id> -> 0, put back (not waited for)" 0 '' "$C" "$PR" agent ctl retry "$IP1"
xt "15.5 ... listen <id> gets the answer of the round run again" 0 "^echo: parkuntil $W/park.ok\$" "$C" "$PR" agent listen "$IP1"
x "$C" "$PR" agent status; c "15.5 ... only the other one is still parked" [ "$(printf '%s\n' "$OUT" | grep -c '^parked: ')" = 1 ] && has "$(printf '%s\n' "$OUT" | grep "^parked: $IP2 ")"
x "$C" "$PR" agent history ls -j -a
c "15.5 agent rule 33: answered late, the assistant entry carries its ids ([$IP1])" python3 -c 'import json,sys; L=[json.loads(l) for l in sys.argv[1].splitlines()]; assert any(x["role"]=="assistant" and x.get("ids")==[sys.argv[2]] for x in L), L' "$OUT" "$IP1"
"$C" "$K" kernel kill "$IRR"; "$C" "$K" kernel start "$IRR"
xt "15.5 agent rule 34: after kill and start the parked round is still parked" 0 "^parked: $IP2 " "$C" "$PR" agent status
touch "$W/park2.ok"
xt "15.5 ... ctl retry (no id) -> 0" 0 '' "$C" "$PR" agent ctl retry
xt "15.5 ... listen <id> still works after the restart" 0 "^echo: parkuntil $W/park2.ok\$" "$C" "$PR" agent listen "$IP2"
xt "15.5 ... ctl retry with nothing stopped -> 1" E1 'nothing to retry: no round has stopped or been parked' "$C" "$PR" agent ctl retry
x "$C" "$PR" agent ask -t 5 llmfail here; IL=$(printf '%s\n' "$OUT" | tail -1)
"$C" "$PR" agent history ls -a | grep -q 'llmfail here'
"$C" "$PR" agent history set "$("$C" "$PR" agent history ls -a | grep "${TAB}llmfail here$" | cut -f1)" <<< 'fixed now'
xt "15.5 ... ctl retry also reruns a round whose llm call failed (rule 31), alone" 0 '' "$C" "$PR" agent ctl retry "$IL"
xt "15.5 ... (its answer)" 0 '^echo: fixed now$' "$C" "$PR" agent listen "$IL"
x "$C" "$PR" agent ask -t 5 park this; IP3=$(printf '%s\n' "$OUT" | tail -1)
"$C" "$PR" agent hook cancelled add "$W/h/log-ev" >/dev/null
xt "15.5 agent rule 32: ctl cancel (no id) drops a parked round too" 0 '' "$C" "$PR" agent ctl cancel
c "15.5 ... cancelled with its id; listen -> 1 cancelled" waitfor "jl 'any(e.get(\"event\") == \"cancelled\" and e.get(\"ids\") == [\"$IP3\"] for e in L)'"
xt "15.5 ... (listen)" E1 '^error: cancelled$' "$C" "$PR" agent listen "$IP3"
x "$C" "$PR" agent ask -t 5 park this too; IP4=$(printf '%s\n' "$OUT" | tail -1)
xt "15.5 ... ctl cancel <id> drops the parked one with that id" 0 '' "$C" "$PR" agent ctl cancel "$IP4"
xt "15.5 ... nothing parked now" 0 '^idle$' "$C" "$PR" agent status
c "15.5 ... (one line)" [ "$(lines)" = 1 ]
mkfifo "$W/chat15.in"; ( "$C" "$PR" agent chat < "$W/chat15.in" > "$W/chat15.out"; echo "rc=$?" >> "$W/chat15.out" ) &
exec 7> "$W/chat15.in"; echo "parkuntil $W/park3.ok" >&7
waitfor 'grep -q "^(parked: " "$W/chat15.out"'
echo "and then this" >&7; waitfor 'grep -q "^echo: " "$W/chat15.out"'; exec 7>&-
waitfor 'grep -q "^rc=" "$W/chat15.out"'
c "15.5 agent rule 30: chat prints (parked: <reason>), the next line is a round of its own" bash -c 'sed -n 1p "$0" | grep -q "^(parked: fake-llm: taken, no answer until" && sed -n 2p "$0" | grep -q "^echo: parkuntil .* | and then this$\|^echo: and then this$"' "$W/chat15.out"
c "15.5 ... chat ends with 3, the last line the parked one's id (rules 4, 6)" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && tail -2 "$0" | head -1 | grep -qx "m[0-9]*"' "$W/chat15.out"
"$C" "$PR" agent ctl cancel >/dev/null

# --from (agent rules 35-37)
newagent; PF=$P
"$C" "$PF" agent hook received add "$W/h/log-ev" >/dev/null; "$C" "$PF" agent hook before_received add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
xt "15.5 agent rule 35: say --from <abs root> -> 0" 0 '^m1$' "$C" "$PF" agent say --from /some/agent/root hi from there
x sh -c "cd \"$W\" && \"$C\" \"$PF\" agent say --from rel/x hi"; t "15.5 ... --from <relative> -> 2" E2 'is a relative path'
xt "15.5 ... --from x://y -> 1 (not a unix path)" E1 'is not a unix path' "$C" "$PF" agent say --from x://y hi
xt "15.5 agent rule 37: ask --from: the llm sees it in the history entry" 0 '^from=/other/root$' "$C" "$PF" agent ask --from /other/root show from
xt "15.5 ... and in \"round\"" 0 '^round=\[\{"id": "m3", "text": "show round", "from": "/third/root"\}\]$' "$C" "$PF" agent ask --from /third/root show round
x "$C" "$PF" agent history ls -a
c "15.5 ... history ls prints from after the role" has "1${TAB}user (from /some/agent/root)${TAB}hi from there"
x "$C" "$PF" agent history ls -j -n 2
c "15.5 ... history ls -j has \"from\"" python3 -c 'import json,sys; e=json.loads(sys.argv[1].splitlines()[0]); assert e=={"role":"user","text":"show round","from":"/third/root"}, e' "$OUT"
c "15.5 ... received and before_received carry \"from\"" waitfor "jl 'any(e.get(\"event\") == \"received\" and e.get(\"from\") == \"/some/agent/root\" for e in L) and any(e.get(\"event\") == \"before_received\" and e.get(\"from\") == \"/some/agent/root\" for e in L)'"
xt "15.5 ... no --from, no from (agent rule 37)" 0 '^from=None$' "$C" "$PF" agent ask show from
printf 'show from\n' | "$C" "$PF" agent chat --from /chat/root > "$W/chatfrom.out"
c "15.5 ... chat --from: for every line it reads" [ "$(cat "$W/chatfrom.out")" = "from=/chat/root" ]
cat > "$W/t/sayto" <<EOF
#!/bin/sh
# sayto: tool (one file): says its "text" to the agent in $W/sayto.target with aos req; the tool gives --from \$AOS_AGENT_SELF itself
if [ "\$1" = tooldef ]; then
  echo '{"name": "sayto", "description": "Say to another agent.", "inputSchema": {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}}'; exit 0
fi
t=\$(python3 -c 'import json,sys; print(json.load(sys.stdin)["text"])'); "$AOSD/aos" req "\$(cat $W/sayto.target)" agent ask --from "\$AOS_AGENT_SELF" "\$t"
EOF
chmod +x "$W/t/sayto"; echo "$PF" > "$W/sayto.target"
"$C" "$PB" agent tools add "$W/t/sayto" >/dev/null
xt "15.5 agent rule 36: a tool of agent B asks agent F (aos req; the tool gives --from itself)" 0 '^tool results: from=' "$C" "$PB" agent ask 'use sayto {"text": "show from"}'
c "15.5 ... the tool gives --from \$AOS_AGENT_SELF itself: F saw B as the sender" has "tool results: from=$PB"
x env AOS_AGENT_SELF=/me/myself "$C" "$PF" agent ask --from /given/one hi; x "$C" "$PF" agent history ls -n 2
c "15.5 ... a --from given is kept as it is" bash -c 'printf "%s\n" "$0" | grep -q "(from /given/one)"' "$OUT"
x env AOS_AGENT_SELF=/me/myself "$C" "$PF/agent" ask hi; x "$C" "$PF" agent history ls -n 2
c "15.5 ... nothing is added any more (X/agent ask with AOS_AGENT_SELF set): no from" bash -c '! printf "%s\n" "$0" | grep -q "(from /me/myself)"' "$OUT"

# stopped while callers wait (agent rules 26, 43-50)
newagent; PW=$P; IW=$ID
"$C" "$PW" agent tools add "$ME/tools/sleep" >/dev/null
( "$C" "$PW" agent ask 'use sleep {"seconds": 20}' > "$W/w1.out"; echo "rc=$?" >> "$W/w1.out" ) &
waitfor '[ "$(ast "$PW")" = busy ]'
( "$C" "$PW" agent ask -k --queue queued one > "$W/w2.out"; echo "rc=$?" >> "$W/w2.out" ) &
sleep 0.5      # (round 12: so the ask -k is surely m2 and the chat line m3 on a loaded machine)
( "$C" "$PW" agent listen m1 > "$W/w3.out"; echo "rc=$?" >> "$W/w3.out" ) &
mkfifo "$W/chatw.in"; ( "$C" "$PW" agent chat < "$W/chatw.in" > "$W/w4.out"; echo "rc=$?" >> "$W/w4.out" ) &
exec 6> "$W/chatw.in"; echo "chat line" >&6
waitfor '[ "$("$C" "$PW" agent history ls -a | grep -c "")" -ge 2 ]'; sleep 0.3
xt "15.5 kernel kill with an ask, an ask -k --queue, a listen and a chat waiting" 0 '' "$C" "$K" kernel kill "$IW"
exec 6>&-
waitfor '[ -n "$(tail -1 "$W/w1.out" 2>/dev/null | grep rc=)" -a -n "$(tail -1 "$W/w2.out" 2>/dev/null | grep rc=)" -a -n "$(tail -1 "$W/w4.out" 2>/dev/null | grep rc=)" ]' 100
c "15.5 agent rule 44: the ask still waiting -> 3 'agent stopped. The message (id m1) is kept ...', the last line its id" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && head -1 "$0" | grep -qF "agent stopped. The message (id m1) is kept: it will be answered after the agent is started again. Use \"$1 agent listen m1\" to get the answer then." && [ "$(tail -2 "$0" | head -1)" = m1 ]' "$W/w1.out" "$PW"
c "15.5 ... the ask -k still in the queue -> 3 too (rule 44)" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && [ "$(tail -2 "$0" | head -1)" = m2 ]' "$W/w2.out"
c "15.5 agent rule 43: the listen -> 1, agent stopped" [ "$(cat "$W/w3.out")" = "$(printf 'error: agent stopped\nrc=1')" ]
c "15.5 agent rule 47: the chat waiting for its line's answer -> 3, the last line its id (rule 48)" bash -c '[ "$(tail -1 "$0")" = rc=3 ] && grep -q "^agent stopped. The message (id m3) is kept" "$0" && [ "$(tail -2 "$0" | head -1)" = m3 ]' "$W/w4.out"
"$C" "$K" kernel start "$IW"
xt "15.5 agent rule 26: started again: idle, the three kept (they go with the next message)" 0 '^idle$' "$C" "$PW" agent status
c "15.5 ... (waiting: m1 m2 m3)" bash -c 'printf "%s\n" "$0" | grep -q "^waiting: m1 m2 m3 \|^waiting: m1 m3 m2 "' "$OUT"
x "$C" "$PW" agent history ls -a
c "15.5 ... in the history: the ask, the queued one, the chat line" bash -c 'printf "%s\n" "$0" | grep -q "queued one" && printf "%s\n" "$0" | grep -q "chat line"' "$OUT"
xt "15.5 ... the next message takes them along" 0 '^echo: ' "$C" "$PW" agent ask -t 15 and now
xt "15.5 ... listen m2 after the restart gets that answer (agent rule 34)" 0 '^echo: .*queued one' "$C" "$PW" agent listen m2

# tools-call (extension tools-call 0.1.0)
newagent; PT=$P
"$C" "$PT" agent tools add "$ME/tools/sleep" >/dev/null; "$C" "$PT" agent tools add "$ME/tools/fail" >/dev/null; "$C" "$PT" agent tools add "$W/t/dump" >/dev/null
"$C" "$PT" agent hook tool add "$W/h/log-ev" >/dev/null; : > "$W/hooklog"
"$C" "$PT" agent tools call echo <<< '{"text": "out there"}' > "$W/tc.out"; R=$?
c "15.6 tools-call rule 1-2: X agent tools call echo, the args on stdin -> 0, the tool's stdout as it is" [ "$R" = 0 -a "$(cat "$W/tc.out")" = "out there" ]
c "15.6 ... the event tool, id given by the agent (ext-1), the same as a model's call" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"id\") == \"ext-1\" and e.get(\"name\") == \"echo\" and e.get(\"ok\") is True and e.get(\"args\") == {\"text\": \"out there\"} for e in L)'"
x "$C" "$PT" agent history ls -a; c "15.6 tools-call rule 3: not in the history" [ -z "$OUT" ]
IN='{"a": 1}' xt "15.6 tools-call rule 2: the tool ran and failed -> 4, its stdout" 4 '^boom$' "$C" "$PT" agent tools call fail
IN='' xt "15.6 ... empty stdin = {}: echo needs text -> not run, 1" E1 'tools call: invalid arguments: .*missing required "text"; the tool did not run' "$C" "$PT" agent tools call echo
IN='[1, 2]' xt "15.6 ... not a JSON object -> 1" E1 'not a JSON object' "$C" "$PT" agent tools call echo
IN='{' xt "15.6 ... not JSON -> 1" E1 'not JSON' "$C" "$PT" agent tools call echo
IN='{}' xt "15.6 ... no such tool -> 1" E1 'no tool named "nosuch"' "$C" "$PT" agent tools call nosuch
"$C" "$PT" agent hook before_tool add -b "$W/h/deny-echo" >/dev/null
IN='{"text": "x"}' xt "15.6 ... blocked by a before_tool hook -> 1, the hook's name and its reason" E1 '^error: tools call: the before_tool hook "deny-echo" blocked it: deny-echo: no echo$' "$C" "$PT" agent tools call echo
"$C" "$PT" agent hook before_tool rm deny-echo >/dev/null; "$C" "$PT" agent hook before_tool add -b "$W/h/rw-args" >/dev/null
IN='{"name": "from outside"}' xt "15.6 ... a before_tool -b can change the args (agent rule 22) -> the tool gets them" 0 '^dumped$' "$C" "$PT" agent tools call dump
c "15.6 ... (dumped the changed args)" [ "$(cat "$W/t/dump.out")" = '{"name": "changed-by-hook"}' ]
"$C" "$PT" agent hook before_tool rm rw-args >/dev/null
x "$C" "$PT" agent say 'slow 3'; waitfor '[ "$(ast "$PT")" = busy ]'
s0=$(date +%s%N); IN='{"text": "while busy"}' xt "15.6 tools-call rule 3: busy: it is called at once" 0 '^while busy$' "$C" "$PT" agent tools call echo; MS=$(ms $s0)
c "15.6 ... ($MS ms, not after the round)" [ "$MS" -lt 2500 ]
"$C" "$PT" agent ctl pause -t 10 >/dev/null
IN='{"text": "while paused"}' xt "15.6 ... paused: too" 0 '^while paused$' "$C" "$PT" agent tools call echo
"$C" "$PT" agent ctl resume >/dev/null; "$C" "$PT" agent listen "$OUT" >/dev/null 2>&1; waitfor '[ "$(ast "$PT")" = idle ]'
c "15.6 ... done's tools does not count them (0 tool calls in that round)" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"id\") == \"ext-5\" for e in L)'"
( "$C" "$PT" agent tools call sleep <<< '{"seconds": 25}' > "$W/tc2.out"; echo "rc=$?" >> "$W/tc2.out" ) & TCP=$!
waitfor '[ -n "$(pgrep -f "$ME/tools/sleep/.exec")" ]'
TSP=$(pgrep -f "$ME/tools/sleep/.exec" | head -1)
pkill -f "aos req $PT agent tools call sleep"
c "15.6 tools-call rule 4: the caller closed the connection -> the agent stops the tool" waitfor 'gone "$TSP"' 100
c "15.6 ... and still fires the event tool (not ok)" waitfor "jl 'any(e.get(\"event\") == \"tool\" and e.get(\"name\") == \"sleep\" and e.get(\"ok\") is False for e in L)'"
( "$C" "$PT" agent tools call sleep <<< '{"seconds": 25}' > "$W/tc3.out"; echo "rc=$?" >> "$W/tc3.out" ) &
waitfor '[ -n "$(pgrep -f "$ME/tools/sleep/.exec")" ]'
xt "15.6 tools-call rule 3: ctl stop with a tools call running -> 0" 0 '' "$C" "$PT" ctl stop
c "15.6 ... the call ends with 4 and a line in English (the agent stopped the tool), trailer and all (not 125)" waitfor 'grep -q "^rc=4$" "$W/tc3.out" && grep -q "^tools call: the agent stopped the tool (the agent is stopping); it may have done part of it\.$" "$W/tc3.out"' 100
xt "15.6 tools-call rule 8: S agent tools call -> 2 (a source runs no tools)" E2 'an agent source is read-only and runs no tools' "$CX" "$S" agent tools call echo

# agent source 0.2.0
xt "15.7 agent source rule 2: an unknown call -> 2, nothing done" E2 'unknown call \(nothing done\)' "$CX" "$S" agent frobnicate
xt "15.7 ... S frobnicate (not agent) -> 2" E2 'usage' "$CX" "$S" frobnicate
xt "15.7 ... S agent system set (read-only) -> 2" E2 'read-only' "$CX" "$S" agent system set
