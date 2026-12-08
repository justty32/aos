# tests/18-round14.sh: run.sh section 18 (round 14, part one: the extension llm-self 0.1.0, ext/llm-self.md, in the agent; the user area 0.2.1 rule 3's new sentence in ./user-brain); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, newagent, $SX of section 9, the brain $B17 of section 17). Every wait polls a condition (the machine is often loaded). Not a script of its own.
echo; echo "# 18. round 14: extension llm-self 0.1.0 and user area 0.2.1 rule 3 (answer while U stops)"

# --- extension llm-self: the llm gets AOS_AGENT_SELF (rule 1); what it says through aoscall gets --from this agent (rule 2) ---
newagent; A18=$P; newagent; T18=$P
xt "18.1 擴充llm-self 第1條: the llm gets AOS_AGENT_SELF = the agent's root, absolute (the same as its tools, agent rule 17)" 0 "^self=$A18\$" "$C" "$A18" agent ask show self
xt "18.1 ... a one-shot S agent ask has no root: its llm gets none" 0 '^self=none$' "$C" "$SX" agent ask show self
xt "18.1 ... an inherited one is not passed on: a one-shot ask run with someone's AOS_AGENT_SELF still gives none" 0 '^self=none$' env AOS_AGENT_SELF=/some/other/agent "$C" "$SX" agent ask show self
cat > "$W/llmsay" <<EOF
#!/bin/sh
# llmsay: an llm for section 18: says "said by the llm (<from or no from>)" to \$1 through aoscall, with --from \$2 when given (none otherwise), then answers with the AOS_AGENT_SELF it got
cat > /dev/null
if [ -n "\$2" ]; then "$ME/aoscall" "\$1" agent say --from "\$2" "said by the llm (\$2)" > /dev/null 2>&1
else "$ME/aoscall" "\$1" agent say "said by the llm (no from)" > /dev/null 2>&1; fi
printf '{"text": "self=%s"}\n' "\${AOS_AGENT_SELF:-none}"
EOF
chmod +x "$W/llmsay"
"$C" "$A18" agent llm set "$W/llmsay" "$T18" > /dev/null
xt "18.2 擴充llm-self 第2條: an llm that says to another agent with no --from (it answers)" 0 "^self=$A18\$" "$C" "$A18" agent ask hello
c "18.2 ... aoscall added --from: the other one's history has it from this agent (agent rule 36)" waitfor '"$C" "$T18" agent history ls 2>/dev/null | grep -q "user (from $A18)${TAB}said by the llm (no from)"' 200
"$C" "$A18" agent llm set "$W/llmsay" "$T18" /elsewhere/agent > /dev/null
xt "18.2 ... the llm writes its own --from (it answers)" 0 "^self=$A18\$" "$C" "$A18" agent ask hello again
c "18.2 ... that --from is kept as it is" waitfor '"$C" "$T18" agent history ls 2>/dev/null | grep -q "user (from /elsewhere/agent)${TAB}said by the llm (/elsewhere/agent)"' 200
# not tested: an llm over .sock or .in/.out gets no env (rule 1's second sentence: not ours to give); the compact extension's llm call gets it the same way (same function)

# --- user area rule 3 (0.2.1): U can be called, retry is non-0: B asks U's status once more; stopping -> 3, not gone ---
FU=$W/fu18; mkdir -p "$FU"; echo idle > "$FU/st"
cat > "$FU/.exec" <<EOF
#!/bin/sh
# a fake U for section 18 (it can be called; agent status = the file st; ctl retry always says no)
case "\$1 \$2" in
  "agent status") cat "$FU/st";;
  "agent llm") [ "\$3" = set ] && exit 0; echo "$ME/fake-llm";;
  "agent ctl") echo "nothing to retry: no round has stopped or been parked"; exit 1;;
  *) echo "error: fake U: \$*"; exit 1;;
esac
EOF
chmod +x "$FU/.exec"
xt "18.3 使用者專區第1條: body add a fake U (it answers agent status, llm, llm set)" 0 '' "$C" "$B17" user body add "$FU"
REQ18='{"system": "", "history": [], "tools": [], "round": [{"id": "m1", "text": "are you there"}]}'
IN=$REQ18 xt "18.3 ... a question from it" 3 'queued as q[0-9]+' "$C" "$B17" user brain --body "$FU"
Q18=$(printf '%s\n' "$OUT" | grep -oE 'queued as q[0-9]+' | grep -oE 'q[0-9]+')
echo stopping > "$FU/st"
xt "18.3 使用者專區第3條: answer while U can be called but stopping (retry non-0, then agent status says stopping) -> 3, kept" 3 "^$Q18: the answer is kept but not sent yet: .*stopping" "$C" "$B17" user answer "$Q18" 'when you are back'
xt "18.3 ... not marked gone: ls shows it answered" 0 "^$Q18${TAB}answered${TAB}" "$C" "$B17" user ls
xt "18.3 ... ls tries again; U still stopping: still answered" 0 "^$Q18${TAB}answered${TAB}" "$C" "$B17" user ls
echo idle > "$FU/st"
x "$C" "$B17" user ls       # tries again: U idle and retry still non-0 -> the round is not there: gone
xt "18.4 使用者專區第3條: U not stopping and retry non-0: the next try marks it gone" 0 "^$Q18${TAB}gone${TAB}" "$C" "$B17" user ls -a
IN=${REQ18/m1/m2} xt "18.4 ... another question" 3 'queued as q[0-9]+' "$C" "$B17" user brain --body "$FU"
Q18B=$(printf '%s\n' "$OUT" | grep -oE 'queued as q[0-9]+' | grep -oE 'q[0-9]+')
xt "18.4 ... answer while U is idle and retry non-0 -> 1 gone (status asked once more, not stopping)" 1 "^error: $Q18B is gone: its round is not waiting" "$C" "$B17" user answer "$Q18B" 'too late'
xt "18.4 ... body rm the fake U -> 0" 0 '' "$C" "$B17" user body rm "$FU"
