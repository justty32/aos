# tests/31-ext-domain.sh: run.sh section 31 (12-09, user paragraphs 309-314, line p9-ext-switch-1209): ext at each level, taken on while running -- X ext (the domains on X: agent, eca, kernel; "X ext add kernel" makes it a kernel at once, no restart: X/kernel/ made and served, its tools get AOS_KERNEL = itself, a subagent under it), X agent ext (goal, ...), X eca ext (eca-a2a); ls one name a line (what it has: a name not known was not taken on, user 12-09 paragraph 340), add (kept across kill / start; the source's meta not written; already -> 0; not known or not now -> 1); a plain kernel: K ext ls = kernel. Uses section 30's mk30, up30 and the tool kenv. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 31. ext at each level: X ext, X agent ext, X eca ext (ls, add; taken on while running)"
EA=(agent ext); EE=(eca ext)

mk30 "$W/s31" '{"ext": []}'; up30 "$W/s31"; PID31=$(procof "$X30")
xt "31.1 ext []: X agent ext ls -> 0" 0 '' "$C" "$X30" "${EA[@]}" ls
c "31.1 ... (empty)" [ -z "$OUT" ]
xt "31.1 X ext ls -> agent (the domains on X)" 0 '^agent$' "$C" "$X30" ext ls
c "31.1 ... (one line)" [ "$(lines)" = 1 ]
xt "31.1 ... X/ext ls (the cut) -> the same" 0 '^agent$' "$C" "$X30/ext" ls
xt "31.1 X ext add eca -> 1 (cannot be taken on while running)" E1 'cannot be taken on while running' "$C" "$X30" ext add eca
xt "31.1 X ext add agent -> 0, already" 0 '^it carries agent already$' "$C" "$X30" ext add agent
xt "31.2 agent ext add nosuch -> 1, not known, nothing done" E1 'is not known at this level' "$C" "$X30" "${EA[@]}" add nosuch
xt "31.2 agent ext add eca-a2a -> 1 (each level knows its own)" E1 'is not known at this level' "$C" "$X30" "${EA[@]}" add eca-a2a
xt "31.2 agent ext add as-kernel -> 1 (kernel is X's own now)" E1 'is not known at this level' "$C" "$X30" "${EA[@]}" add as-kernel
xt "31.3 X ext add kernel -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
x "$C" "$X30" ext ls; c "31.3 ... X ext ls: agent, kernel" [ "$OUT" = "agent
kernel" ]
xt "31.3 ... X kernel ls -> 0 at once (no restart)" 0 '' "$C" "$X30" kernel ls
xt "31.3 ... X/kernel ls -> 0 (served at once)" 0 '' "$C" "$X30/kernel" ls
c "31.3 ... the agent was not restarted (the same pid)" eval '[ -n "$PID31" ] && [ "$(procof "$X30")" = "$PID31" ]'
xt "31.3 ... its tool gets AOS_KERNEL = itself now" 0 "^tool results: kernel=$X30\$" "$C" "$X30" agent ask 'use kenv {}'
xt "31.3 ... a subagent under it: X kernel exec -> 0" 0 '' "$C" "$X30" kernel exec "$W/s30e"; SUB31=$X30/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
c "31.3 ... (the subagent runs)" waitfor '[ "$(ast "$SUB31")" = idle ]' 200
c "31.3 ... the source's meta is not written" grep -qx '{"ext": \[\]}' "$W/s31/agent/meta.json"
c "31.3 ... X/log says it" grep -q 'agent: ext add: kernel' "$X30/log"
xt "31.4 X ext add kernel again -> 0, already" 0 '^it carries kernel already$' "$C" "$X30" ext add kernel
xt "31.4 X agent ext add goal -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
xt "31.4 ... agent goal -> 0 now" 0 '' "$C" "$X30" agent goal
c "31.4 not an eca: no X/eca/ (user paragraph 335)" [ ! -e "$X30/eca" ]
xt "31.4 not an eca: X eca ext ls -> 2 (no eca)" E2 'no eca' "$C" "$X30" "${EE[@]}" ls
"$C" "$X30" agent llm set "$ME/eca-llm" claude > /dev/null
xt "31.4 an eca now (llm eca-llm): X ext ls has eca" 0 '^eca$' "$C" "$X30" ext ls
xt "31.4 X eca ext add eca-a2a -> 0" 0 '^carries eca-a2a now$' "$C" "$X30" "${EE[@]}" add eca-a2a
c "31.4 ... X/eca/meta.json written now (it was no eca when it started: no eca/ then, paragraph 335)" grep -qx '{"ext": \["eca-a2a"\], "ext-original": \[\], "ext-added": \["eca-a2a"\]}' "$X30/eca/meta.json"
xt "31.4 ... X eca ext ls -> eca-a2a" 0 '^eca-a2a$' "$C" "$X30" "${EE[@]}" ls
"$C" "$X30" agent llm set "$ME/fake-llm" > /dev/null
x "$C" "$X30" "${EA[@]}" ls
c "31.4 ... X agent ext ls: goal" [ "$OUT" = goal ]
xt "31.5 kernel kill -> 0" 0 '' "$C" "$K" kernel kill "$I30"
c "31.5 ... the subagent stopped with it" waitfor "[ -z \"\$(procof '$SUB31')\" ]" 200
xt "31.5 kernel start -> 0" 0 '' "$C" "$K" kernel start "$I30"
c "31.5 ... the subagent woke with it (kernel kept, X/meta.json)" waitfor '[ "$(ast "$SUB31")" = idle ]' 200
x "$C" "$X30" ext ls; c "31.5 ... X ext ls the same after the restart" [ "$OUT" = "agent
kernel" ]
xt "31.5 ... X agent ext ls the same" 0 '^goal$' "$C" "$X30" "${EA[@]}" ls
"$C" "$K" kernel rm --kill "$I30" > /dev/null

mk30 "$W/s31u" '{"ext": ["goal", "nosuch"]}'; up30 "$W/s31u"
x "$C" "$X30" "${EA[@]}" ls
c "31.6 ext [goal, nosuch]: ls lists goal only (nosuch was not taken on: paragraph 340)" [ "$OUT" = goal ]
c "31.6 ... and X/agent/meta.json registers goal only" grep -qx '{"ext": \["goal"\], "ext-original": \["goal"\]}' "$X30/agent/meta.json"
"$C" "$K" kernel rm --kill "$I30" > /dev/null
xt "31.7 a plain kernel: K ext ls -> kernel" 0 '^kernel$' "$C" "$K" ext ls
xt "31.7 ... K/ext ls too" 0 '^kernel$' "$C" "$K/ext" ls
xt "31.7 ... K ext add agent -> 1 (not while running)" E1 'cannot be taken on while running' "$C" "$K" ext add agent
