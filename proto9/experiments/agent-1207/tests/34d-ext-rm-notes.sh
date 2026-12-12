# tests/34d-ext-rm-notes.sh: run.sh section 34c, second part (12-12, user paragraphs 417, 418, line p9-extrm-impl-1212): ext rm of tools-call, compact and llm-self (the one more line about who still needs it, and what the call does after), eca-a2a (eca-llm's argv). Sourced by 34c-ext-rm.sh (it uses its helpers). Not a script of its own.

# --- 34c.9: tools-call, compact, llm-self ---
mk30 "$W/s34n" '{"ext": ["tools-call", "compact", "llm-self", "aos-mcp"]}'; up30 "$W/s34n"
"$C" "$X30" agent llm set "$W/llmenv" > /dev/null
xt "34c.9 llm-self carried: the llm gets AOS_AGENT_SELF" 0 "^self=$X30 kernel=" "$C" "$X30" agent ask env
xt "34c.9 X agent ext rm tools-call (aos-mcp is there) -> 0, took off, one more line" 0 '^took off tools-call$' "$C" "$X30" "${EA[@]}" rm tools-call
c "34c.9 ... line 2: aos-mcp needs tools-call" has 'aos-mcp needs tools-call: the calls it makes fail from now on'
c "34c.9 ... (two lines)" [ "$(lines)" = 2 ]
xt "34c.9 ... agent tools call echo -> 2 (not carried)" E2 'does not carry the extension tools-call' "$C" "$X30" agent tools call echo
xt "34c.9 X agent ext rm compact (not a wca) -> 0, no more line" 0 '^took off compact$' "$C" "$X30" "${EA[@]}" rm compact
c "34c.9 ... (one line)" [ "$(lines)" = 1 ]
xt "34c.9 ... agent compact -> 2" E2 'does not carry the extension compact' "$C" "$X30" agent compact
xt "34c.9 X agent ext rm llm-self (llm is no eca, no wca) -> 0, no more line" 0 '^took off llm-self$' "$C" "$X30" "${EA[@]}" rm llm-self
c "34c.9 ... (one line)" [ "$(lines)" = 1 ]
xt "34c.9 ... the next ask: the llm gets no AOS_AGENT_SELF" 0 '^self=none kernel=' "$C" "$X30" agent ask env
x "$C" "$X30" "${EA[@]}" ls; c "34c.9 ... X agent ext ls: aos-mcp left" [ "$OUT" = aos-mcp ]
c "34c.9 ... X/agent/meta.json: the three in ext-deleted, ext-original as it was" mj34 "$X30/agent/meta.json" 'd["ext-deleted"] == ["tools-call", "compact", "llm-self"] and d["ext-original"] == ["tools-call", "compact", "llm-self", "aos-mcp"] and d["ext"] == ["aos-mcp"]'
xt "34c.9 X agent ext rm aos-mcp -> 0 (no tools-call now: no note either)" 0 '^took off aos-mcp$' "$C" "$X30" "${EA[@]}" rm aos-mcp
"$C" "$K" kernel rm --kill "$I30" > /dev/null
mk30 "$W/s34e" '{"ext": ["tools-call", "aos-mcp"]}'; up30 "$W/s34e"
xt "34c.9 aos-mcp taken off first: X agent ext rm aos-mcp -> 0" 0 '^took off aos-mcp$' "$C" "$X30" "${EA[@]}" rm aos-mcp
xt "34c.9 ... then rm tools-call -> 0, one line (aos-mcp is no longer carried)" 0 '^took off tools-call$' "$C" "$X30" "${EA[@]}" rm tools-call
c "34c.9 ... (one line)" [ "$(lines)" = 1 ]
"$C" "$X30" agent ext add llm-self > /dev/null
"$C" "$X30" agent llm set "$ME/eca-llm" claude > /dev/null
xt "34c.9 an eca (llm eca-llm) with llm-self: rm llm-self -> 0, took off" 0 '^took off llm-self$' "$C" "$X30" "${EA[@]}" rm llm-self
c "34c.9 ... line 2: eca-llm needs llm-self" has 'eca-llm needs llm-self: from its next call it gets no AOS_AGENT_SELF (no kept conversation, no tools)'
xt "34c.9 ... still an eca: X ext rm eca -> 1" E1 'change the llm' "$C" "$X30" ext rm eca
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- 34c.10: eca-a2a ---
mkdir -p "$W/c34/bin"
printf '#!/bin/sh\n# eca-llm: an llm named eca-llm that answers its own argv (so the agent is an eca, no CLI started)\ncat > /dev/null; printf %%s\\\\n "{\\"text\\": \\"argv=$*\\"}"\n' > "$W/c34/bin/eca-llm"; chmod +x "$W/c34/bin/eca-llm"
mk30 "$W/s34a2" '{"ext": []}' '{"ext": ["agent"]}'
mkdir -p "$W/s34a2/eca"; echo '{"meta": "meta.json"}' > "$W/s34a2/eca/.aosm"; echo '{"ext": ["eca-a2a"]}' > "$W/s34a2/eca/meta.json"
echo "$W/c34/bin/eca-llm claude" > "$W/s34a2/agent/llm"; up30 "$W/s34a2"
xt "34c.10 an eca with eca-a2a listed: X eca ext ls -> eca-a2a" 0 '^eca-a2a$' "$C" "$X30" eca ext ls
xt "34c.10 ... the llm is called without --a2a-unlisted" 0 '^argv=claude$' "$C" "$X30" agent ask hello
xt "34c.10 X eca ext rm eca-a2a -> 0, took off" 0 '^took off eca-a2a$' "$C" "$X30" eca ext rm eca-a2a
xt "34c.10 ... the next ask: the llm argv has --a2a-unlisted" 0 '^argv=claude --a2a-unlisted$' "$C" "$X30" agent ask again
c "34c.10 ... X/eca/meta.json: eca-a2a in ext-deleted, ext-original as it was" mj34 "$X30/eca/meta.json" 'd["ext"] == [] and d["ext-deleted"] == ["eca-a2a"] and d["ext-original"] == ["eca-a2a"]'
xt "34c.10 X eca ext add eca-a2a -> 0" 0 '^carries eca-a2a now$' "$C" "$X30" eca ext add eca-a2a
xt "34c.10 ... the llm is called without --a2a-unlisted again" 0 '^argv=claude$' "$C" "$X30" agent ask back
c "34c.10 ... X/eca/meta.json: eca-a2a out of ext-deleted" mj34 "$X30/eca/meta.json" 'd["ext"] == ["eca-a2a"] and d["ext-deleted"] == []'
"$C" "$K" kernel rm --kill "$I30" > /dev/null
