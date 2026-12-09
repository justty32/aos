# tests/30-ext.sh: run.sh section 30 (12-09, user paragraph 299, line p9-ext-switch-1209): which extensions an agent carries -- S/.aosm points "agent" (and "eca") at a meta, its "ext" lists them; a source with an empty list, one with as-kernel only, one with a name not known, no meta at all, a meta that is not JSON; the list is read on the first start and kept across kernel kill / start like llm and system. Sourced by run.sh in order. Not a script of its own.
echo; echo "# 30. extensions: S/.aosm -> meta \"ext\" (as-kernel, goal, compact, tools-call, llm-self, eca-a2a)"

cat > "$W/t/kenv" <<'EOF'
#!/bin/sh
# kenv: tool (one file): prints the AOS_KERNEL it got
if [ "$1" = tooldef ]; then
  echo '{"name": "kenv", "description": "Show AOS_KERNEL.", "inputSchema": {"type": "object"}}'; exit 0
fi
cat >/dev/null; echo "kernel=${AOS_KERNEL:-none}"
EOF
chmod +x "$W/t/kenv"
mk30() {   # mk30 <folder> <the meta's JSON, or "" for no .aosm key>: a source folder with fake-llm and the tool kenv
  mkdir -p "$1/agent/tools"; ln -s "$ME/agent-src" "$1/.exec"; echo "$ME/fake-llm" > "$1/agent/llm"
  ln -s "$W/t/kenv" "$1/agent/tools/kenv"; ln -s "$ME/tools/echo" "$1/agent/tools/echo"
  if [ -n "$2" ]; then echo '{"lookup": "shallow", "agent": "agent/meta.json"}' > "$1/.aosm"; printf '%s\n' "$2" > "$1/agent/meta.json"
  else echo '{"lookup": "shallow"}' > "$1/.aosm"; fi
}
up30() { newagent "$1"; X30=$P; I30=$ID; waitfor '[ -S "$X30/.sock" ] && [ "$(ast "$X30")" = idle ]' 200; }

# --- an empty list: only the main line ---
mk30 "$W/s30e" '{"ext": []}'; up30 "$W/s30e"
c "30.1 ext []: kernel exec -> it runs (idle)" [ "$(ast "$X30")" = idle ]
xt "30.1 ... X kernel ls -> 2, says as-kernel is not carried" E2 'does not carry the extension as-kernel' "$C" "$X30" kernel ls
xt "30.1 ... X/kernel ls -> 127 (no X/kernel)" 127 '' "$C" "$X30/kernel" ls
xt "30.1 ... X/kernel/ls -> 127" 127 '' "$C" "$X30/kernel/ls"
c "30.1 ... no X/kernel/ folder at all" [ ! -e "$X30/kernel" ]
xt "30.2 ... its tool gets AOS_KERNEL = the kernel over it ($K)" 0 "^tool results: kernel=$K\$" "$C" "$X30" agent ask 'use kenv {}'
xt "30.2 ... the llm gets no AOS_AGENT_SELF (llm-self not carried)" 0 '^self=none$' "$C" "$X30" agent ask show self
xt "30.3 ... agent goal -> 2 (goal not carried)" E2 'does not carry the extension goal' "$C" "$X30" agent goal
xt "30.3 ... agent goal set -> 2, nothing set" E2 'does not carry the extension goal' "$C" "$X30" agent goal set do it
xt "30.3 ... agent compact -> 2" E2 'does not carry the extension compact' "$C" "$X30" agent compact
xt "30.3 ... agent tools call echo -> 2 (tools-call not carried)" E2 'does not carry the extension tools-call' "$C" "$X30" agent tools call echo
xt "30.3 ... agent status: no warning line" 0 '' "$C" "$X30" agent status
c "30.3 ... (one line only)" [ "$(lines)" = 1 ]
xt "30.4 kernel kill -> 0 (stopped: no 'procs it started' step)" 0 '' "$C" "$K" kernel kill "$I30"
c "30.4 ... its log has no line of a kernel part of its own" eval '! grep -q "the kernel of agent" "$X30/log"'
xt "30.4 kernel start -> 0, still no kernel" 0 '' "$C" "$K" kernel start "$I30"
waitfor '[ "$(ast "$X30")" = idle ]' 200
xt "30.4 ... X kernel ls -> 2 again" E2 'as-kernel' "$C" "$X30" kernel ls
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- as-kernel only ---
mk30 "$W/s30k" '{"ext": ["as-kernel"]}'; up30 "$W/s30k"
xt "30.5 ext [as-kernel]: X kernel ls -> 0" 0 '' "$C" "$X30" kernel ls
xt "30.5 ... X/kernel ls -> 0 (the cut by path)" 0 '' "$C" "$X30/kernel" ls
c "30.5 ... X/kernel/procs/ is there" [ -d "$X30/kernel/procs" ]
waitfor 'grep -q "the kernel of agent" "$X30/log"' 100 && ok "30.5 ... its log has the line of its kernel part" || no "30.5 ... its log has the line of its kernel part" "$(tail -4 "$X30/log" | tr '\n' '|')"
xt "30.5 ... its tool gets AOS_KERNEL = itself" 0 "^tool results: kernel=$X30\$" "$C" "$X30" agent ask 'use kenv {}'
xt "30.5 ... a subagent under it: X kernel exec -> 0" 0 '' "$C" "$X30" kernel exec "$W/s30e"; SUB30=$X30/kernel/procs/$(printf '%s\n' "$OUT" | tail -1)
c "30.5 ... (the subagent runs)" waitfor '[ "$(ast "$SUB30")" = idle ]' 200
xt "30.5 ... agent goal -> 2 (not listed)" E2 'extension goal' "$C" "$X30" agent goal
xt "30.5 ... agent tools call -> 2 (not listed)" E2 'extension tools-call' "$C" "$X30" agent tools call echo
xt "30.5 ... the llm gets no AOS_AGENT_SELF" 0 '^self=none$' "$C" "$X30" agent ask show self
xt "30.6 kernel kill of it -> 0" 0 '' "$C" "$K" kernel kill "$I30"
c "30.6 ... the subagent stopped with it" waitfor "[ -z \"\$(procof '$SUB30')\" ]" 200
xt "30.6 kernel start -> 0" 0 '' "$C" "$K" kernel start "$I30"
c "30.6 ... the subagent woke with it" waitfor '[ "$(ast "$SUB30")" = idle ]' 200
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- a name not known ---
mk30 "$W/s30u" '{"ext": ["as-kernel", "nosuch"]}'; up30 "$W/s30u"
c "30.7 ext [as-kernel, nosuch]: it starts all the same" [ "$(ast "$X30")" = idle ]
xt "30.7 ... agent status: a warning line for nosuch" 0 '^warning: agent extension "nosuch" in the source.s ext list is not known here' "$C" "$X30" agent status
xt "30.7 ... as-kernel still on: X kernel ls -> 0" 0 '' "$C" "$X30" kernel ls
c "30.7 ... X/log has the warning from the start" grep -q 'agent: warning: agent extension "nosuch"' "$X30/log"
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- no meta; a meta that is not JSON ---
mk30 "$W/s30n" ''; up30 "$W/s30n"
xt "30.8 no \"agent\" in .aosm: none carried (X kernel ls -> 2)" E2 'as-kernel' "$C" "$X30" kernel ls
xt "30.8 ... and no warning" 0 '' "$C" "$X30" agent status; c "30.8 ... (one line)" [ "$(lines)" = 1 ]
"$C" "$K" kernel rm --kill "$I30" > /dev/null
mk30 "$W/s30b" 'not json'; up30 "$W/s30b"
xt "30.9 a meta that is not JSON: none carried, one warning" 0 '^warning: .*/s30b/agent/meta.json: cannot read it as JSON' "$C" "$X30" agent status
xt "30.9 ... (X kernel ls -> 2)" E2 'as-kernel' "$C" "$X30" kernel ls
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- when it is read: the first start; kept across kill / start (save.json), like llm and system ---
mk30 "$W/s30t" '{"ext": ["goal"]}'; up30 "$W/s30t"
xt "30.10 ext [goal]: agent goal -> 0" 0 '' "$C" "$X30" agent goal
printf '{"ext": []}\n' > "$W/s30t/agent/meta.json"
"$C" "$K" kernel kill "$I30" > /dev/null; "$C" "$K" kernel start "$I30" > /dev/null; waitfor '[ "$(ast "$X30")" = idle ]' 200
xt "30.10 ... meta changed to [], kill + start: goal still carried (kept)" 0 '' "$C" "$X30" agent goal
"$C" "$K" kernel rm --kill "$I30" > /dev/null; up30 "$W/s30t"
xt "30.10 ... rm + exec again: the new list (goal -> 2)" E2 'extension goal' "$C" "$X30" agent goal
"$C" "$K" kernel rm --kill "$I30" > /dev/null

# --- eca-a2a: eca-llm's own --a2a-unlisted, put in by the agent when its source does not list it ---
x python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import ecalib as E; o = E.own_opts(["--a2a-unlisted", "--model", "x"], "claude"); print(o[0]["a2a"], o[0]["off"], o[1])' "$ME"
t "30.11 eca-llm --a2a-unlisted: eca-a2a off, the reason says so, the flag not handed to the CLI" 0 "^False the source does not list eca-a2a .* \\['--model', 'x'\\]\$"
x python3 -c 'import sys; sys.path.insert(0, sys.argv[1]); import agent; a = agent.Agent(None, ""); a.llm = [sys.argv[1] + "/eca-llm", "claude", "--model", "x"]; print(a.llm_argv()[1:3]); a.eca_exts = ["eca-a2a"]; print(a.llm_argv()[1:3])' "$ME"
t "30.11 an eca whose source does not list eca-a2a calls eca-llm claude --a2a-unlisted ...; listed: as set" 0 "^\\['claude', '--a2a-unlisted'\\]
\\['claude', '--model'\\]\$"
