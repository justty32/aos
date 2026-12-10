# tests/34-ext-register.sh: run.sh section 34 (12-09, user paragraph 340, ext-common rule 7, line p9-ext-switch-1209): the register is the result -- a start takes on what the list says and registers what really came up; what an agent has is told by what is there, not by its meta.json: a top list naming eca for an agent whose llm is not eca-llm (a warning, not registered), an eca whose top list does not name eca (registered as it is), "X ext add kernel" that cannot make its kernel part (nothing registered), hand edits of X/meta.json while it runs (nothing changes), an eca turned back into a plain agent (eca out of the register at the next start). Uses section 30's mk30, up30. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 34. the register is the result: taken on first, registered after; what is there decides"
mk30 "$W/s34a" '{"ext": []}' '{"ext": ["agent", "eca"]}'; up30 "$W/s34a"
xt "34.1 top list [agent, eca], llm fake-llm: agent status warns eca is not there" 0 '^warning: "eca" is in the top-level ext list but it is not there \(its llm is not eca-llm\); not registered$' "$C" "$X30" agent status
xt "34.1 ... X ext ls -> agent" 0 '^agent$' "$C" "$X30" ext ls
c "34.1 ... (one line)" [ "$(lines)" = 1 ]
c "34.1 ... X/meta.json registers agent only; no X/eca/" eval 'grep -qx "{\"ext\": \[\"agent\"\], \"ext-original\": \[\"agent\"\]}" "$X30/meta.json" && [ ! -e "$X30/eca" ]'
: > "$X30/kernel"
xt "34.2 X ext add kernel when its kernel part cannot be made (X/kernel is a file) -> 1, nothing registered" E1 'its kernel part could not be made' "$C" "$X30" ext add kernel
c "34.2 ... X/meta.json as it was" grep -qx '{"ext": \["agent"\], "ext-original": \["agent"\]}' "$X30/meta.json"
xt "34.2 ... X ext ls -> agent (no kernel)" 0 '^agent$' "$C" "$X30" ext ls
xt "34.2 ... X kernel ls -> 2 (no kernel)" E2 'no kernel' "$C" "$X30" kernel ls
rm -f "$X30/kernel"
xt "34.2 ... with the file gone: X ext add kernel -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
printf '{"ext": ["agent"], "ext-original": ["agent"]}\n' > "$X30/meta.json"
xt "34.3 kernel taken out of X/meta.json by hand while it runs: X kernel ls -> 0 still (what is there decides)" 0 '' "$C" "$X30" kernel ls
xt "34.3 ... X ext ls still has kernel" 0 '^kernel$' "$C" "$X30" ext ls
"$C" "$K" kernel rm --kill "$I30" > /dev/null
mk30 "$W/s34c" '{"ext": []}'; up30 "$W/s34c"
printf '{"ext": ["agent", "kernel"], "ext-original": ["agent", "kernel"]}\n' > "$X30/meta.json"
xt "34.4 kernel written into X/meta.json by hand while it runs: X kernel ls -> 2 (not a kernel)" E2 'no kernel' "$C" "$X30" kernel ls
xt "34.4 ... X ext ls -> agent" 0 '^agent$' "$C" "$X30" ext ls
"$C" "$K" kernel rm --kill "$I30" > /dev/null
mk30 "$W/s34b" '{"ext": []}' '{"ext": ["agent"]}'; echo "$ME/eca-llm claude" > "$W/s34b/agent/llm"; up30 "$W/s34b"
x "$C" "$X30" ext ls
c "34.5 llm eca-llm, top list [agent]: X ext ls -> agent, eca (it is an eca)" [ "$OUT" = "agent
eca" ]
c "34.5 ... X/meta.json registers eca (as it is: paragraph 340)" grep -qx '{"ext": \["agent", "eca"\], "ext-original": \["agent", "eca"\]}' "$X30/meta.json"
c "34.5 ... X/eca/meta.json and X/eca/.aosm written (the source has no eca list: empty)" eval 'grep -qx "{\"ext\": \[\], \"ext-original\": \[\]}" "$X30/eca/meta.json" && [ -f "$X30/eca/.aosm" ]'
xt "34.5 ... agent status: no warning" 0 '' "$C" "$X30" agent status
c "34.5 ... (one line)" [ "$(lines)" = 1 ]
"$C" "$X30" agent llm set "$ME/fake-llm" > /dev/null
xt "34.6 llm set back to fake-llm while running: X ext ls -> agent at once (no eca any more)" 0 '^agent$' "$C" "$X30" ext ls
c "34.6 ... X/meta.json not changed yet (registered at a start or an add)" grep -qx '{"ext": \["agent", "eca"\], "ext-original": \["agent", "eca"\]}' "$X30/meta.json"
"$C" "$K" kernel kill "$I30" > /dev/null; "$C" "$K" kernel start "$I30" > /dev/null; waitfor '[ "$(ast "$X30")" = idle ]' 200
xt "34.6 ... kill + start: a warning, eca is not there" 0 '"eca" is in the top-level ext list but it is not there' "$C" "$X30" agent status
c "34.6 ... X/meta.json: eca out of ext, into ext-deleted" grep -qx '{"ext": \["agent"\], "ext-original": \["agent", "eca"\], "ext-deleted": \["eca"\]}' "$X30/meta.json"
"$C" "$K" kernel rm --kill "$I30" > /dev/null
