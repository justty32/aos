# tests/18-round14.sh: run.sh section 18 (round 14, part one: the extension llm-self 0.1.0, ext/llm-self.md, in the agent); sourced by run.sh in order, it goes on from the state the sections before it left (the kernel $K, newagent, $SX of section 9, the brain $B17 of section 17). Every wait polls a condition (the machine is often loaded). Not a script of its own.
echo; echo "# 18. round 14: extension llm-self 0.1.0"

# --- extension llm-self: the llm gets AOS_AGENT_SELF (rule 1); what it says through aos req carries --from only when it writes one (rule 2) ---
newagent; A18=$P; newagent; T18=$P
xt "18.1 擴充llm-self 第1條: the llm gets AOS_AGENT_SELF = the agent's root, absolute (the same as its tools, agent rule 17)" 0 "^self=$A18\$" "$C" "$A18" agent ask show self
xt "18.1 ... a one-shot S agent ask has no root: its llm gets none" 0 '^self=none$' "$CX" "$SX" agent ask show self
xt "18.1 ... an inherited one is not passed on: a one-shot ask run with someone's AOS_AGENT_SELF still gives none" 0 '^self=none$' env AOS_AGENT_SELF=/some/other/agent "$CX" "$SX" agent ask show self
cat > "$W/llmsay" <<EOF
#!/bin/sh
# llmsay: an llm for section 18: says "said by the llm (<from or no from>)" to \$1 through aos req, with --from \$2 when given (none otherwise), then answers with the AOS_AGENT_SELF it got
cat > /dev/null
if [ -n "\$2" ]; then "$AOSD/aos" req "\$1" agent say --from "\$2" "said by the llm (\$2)" > /dev/null 2>&1
else "$AOSD/aos" req "\$1" agent say "said by the llm (no from)" > /dev/null 2>&1; fi
printf '{"text": "self=%s"}\n' "\${AOS_AGENT_SELF:-none}"
EOF
chmod +x "$W/llmsay"
"$C" "$A18" agent llm set "$W/llmsay" "$T18" > /dev/null
xt "18.2 擴充llm-self 第2條: an llm that says to another agent with no --from (it answers)" 0 "^self=$A18\$" "$C" "$A18" agent ask hello
c "18.2 ... nothing is added any more: no from" waitfor '"$C" "$T18" agent history ls 2>/dev/null | grep "said by the llm (no from)" | grep -qv "(from "' 200
"$C" "$A18" agent llm set "$W/llmsay" "$T18" /elsewhere/agent > /dev/null
xt "18.2 ... the llm writes its own --from (it answers)" 0 "^self=$A18\$" "$C" "$A18" agent ask hello again
c "18.2 ... that --from is kept as it is" waitfor '"$C" "$T18" agent history ls 2>/dev/null | grep -q "user (from /elsewhere/agent)${TAB}said by the llm (/elsewhere/agent)"' 200
"$C" "$A18" agent llm set "$W/llmenv" > /dev/null
xt "18.3 擴充llm-self 第1條 (12-11): the llm also gets AOS_KERNEL, the same as its tools: itself here (it carries kernel; 30.2 has one that does not)" 0 "^self=$A18 kernel=$A18\$" "$C" "$A18" agent ask env
# not tested: an llm over .sock or .in/.out gets no env (rule 1's second sentence: not ours to give); the compact extension's llm call gets it the same way (same function)

