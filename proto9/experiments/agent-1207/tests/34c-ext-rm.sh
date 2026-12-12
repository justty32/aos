# tests/34c-ext-rm.sh: run.sh section 34c (12-12, user paragraphs 417, 418, line p9-extrm-impl-1212): ext rm -- X ext rm kernel (the kernel part stops at once, its procs sleep, X/kernel/ stays, it comes back with add), what cannot be taken off (agent, eca, wca), goal cleared with its hook and tool, the register's four keys (ext-deleted), a hand edit while stopped, a meta.json that is not JSON, what still needs the one taken off (one more line), eca-a2a off (--a2a-unlisted), a plain kernel, usage. Uses section 30's mk30, up30 and kenv; ends by sourcing 34d. Sourced by run.sh in order; the number is 34c because run-webchat.sh sources 35-49. Not a script of its own.
echo; echo "# 34c. ext rm: taking off what an agent carries (agent rule 61, ext-common rule 4)"
EA=(agent ext)
mj34() { python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); sys.exit(0 if eval(sys.argv[2]) else 1)' "$1" "$2"; }   # mj34 FILE PY-EXPR over d = the JSON in FILE
reg34() { python3 -c 'import json, sys; print(json.load(open(sys.argv[1] + "/kernel/registry.json"))[sys.argv[2]]["status"])' "$1" "$2" 2>/dev/null; }   # the status in X/kernel/registry.json
socks34() { find "$1/kernel" -name '*.sock' 2>/dev/null | grep -c .; }
re34() { "$C" "$K" kernel kill "$I30" > /dev/null; "$@"; "$C" "$K" kernel start "$I30" > /dev/null; waitfor '[ "$(ast "$X30")" = idle ]' 200; }

# --- 34c.1-4: X ext rm kernel ---
mk30 "$W/s34k" '{"ext": []}'; up30 "$W/s34k"; PID34=$(procof "$X30"); K34=$X30; I34=$I30
xt "34c.1 X ext add kernel -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
xt "34c.1 ... a subagent under it: X kernel exec -> 0" 0 '' "$C" "$X30" kernel exec "$W/s30e"; SID34=$(printf '%s\n' "$OUT" | tail -1); SUB34=$X30/kernel/procs/$SID34
c "34c.1 ... (the subagent runs)" waitfor '[ "$(ast "$SUB34")" = idle ]' 200
c "34c.1 ... a .sock under X/kernel/ there" [ "$(socks34 "$X30")" -gt 0 ]
NP34=$(ls "$X30/kernel/procs" | wc -l)
xt "34c.1 X ext rm kernel -> 0, took off kernel" 0 '^took off kernel$' "$C" "$X30" ext rm kernel
c "34c.1 ... line 1 only: nothing still needs it (one line)" [ "$(lines)" = 1 ]
c "34c.1 ... the agent was not restarted (the same pid)" eval '[ -n "$PID34" ] && [ "$(procof "$X30")" = "$PID34" ]'
c "34c.1 ... the subagent was put to sleep (registry sleeping, its process gone)" waitfor "[ \"\$(reg34 '$X30' '$SID34')\" = sleeping ] && [ -z \"\$(procof '$SUB34')\" ]" 200
c "34c.1 ... X/kernel/ is still there, no .sock under it" eval '[ -d "$X30/kernel" ] && [ "$(socks34 "$X30")" = 0 ]'
xt "34c.1 ... X kernel ls -> 2, no kernel" E2 'no kernel' "$C" "$X30" kernel ls
xt "34c.1 ... X kernel exec -> 2" E2 'no kernel' "$C" "$X30" kernel exec "$W/s30e"
c "34c.1 ... X/kernel/procs/ has nothing new" [ "$(ls "$X30/kernel/procs" | wc -l)" = "$NP34" ]
xt "34c.1 ... X ext ls -> agent only" 0 '^agent$' "$C" "$X30" ext ls; c "34c.1 ... (one line)" [ "$(lines)" = 1 ]
c "34c.1 ... X/meta.json: kernel out of ext, into ext-deleted; ext-original, ext-added as they were" mj34 "$X30/meta.json" 'd["ext"] == ["agent"] and d["ext-deleted"] == ["kernel"] and d["ext-original"] == ["agent"] and d["ext-added"] == ["kernel"]'
c "34c.1 ... X/log says it (with the count put to sleep)" grep -q 'agent: ext rm: kernel (no kernel from now on; 1 put to sleep)' "$X30/log"
xt "34c.1 X ext rm kernel again -> 0, it does not carry it" 0 '^it does not carry kernel$' "$C" "$X30" ext rm kernel
xt "34c.2 its tool gets the AOS_KERNEL of the kernel over it ($K), not itself" 0 "^tool results: kernel=$K\$" "$C" "$X30" agent ask 'use kenv {}'
xt "34c.3 X ext add kernel again -> 0" 0 '^carries kernel now$' "$C" "$X30" ext add kernel
c "34c.3 ... the subagent woke (idle)" waitfor '[ "$(ast "$SUB34")" = idle ]' 200
xt "34c.3 ... X kernel ls -> 0" 0 '' "$C" "$X30" kernel ls
xt "34c.3 ... its tool gets AOS_KERNEL = itself again" 0 "^tool results: kernel=$X30\$" "$C" "$X30" agent ask 'use kenv {}'
c "34c.3 ... X/meta.json: kernel back in ext, out of ext-deleted" mj34 "$X30/meta.json" 'd["ext"] == ["agent", "kernel"] and d["ext-deleted"] == []'
xt "34c.4 X ext rm kernel, then kernel kill + start: not a kernel" 0 '^took off kernel$' "$C" "$X30" ext rm kernel
c "34c.4 ... the subagent sleeping" waitfor "[ \"\$(reg34 '$X30' '$SID34')\" = sleeping ]" 100
re34 :
xt "34c.4 ... after the restart X kernel ls -> 2" E2 'no kernel' "$C" "$X30" kernel ls
c "34c.4 ... the subagent still sleeping (nothing woke it)" eval '[ "$(reg34 "$X30" "$SID34")" = sleeping ] && [ -z "$(procof "$SUB34")" ]'
xt "34c.4 ... X ext ls -> agent" 0 '^agent$' "$C" "$X30" ext ls
c "34c.4 ... the source's meta lists no kernel (never written)" grep -qx '{"ext": \[\]}' "$W/s34k/agent/meta.json"
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# a source that lists kernel in X's own meta: rm, restart: still not a kernel (the register decides)
mk30 "$W/s34s" '{"ext": []}' '{"ext": ["agent", "kernel"]}'; up30 "$W/s34s"
xt "34c.4 a source listing kernel: X ext rm kernel -> 0" 0 '^took off kernel$' "$C" "$X30" ext rm kernel
re34 :
xt "34c.4 ... kill + start: not a kernel though the source lists it (X kernel ls -> 2)" E2 'no kernel' "$C" "$X30" kernel ls
c "34c.4 ... X/meta.json still has kernel in ext-deleted" mj34 "$X30/meta.json" '"kernel" in d["ext-deleted"] and "kernel" not in d["ext"]'
c "34c.4 ... the source's own meta.json not written" grep -qx '{"ext": \["agent", "kernel"\]}' "$W/s34s/meta.json"
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- 34c.5: what is refused, what is not carried ---
mk30 "$W/s34r" '{"ext": []}' '{"ext": ["agent"]}'; echo "$ME/eca-llm claude" > "$W/s34r/agent/llm"; up30 "$W/s34r"
x "$C" "$X30" ext ls; SAVE34=$OUT; H34=$(cat "$X30/meta.json")
xt "34c.5 X ext rm agent -> 1, cannot be taken off, nothing done" E1 '^error: ext rm: agent cannot be taken off \(.+\); nothing done$' "$C" "$X30" ext rm agent
xt "34c.5 X ext rm eca -> 1, change the llm" E1 '^error: ext rm: eca cannot be taken off \(.*change the llm.*\); nothing done$' "$C" "$X30" ext rm eca
xt "34c.5 X ext rm wca (not one now) -> 1 too, change the llm" E1 '^error: ext rm: wca cannot be taken off \(.*change the llm.*\); nothing done$' "$C" "$X30" ext rm wca
xt "34c.5 X ext rm nosuch -> 1, not known at this level" E1 '^error: ext rm: "nosuch" is not known at this level \(.+\); nothing done$' "$C" "$X30" ext rm nosuch
xt "34c.5 X agent ext rm nosuch -> 1" E1 'is not known at this level' "$C" "$X30" "${EA[@]}" rm nosuch
xt "34c.5 X agent ext rm eca-a2a -> 1 (each level knows its own)" E1 'is not known at this level' "$C" "$X30" "${EA[@]}" rm eca-a2a
xt "34c.5 X eca ext rm goal -> 1" E1 'is not known at this level' "$C" "$X30" eca ext rm goal
xt "34c.5 X agent ext rm goal (not carried) -> 0, it does not carry" 0 '^it does not carry goal$' "$C" "$X30" "${EA[@]}" rm goal
xt "34c.5 X agent ext rm agent -> 1 (not known at the agent level)" E1 'is not known at this level' "$C" "$X30" "${EA[@]}" rm agent
x "$C" "$X30" ext ls; c "34c.5 ... X ext ls as it was (agent, eca)" [ "$OUT" = "$SAVE34" ]
c "34c.5 ... X/meta.json as it was" eval '[ "$(cat "$X30/meta.json")" = "$H34" ]'
xt "34c.5 an eca: X eca ext rm eca-a2a (not carried) -> 0" 0 '^it does not carry eca-a2a$' "$C" "$X30" eca ext rm eca-a2a
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- 34c.6: goal ---
mk30 "$W/s34g" '{"ext": ["goal"]}'; up30 "$W/s34g"
xt "34c.6 goal set -> 0" 0 '' "$C" "$X30" agent goal set 'finish: use goal_done {}'
xt "34c.6 ... the goal_done tool is there" 0 "^goal_done${TAB}" "$C" "$X30" agent tools ls
xt "34c.6 X agent ext rm goal -> 0, took off goal" 0 '^took off goal$' "$C" "$X30" "${EA[@]}" rm goal
x "$C" "$X30" agent tools ls; c "34c.6 ... no goal_done tool any more" [ -z "$(printf '%s\n' "$OUT" | grep goal_done)" ]
x "$C" "$X30" agent hook ls; c "34c.6 ... no goal hook any more" [ -z "$(printf '%s\n' "$OUT" | grep -e '^done')" ]
xt "34c.6 ... agent goal -> 2 (not carried)" E2 'does not carry the extension goal' "$C" "$X30" agent goal
xt "34c.6 ... agent goal set -> 2" E2 'does not carry the extension goal' "$C" "$X30" agent goal set again
x "$C" "$X30" "${EA[@]}" ls; c "34c.6 ... X agent ext ls: empty" [ -z "$OUT" ]
c "34c.6 ... X/agent/meta.json: ext empty, goal in ext-deleted" mj34 "$X30/agent/meta.json" 'd["ext"] == [] and d["ext-deleted"] == ["goal"] and d["ext-original"] == ["goal"]'
xt "34c.6 X agent ext add goal -> 0" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
xt "34c.6 ... agent goal -> 0, prints nothing (the goal did not come back)" 0 '' "$C" "$X30" agent goal
c "34c.6 ... (nothing printed)" [ -z "$OUT" ]
x "$C" "$X30" agent tools ls; c "34c.6 ... still no goal_done tool" [ -z "$(printf '%s\n' "$OUT" | grep goal_done)" ]
c "34c.6 ... X/agent/meta.json: goal out of ext-deleted" mj34 "$X30/agent/meta.json" 'd["ext"] == ["goal"] and d["ext-deleted"] == []'
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- 34c.7: the four keys ---
mk30 "$W/s34m" '{"ext": ["compact", "tools-call"]}'; up30 "$W/s34m"
xt "34c.7 X agent ext add goal -> 0 (added later)" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
xt "34c.7 ... rm compact (original) -> 0" 0 '^took off compact$' "$C" "$X30" "${EA[@]}" rm compact
c "34c.7 ... original untouched, compact in deleted, ext = original + added - deleted" mj34 "$X30/agent/meta.json" 'd["ext-original"] == ["compact", "tools-call"] and d["ext-added"] == ["goal"] and d["ext-deleted"] == ["compact"] and d["ext"] == ["tools-call", "goal"]'
xt "34c.7 ... rm goal (added) -> 0" 0 '^took off goal$' "$C" "$X30" "${EA[@]}" rm goal
c "34c.7 ... added untouched, goal in deleted too, ext = tools-call" mj34 "$X30/agent/meta.json" 'd["ext-original"] == ["compact", "tools-call"] and d["ext-added"] == ["goal"] and d["ext-deleted"] == ["compact", "goal"] and d["ext"] == ["tools-call"]'
x "$C" "$X30" "${EA[@]}" ls; c "34c.7 ... X agent ext ls: tools-call" [ "$OUT" = tools-call ]
c "34c.7 ... the source's meta not written" grep -qx '{"ext": \["compact", "tools-call"\]}' "$W/s34m/agent/meta.json"
re34 :
x "$C" "$X30" "${EA[@]}" ls; c "34c.7 ... kill + start: the same (tools-call)" [ "$OUT" = tools-call ]
xt "34c.7 ... agent compact -> 2" E2 'does not carry the extension compact' "$C" "$X30" agent compact
c "34c.7 ... the file after the restart: the four keys as they were" mj34 "$X30/agent/meta.json" 'd["ext-original"] == ["compact", "tools-call"] and d["ext-added"] == ["goal"] and d["ext-deleted"] == ["compact", "goal"] and d["ext"] == ["tools-call"]'
pm34() { printf '%s\n' "$2" > "$X30/$1"; }
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- 34c.8: a name put into ext by hand while it was stopped, taken off after the start ---
mk30 "$W/s34h" '{"ext": ["compact"]}'; up30 "$W/s34h"
re34 pm34 agent/meta.json '{"ext": ["compact", "tools-call"], "ext-original": ["compact"]}'
x "$C" "$X30" "${EA[@]}" ls; c "34c.8 hand edit while stopped (tools-call into ext): it came up" [ "$OUT" = "compact
tools-call" ]
xt "34c.8 ... X agent ext rm tools-call -> 0" 0 '^took off tools-call$' "$C" "$X30" "${EA[@]}" rm tools-call
c "34c.8 ... out of ext, into ext-deleted (ext-added not touched: it was not there)" mj34 "$X30/agent/meta.json" 'd["ext"] == ["compact"] and d["ext-deleted"] == ["tools-call"] and "tools-call" not in d.get("ext-added", [])'
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- 34c.11: a meta.json that is not JSON ---
mk30 "$W/s34j" '{"ext": []}'; up30 "$W/s34j"
re34 pm34 agent/meta.json 'not json'
xt "34c.11 X/agent/meta.json not JSON (hand edit while stopped): X agent ext rm goal (not carried) -> 0" 0 '^it does not carry goal$' "$C" "$X30" "${EA[@]}" rm goal
xt "34c.11 ... X agent ext add goal -> 0 (this run)" 0 '^carries goal now$' "$C" "$X30" "${EA[@]}" add goal
xt "34c.11 ... X agent ext rm goal -> 0 (took off, not registered)" 0 '^took off goal$' "$C" "$X30" "${EA[@]}" rm goal
c "34c.11 ... the file is not touched" grep -qx 'not json' "$X30/agent/meta.json"
x "$C" "$X30" "${EA[@]}" ls; c "34c.11 ... X agent ext ls: not carried this run" [ -z "$OUT" ]
xt "34c.11 ... agent goal -> 2" E2 'does not carry the extension goal' "$C" "$X30" agent goal
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- 34c.13: usage ---
mk30 "$W/s34u" '{"ext": []}'; up30 "$W/s34u"
xt "34c.13 X ext rm (no name) -> 2" E2 'usage' "$C" "$X30" ext rm
xt "34c.13 X ext rm a b (two names) -> 2" E2 'usage' "$C" "$X30" ext rm a b
xt "34c.13 X agent ext rm (no name) -> 2" E2 'usage' "$C" "$X30" "${EA[@]}" rm
xt "34c.13 X agent ext rm goal compact -> 2" E2 'usage' "$C" "$X30" "${EA[@]}" rm goal compact
xt "34c.13 X ext (no word) usage lists rm" E2 'ext rm <name>' "$C" "$X30" ext
"$C" "$K" kernel rm --kill "$I30" > /dev/null
xt "34c.12 a plain kernel: K ext rm kernel -> 1, cannot be taken off" E1 '^error: ext rm: kernel cannot be taken off \(.+\); nothing done$' "$C" "$K" ext rm kernel
xt "34c.12 ... K ext rm nosuch -> 1" E1 'is not known at this level' "$C" "$K" ext rm nosuch
xt "34c.12 ... K ext ls -> kernel still" 0 '^kernel$' "$C" "$K" ext ls

. "$ME/tests/34d-ext-rm-notes.sh"
