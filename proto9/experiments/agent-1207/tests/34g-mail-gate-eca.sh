# tests/34g-mail-gate-eca.sh: run.sh section 34g (12-12, task 004 layer 2): builtin/mail_gate with an eca screen and with the context -- A: a turn typed in the screen of an eca (the stand-in Claude Code of section 21, taken from tests/21-round16.sh) puts X/eca/busy (eca-a2a-hook at UserPromptSubmit), so a hold letter waits though the agent is idle, a now letter goes in at once; at the turn's Stop the mark goes and the event eca_stop is emitted, and the held letter is said in one summary; a mark older than 3 h, a turn ended by an Esc (the conversation ends with "[Request interrupted by user]"), a closed screen: not busy; a prompt starting with "/" puts no mark; StopFailure and SessionStart take it off. B: "hold_when_context_over": the context read from the end of Claude Code's conversation file (an eca on claude) or from agent tokens (not an eca): over the line the hold letters wait (now ones go), one line in X/log per set held, told at the first summary under the line; compacted = not known = told. Sourced by run.sh in order, after 34e (it uses 34e's helpers). Not a script of its own.
echo; echo "# 34g. mail_gate, task 004 layer 2: busy while a turn runs in the eca screen; held while the context is over a line"
E34G=$W/eca34g; CC34G=$W/cc34g; mkdir -p "$E34G/bin" "$CC34G/projects/p34g"
sed -n '/^cat > "\$E21\/bin\/claude" <<.EOF.$/,/^EOF$/p' "$ME/tests/21-round16.sh" | sed '1d;$d' > "$E34G/bin/claude"; chmod +x "$E34G/bin/claude"
echo normal > "$E34G/mode"
cat > "$W/h/gate34g" <<EOF
#!/bin/sh
# gate34g: mail_gate with its rules file $W/rules34g.json
AOS_MAIL_GATE_RULES=$W/rules34g.json exec "$G34"
EOF
chmod +x "$W/h/gate34g"
echo '{"rules": [{"status": "BLOCKED", "do": "now"}], "hold_when_context_over": 40000}' > "$W/rules34g.json"
gate34g() { local e; for e in new_mail status eca_stop; do "$C" "$1" agent hook "$e" add "$W/h/gate34g" >/dev/null; "$C" "$1" agent hook "$e" add "$W/h/zmark34e" >/dev/null; done; }
got34g() { cat "$E34G/got.log" 2>/dev/null | grep -c "$1"; }      # got34g RE: how many messages the stand-in's inbox took that match
# said34g ROOT N TITLE: letter #N was said (at once or in a summary: a status hook still running when it came may say it
# first) -- a [mail] entry of the history has it
said34g() { hj34 "$1" "any(__import__('re').match(r'\[mail\] [0-9]+ (new|unread): (.*; )?#$2 [A-Z]+ from [^:]*: ' + __import__('re').escape('$3') + r'[.;]', e['text']) for e in M)"; }
iso34g() { date -u -d "@$1" +%Y-%m-%dT%H:%M:%S.000Z; }
K34G=$W/K34g
PATH="$E34G/bin:$PATH" CLAUDE_CONFIG_DIR=$CC34G "$ME/kernel" "$K34G" > "$W/kernel34g.log" 2>&1 & K34GP=$!; BG+=("$K34GP")
waitfor '[ -S "$K34G/.sock" ]' 200
x "$C" "$K34G" kernel exec "$S"; X34G=$K34G/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
waitfor '[ -S "$X34G/.sock" ]' 200
EV34G=$X34G/eca/a2a/events.jsonl; BZ34G=$X34G/eca/busy
"$C" "$X34G" agent llm set "$ME/eca-llm" claude --a2a-wait 5 >/dev/null
"$C" "$X34G" agent hook new_mail rm mail_notify >/dev/null; gate34g "$X34G"
xt "34g.1 (an eca on the stand-in claude, mail_gate on new_mail, status and eca_stop; eca open)" 0 '' "$C" "$X34G" eca open
c "34g.1 ... the screen's CLI started (SessionStart)" waitfor 'grep -q "\"ev\": \"start\"" "$EV34G"' 200
c "34g.1 the screen's settings: StopFailure runs eca-a2a-hook <X> too (with SessionStart, UserPromptSubmit, Stop; PreToolUse, PostToolUse, PostToolUseFailure run eca-steps-hook <X>, 12-13)" python3 -c 'import json,sys
d=json.load(open(sys.argv[1]))["hooks"]; A=("SessionStart", "Stop", "StopFailure", "UserPromptSubmit")
sys.exit(0 if sorted(d) == ["PostToolUse", "PostToolUseFailure", "PreToolUse"] + sorted(A) and all(d[e][0]["hooks"][0]["command"].endswith("eca-steps-hook " + sys.argv[2]) for e in ("PreToolUse", "PostToolUse", "PostToolUseFailure")) and all(d[e][0]["hooks"][0]["command"].endswith("eca-a2a-hook " + sys.argv[2]) for e in A) else 1)' "$X34G/eca/a2a/settings.json" "$X34G"
SID34G=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["session"])' "$X34G/eca/session.json"); CV34G=$CC34G/projects/p34g/$SID34G.jsonl

# --- A: a turn typed in the screen ---
N=$(nm34 "$X34G" eca_stop); NM=$(nm34 "$X34G" new_mail); echo 5 > "$E34G/human"
c "34g.2 a turn typed in the screen: X/eca/busy put (UserPromptSubmit), {\"at\": now}" waitfor "[ -f '$BZ34G' ] && python3 -c 'import json,sys,time; sys.exit(0 if abs(json.load(open(sys.argv[1]))[\"at\"] - time.time()) < 10 else 1)' '$BZ34G'" 100
c "34g.2 ... the agent itself is idle all the while" [ "$(ast "$X34G")" = idle ]
put34 "$X34G" /a/alpha REQUEST 'typed over'; waitfor "[ \"\$(nm34 '$X34G' new_mail)\" -gt $NM ]" 100
c "34g.2 ... a hold letter then: not said (no [mail] in the history, nothing into the screen)" waitfor "hj34 '$X34G' 'len(M) == 0' && [ \"\$(got34g 'typed over')\" = 0 ]" 1
put34 "$X34G" /b/beta BLOCKED 'stuck now'
c "34g.2 ... a now letter: said at once, into the screen while its turn runs" waitfor "grep -q '^/b/beta|\[mail\] 1 new: #2 BLOCKED from b/beta (/b/beta): stuck now\. .*|busy\$' '$E34G/got.log'" 100
c "34g.2 ... (the hold one still not said)" [ "$(got34g "typed over")" = 0 ]
c "34g.3 the turn ends (Stop): X/eca/busy taken off, eca_stop emitted on the agent" waitfor "[ ! -f '$BZ34G' ] && [ \"\$(nm34 '$X34G' eca_stop)\" -gt $N ]" 200
c "34g.3 ... the eca_stop event: {\"event\": \"eca_stop\", \"agent\": X, \"hook\": \"Stop\"}" grep -qF "eca_stop {\"event\": \"eca_stop\", \"agent\": \"$X34G\", \"hook\": \"Stop\"}" "$W/mark34e.log"
c "34g.3 ... then the held letter in one summary, into the screen" waitfor "grep -q '^/a/alpha|\[mail\] 1 unread: #1 REQUEST from a/alpha (/a/alpha): typed over\. Read: mail show <n>|' '$E34G/got.log'" 200
waitfor "[ \"\$(nm34 '$X34G' eca_stop)\" -ge $((N + 2)) ]" 200; waitfor '[ "$(ast "$X34G")" = idle ]' 200; sleep 0.5
c "34g.3 ... said once (after the summary's own turn and its eca_stop: nothing more; two [mail] entries in all)" waitfor "hj34 '$X34G' 'len(M) == 2' && [ \"\$(got34g 'typed over')\" = 1 ]" 1
c "34g.4 a round of the agent put into the screen (eca-a2a): its UserPromptSubmit and Stop leave no mark" bash -c '[ ! -f "$0" ] && "$1" "$2" agent ask a2a round | grep -q "^cli: aos-notify: a2a round$" && [ ! -f "$0" ]' "$BZ34G" "$C" "$X34G"

# --- A: the hook on its own (a folder that is no agent: the emit fails, quietly) ---
FX34G=$W/fx34g; mkdir -p "$FX34G/eca/a2a"
hk34g() { printf '%s' "$1" | "$ME/eca-a2a-hook" "$FX34G"; }
c "34g.5 eca-a2a-hook: a prompt starting with \"/\" (a command of the CLI) puts no mark; prints nothing, exits 0" bash -c '[ -z "$(printf "%s" "{\"hook_event_name\": \"UserPromptSubmit\", \"prompt\": \" /usage\"}" | "$0" "$1")" ] && [ ! -f "$1/eca/busy" ]' "$ME/eca-a2a-hook" "$FX34G"
hk34g '{"hook_event_name": "UserPromptSubmit", "prompt": "hello"}'
c "34g.5 ... another prompt puts it" [ -f "$FX34G/eca/busy" ]
c "34g.5 ... StopFailure takes it off, exits 0, prints nothing, writes no stop line (eca-a2a's events as before)" bash -c '[ -z "$(printf "%s" "{\"hook_event_name\": \"StopFailure\"}" | "$0" "$1")" ] && [ ! -f "$1/eca/busy" ] && ! grep -q "\"ev\": \"stop\"" "$1/eca/a2a/events.jsonl"' "$ME/eca-a2a-hook" "$FX34G"
hk34g '{"hook_event_name": "UserPromptSubmit", "prompt": "again"}'; hk34g '{"hook_event_name": "SessionStart", "session_id": "s34g", "source": "startup"}'
c "34g.5 ... SessionStart (a CLI started again) takes it off" [ ! -f "$FX34G/eca/busy" ]
hk34g '{"hook_event_name": "UserPromptSubmit", "prompt": "once more"}'; hk34g '{"hook_event_name": "Stop", "last_assistant_message": "done"}'
c "34g.5 ... Stop takes it off and writes the stop line" bash -c '[ ! -f "$0/eca/busy" ] && tail -1 "$0/eca/a2a/events.jsonl" | grep -q "\"ev\": \"stop\", \"text\": \"done\""' "$FX34G"
# line alt-leak-1212: SessionStart keeps the inbox socket only when it is the one of the CLI that runs the hook (Claude
# Code names it <its pid>.sock); one inherited from a live Claude Code above us is not kept
SS34G='{"hook_event_name": "SessionStart", "session_id": "s34g", "source": "startup"}'
c "34g.5b SessionStart, the inbox <pid>.sock of a process not above the hook (a live session's, inherited) -> socket \"\", foreign_socket true, its path not written" bash -c 'sleep 30 & s=$!; printf "%s" "$2" | CLAUDE_CODE_MESSAGING_SOCKET="$1/up-$s/$s.sock" "$0" "$1"; kill $s; tail -1 "$1/eca/a2a/events.jsonl" | grep -q "\"ev\": \"start\", \"socket\": \"\", .*\"foreign_socket\": true" && ! grep -q "up-$s" "$1/eca/a2a/events.jsonl"' "$ME/eca-a2a-hook" "$FX34G" "$SS34G"
c "34g.5b ... <pid>.sock of a process above the hook (the CLI that runs it) -> kept" bash -c 'printf "%s" "$2" | CLAUDE_CODE_MESSAGING_SOCKET="/run/cc/$$.sock" "$0" "$1"; tail -1 "$1/eca/a2a/events.jsonl" | grep -q "\"ev\": \"start\", \"socket\": \"/run/cc/$$.sock\"" && ! tail -1 "$1/eca/a2a/events.jsonl" | grep -q foreign' "$ME/eca-a2a-hook" "$FX34G" "$SS34G"
c "34g.5b ... a name of another shape (the stand-in's inbox-<pid>.sock) -> kept as it is" bash -c 'printf "%s" "$2" | CLAUDE_CODE_MESSAGING_SOCKET=/x/inbox-1.sock "$0" "$1"; tail -1 "$1/eca/a2a/events.jsonl" | grep -q "\"ev\": \"start\", \"socket\": \"/x/inbox-1.sock\""' "$ME/eca-a2a-hook" "$FX34G" "$SS34G"
c "34g.5b ... none in the env -> socket \"\" (no foreign_socket)" bash -c 'printf "%s" "$2" | env -u CLAUDE_CODE_MESSAGING_SOCKET "$0" "$1"; tail -1 "$1/eca/a2a/events.jsonl" | grep -q "\"ev\": \"start\", \"socket\": \"\", \"session\": \"s34g\", \"source\": \"startup\"}"' "$ME/eca-a2a-hook" "$FX34G" "$SS34G"

# --- A: a mark that does not count ---
waitfor '[ "$(ast "$X34G")" = idle ] && [ ! -f "$BZ34G" ]' 200
printf '{"at": %s}\n' "$(( $(date +%s) - 4 * 3600 ))" > "$BZ34G"; NM=$(nm34 "$X34G" new_mail)
put34 "$X34G" /c/gamma REQUEST 'old mark'
c "34g.6 a mark older than 3 h (a CLI that died in a turn): not busy, a hold letter is said at once" waitfor "said34g '$X34G' 3 'old mark' && [ \"\$(got34g 'old mark')\" = 1 ]" 200
waitfor '[ "$(ast "$X34G")" = idle ] && [ ! -f "$BZ34G" ]' 200
T=$(date +%s); printf '{"at": %s}\n' "$T" > "$BZ34G"
printf '{"type": "user", "isSidechain": false, "message": {"role": "user", "content": [{"type": "text", "text": "[Request interrupted by user]"}]}, "timestamp": "%s"}\n' "$(iso34g "$T")" >> "$CV34G"
put34 "$X34G" /c/gamma REQUEST 'after an Esc'
c "34g.6 a fresh mark, but the conversation ends with [Request interrupted by user] after it (an Esc: no Stop): said at once" waitfor "said34g '$X34G' 4 'after an Esc' && [ \"\$(got34g 'after an Esc')\" = 1 ]" 200
waitfor '[ "$(ast "$X34G")" = idle ] && [ ! -f "$BZ34G" ]' 200
sleep 1.1; printf '{"at": %s}\n' "$(date +%s)" > "$BZ34G"; NM=$(nm34 "$X34G" new_mail); N=$(nm34 "$X34G" eca_stop)
put34 "$X34G" /c/gamma REQUEST 'fresh mark'; waitfor "[ \"\$(nm34 '$X34G' new_mail)\" -gt $NM ]" 100; sleep 0.3
c "34g.6 a fresh mark, the screen open, no Esc after it: held" [ "$(got34g "fresh mark")" = 0 ]
echo 1 > "$E34G/human"
c "34g.6 ... the next turn typed in the screen ends: the summary has it" waitfor "grep -q '^/c/gamma|\[mail\] 1 unread: #5 REQUEST from c/gamma (/c/gamma): fresh mark\. Read: ' '$E34G/got.log'" 200
waitfor "[ \"\$(nm34 '$X34G' eca_stop)\" -ge $((N + 2)) ]" 200; waitfor '[ "$(ast "$X34G")" = idle ] && [ ! -f "$BZ34G" ]' 200
xt "34g.7 (eca close)" 0 '' "$C" "$X34G" eca close
: > "$E34G/ran.log"; put34 "$X34G" /d/delta REQUEST 'screen closed'
c "34g.7 screen closed: a hold letter is said at once, the round runs on claude -p" waitfor "said34g '$X34G' 6 'screen closed' && grep -q 'screen closed' '$E34G/ran.log'" 200
waitfor '[ "$(ast "$X34G")" = idle ]' 200
c "34g.7 ... claude -p runs no hook of ours: no mark" [ ! -f "$BZ34G" ]
printf '{"at": %s}\n' "$(date +%s)" > "$BZ34G"; put34 "$X34G" /d/delta REQUEST 'closed, marked'
c "34g.7 a fresh mark left with the screen closed: not busy, said at once" waitfor "said34g '$X34G' 7 'closed, marked'" 200
waitfor '[ "$(ast "$X34G")" = idle ]' 200; rm -f "$BZ34G"

# --- B: the context of an eca on claude, from the end of its conversation file ---
asst34g() { printf '{"type": "assistant", "isSidechain": %s, "message": {"role": "assistant", "model": "m", "usage": {"input_tokens": %s, "cache_read_input_tokens": %s, "cache_creation_input_tokens": %s, "output_tokens": 5}}, "timestamp": "%s"}\n' "$1" "$2" "$3" "$4" "$(iso34g "$(date +%s)")" >> "$CV34G"; }
asst34g false 2 45000 1000
python3 -c 'import json,sys
with open(sys.argv[1], "a") as fh:
    for i in range(1200):
        fh.write(json.dumps({"type": "progress", "data": "x" * 900}) + "\n")' "$CV34G"
asst34g true 1 100 0      # a subagent's answer after it: not the context
c "34g.8 (the conversation file: the last answer 46002 tokens, then about 1 MB of other lines)" [ "$(stat -c %s "$CV34G")" -gt 1000000 ]
L0=$(grep -c 'mail_gate: context' "$X34G/log"); NM=$(nm34 "$X34G" new_mail)
put34 "$X34G" /e/eps REQUEST 'big context'; waitfor "[ \"\$(nm34 '$X34G' new_mail)\" -gt $NM ]" 100
sleep 0.3
c "34g.8 hold_when_context_over 40000, context 46002 (input + cache read + cache write of the last answer): a hold letter waits" hj34 "$X34G" 'not any("big context" in e["text"] for e in M)'
c "34g.8 ... one English line in X/log: how many held, which" waitfor "[ \"\$(grep -cE '^$TS mail_gate: context 46002 tokens is over hold_when_context_over 40000: 1 letter\\(s\\) held until it is not \\(#8\\); \"now\" letters are told all the same\$' '$X34G/log')\" = 1 ]"
put34 "$X34G" /b/beta BLOCKED 'now all the same'
c "34g.8 ... a now letter is said at once all the same" waitfor "said34g '$X34G' 9 'now all the same'" 200
waitfor '[ "$(ast "$X34G")" = idle ]' 200; N=$(nm34 "$X34G" status '"to": "idle"')
"$C" "$X34G" agent say a round >/dev/null; idle34 "$X34G" "$N"; waitfor '[ "$(ast "$X34G")" = idle ]' 200
c "34g.8 ... busy -> idle, still over: still held" hj34 "$X34G" 'not any("big context" in e["text"] for e in M)'
c "34g.8 ... and not logged again (the same letters)" [ "$(grep -c "mail_gate: context" "$X34G/log")" = $((L0 + 1)) ]
asst34g false 3 900 100
N=$(nm34 "$X34G" status '"to": "idle"'); "$C" "$X34G" agent say another round >/dev/null; idle34 "$X34G" "$N"
c "34g.8 ... the context under the line (a newer answer of 1003): told at the next idle, in a summary" waitfor "hj34 '$X34G' 'any(e[\"text\"] == \"[mail] 1 unread: #8 REQUEST from e/eps (/e/eps): big context. Read: mail show <n>\" for e in M)'" 200
waitfor '[ "$(ast "$X34G")" = idle ]' 200
asst34g false 2 60000 0; printf '{"type": "system", "subtype": "compact_boundary", "content": "Conversation compacted"}\n' >> "$CV34G"
put34 "$X34G" /e/eps REQUEST 'after compact'
c "34g.9 compacted after the last answer (compact_boundary): not known, so not over: said at once" waitfor "said34g '$X34G' 10 'after compact'" 200
waitfor '[ "$(ast "$X34G")" = idle ]' 200
mv "$CV34G" "$CV34G.gone"; put34 "$X34G" /e/eps REQUEST 'no file'
c "34g.9 no conversation file (and an eca's agent tokens has no ctx): not known, said at once" waitfor "said34g '$X34G' 11 'no file'" 200
waitfor '[ "$(ast "$X34G")" = idle ]' 200

# --- B: not an eca (fake-llm): last.in of agent tokens ---
newagent; Y34G=$P
"$C" "$Y34G" agent hook new_mail rm mail_notify >/dev/null; gate34g "$Y34G"
echo '{"rules": [{"status": "BLOCKED", "do": "now"}], "hold_when_context_over": 1000}' > "$W/rules34g.json"
"$C" "$Y34G" agent ask usage 5000 7 >/dev/null; waitfor '[ "$(ast "$Y34G")" = idle ]' 200
put34 "$Y34G" /a/alpha REQUEST 'held by tokens'
c "34g.10 not an eca: agent tokens last.in 5000 over 1000: a hold letter waits, one line in X/log" waitfor "grep -qE '^$TS mail_gate: context 5000 tokens is over hold_when_context_over 1000: 1 letter\\(s\\) held until it is not \\(#1\\); ' '$Y34G/log'" 200
c "34g.10 ... not said" hj34 "$Y34G" 'len(M) == 0'
put34 "$Y34G" /b/beta BLOCKED 'now here, usage 5000 7'      # its round keeps last.in at 5000 (fake-llm reads usage A B in the words)
c "34g.10 ... a now letter said at once" waitfor "said34g '$Y34G' 2 'now here, usage 5000 7' && hj34 '$Y34G' 'len(M) == 1'" 200
waitfor '[ "$(ast "$Y34G")" = idle ]' 200; put34 "$Y34G" /a/alpha REQUEST 'second held'
c "34g.10 ... another hold letter: a new set held, a second line (#1 #3)" waitfor "grep -qE 'mail_gate: context [0-9]+ tokens is over hold_when_context_over 1000: 2 letter\\(s\\) held until it is not \\(#1 #3\\); ' '$Y34G/log'" 200
N=$(nm34 "$Y34G" status '"to": "idle"'); "$C" "$Y34G" agent say usage 10 10 >/dev/null; idle34 "$Y34G" "$N"
c "34g.10 ... a round with last.in 10: both told at idle, in one summary" waitfor "hj34 '$Y34G' 'any(e[\"text\"].startswith(\"[mail] 2 unread: #1 REQUEST from a/alpha (/a/alpha): held by tokens; #3 REQUEST\") for e in M)'" 200
c "34g.10 ... the told list keeps no held set any more" waitfor "python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))[\"ctxheld\"] == [] else 1)' '$Y34G/agent/mail-gate-told.json'" 100
waitfor '[ "$(ast "$Y34G")" = idle ]' 200
echo '{"hold_when_context_over": 0}' > "$W/rules34g.json"; put34 "$Y34G" /a/alpha REQUEST 'bad line'
c "34g.11 \"hold_when_context_over\": 0 -> the rules file is not right (logged, as if none: told)" waitfor "grep -qE '^$TS mail_gate: rules file $W/rules34g.json is not right \\(\"hold_when_context_over\" is not a whole number of tokens above 0\\); ' '$Y34G/log' && said34g '$Y34G' 4 'bad line'" 200
waitfor '[ "$(ast "$Y34G")" = idle ]' 200
"$C" "$K" kernel rm --kill "$(basename "$Y34G")" > /dev/null
kill "$K34GP" 2>/dev/null; waitfor '! kill -0 $K34GP 2>/dev/null' 200
c "34g.12 the stand-in screens of 34g are gone" waitfor '! pgrep -f "$E34G/bin/claude" > /dev/null' 200
